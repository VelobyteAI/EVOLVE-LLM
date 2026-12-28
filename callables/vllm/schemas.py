import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from hashlib import sha256

import numpy as np
import torch
import xgrammar
from errors import SHOWN
from filling import FAILED, LATE, Fillings
from keywords import loose, loose_tag
from patterns import settled
from pydantic import TypeAdapter
from vllm.entrypoints.generate.base.protocol import AnyResponseFormat, structured_outputs_from_response_format
from vllm.sampling_params import SamplingParams
from vllm.tokenizers import cached_tokenizer_from_config
from vllm.v1.structured_output.backend_xgrammar import STRING_SUPPORTED_FORMATS, XgrammarBackend, validate_xgrammar_grammar
from vllm.v1.structured_output.request import get_structured_output_key

MENU = {"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
MOST, TAIL, NAMED = 256, 16, 10
FREE = '"\x01'
CONTROLS = {code for code in range(32) if chr(code) not in "\n\r"}
UNUSABLE = object()


def piece(history, tokens, start, end):
    return history[start:end] if end <= len(history) else history[start:] + tokens[max(0, start - len(history)) : end - len(history)]


class Bare:
    def __init__(self, guesses):
        self.guesses = guesses

    def judge(self, answer):
        if answer is None or answer[: len(self.guesses)] != self.guesses:
            return answer
        print("a request with a schema fails, no token is left that its reply could go on with", file=sys.stderr, flush=True)
        return None


class Request:
    def __init__(self, value, begins, start, tail, thinking):
        self.value, self.begins, self.start, self.tail, self.thinking = value, begins, start, tail, thinking
        self.schema = sha256(value).digest()

    def goes_on(self, value, begins, history, tokens):
        return self.begins == begins and self.value == value and piece(history, tokens, self.start, begins) == self.tail


class Schemas:
    def __init__(self, settings, vocabulary, config, sequences=0):
        self.most = max(MOST, 2 * sequences)
        model = settings.model_config
        tokenizer = cached_tokenizer_from_config(model)
        ends = model.try_get_generation_config().get("eos_token_id", tokenizer.eos_token_id)
        self.ends = [ends] if isinstance(ends, int) else list(ends)
        self.after, self.patience = config.get("thinking_ends"), config.get("schema_seconds", 60)
        if self.after is None and self.thinks(tokenizer):
            raise ValueError("this model's template leaves its thinking open: name the token that ends it as thinking_ends, or leave out schemas")
        self.opens = self.opener(tokenizer) if self.after is not None else None
        self.backend = XgrammarBackend(settings, tokenizer=tokenizer, vocab_size=vocabulary)
        self.pool, self.known, self.requests = ThreadPoolExecutor(config.get("schema_threads", 4)), {}, {}
        self.width, self.readable = -(-vocabulary // 32), None
        self.fillings = Fillings(self.blank, self.patience, self.free)

    @staticmethod
    def thinks(tokenizer):
        told = tokenizer.apply_chat_template([{"role": "user", "content": "."}], tokenize=False, add_generation_prompt=True)
        return "<think>" in told and "</think>" not in told.rpartition("<think>")[2]

    def opener(self, tokenizer):
        closing = tokenizer.decode([self.after])
        found = tokenizer.convert_tokens_to_ids(closing.replace("</", "<", 1)) if closing.startswith("</") else None
        if found is None or found == tokenizer.unk_token_id:
            raise ValueError(f"the token {self.after} given as thinking_ends is {closing!r}, and no token that opens the thinking belongs to it")
        return found

    def request(self, sequence, value, begins, history, tokens):
        if begins > len(history) + len(tokens):
            return Request(value, begins, 0, [], None)
        held = self.requests.get(sequence)
        if held is None or not held.goes_on(value, begins, history, tokens):
            start, thinking = self.look(piece(history, tokens, 0, begins))
            held = self.requests[sequence] = Request(value, begins, start, piece(history, tokens, start, begins), thinking)
        return held

    def look(self, prompt):
        if self.after is None:
            return max(0, len(prompt) - TAIL), False
        for place in range(len(prompt) - 1, -1, -1):
            if prompt[place] in (self.after, self.opens):
                return place, prompt[place] == self.opens
            if prompt[place] in self.ends:
                return place, None
        return 0, None

    def bound(self, thinking, text):
        if thinking is False or thinking is None and text[:1] != [self.opens]:
            return 0
        return text.index(self.after) + 1 if self.after in text else None

    def compile(self, value):
        form, lost = json.loads(value), set()
        form = settled(form, STRING_SUPPORTED_FORMATS, isinstance(form, dict) and form.get("type") == "json_schema", lost)
        wanted = structured_outputs_from_response_format(None, TypeAdapter(AnyResponseFormat).validate_python(form))
        if wanted is None:
            return None
        params = SamplingParams(structured_outputs=wanted)
        validate_xgrammar_grammar(params)
        grammar = self.backend.compile_grammar(*get_structured_output_key(params.structured_outputs), stop_token_ids=set(self.ends)).ctx
        held = json.loads(wanted.structural_tag) if wanted.structural_tag else json.loads(wanted.json) if isinstance(wanted.json, str) else wanted.json
        found = loose_tag(held) if wanted.structural_tag else loose(held) if held is not None else []
        found += sorted(lost)
        if found:
            print(f"a schema is served, but its replies are not held to: {', '.join(found[:NAMED])}{f', and {len(found) - NAMED} more' if len(found) > NAMED else ''}", file=sys.stderr, flush=True)
        if self.readable is None:
            self.readable = self.without(CONTROLS, grammar.tokenizer_info.decoded_vocab)
        return grammar, wanted.structural_tag is None

    def without(self, codes, vocabulary):
        bits = np.full(self.width, 2**32 - 1, np.uint32)
        for token, text in enumerate(vocabulary):
            if not codes.isdisjoint(text):
                bits[token >> 5] &= np.uint32(2**32 - 1 - (1 << (token & 31)))
        return bits

    def find(self, value):
        if value not in self.known:
            while len(self.known) >= self.most:
                del self.known[next(iter(self.known))]
            self.known[value] = self.pool.submit(self.compile, value), time.monotonic()
        compiled, since = self.known[value] = self.known.pop(value)
        if compiled.done():
            return compiled.result()
        if time.monotonic() - since > self.patience:
            raise TimeoutError("a schema takes too long to compile")
        return False

    def begin(self, sequence, given, history, tokens):
        value, begins = given.get("response_format"), given.get("reply_begins")
        if value is None:
            return None
        try:
            grammar, start = self.find(value), json.loads(begins)["from"] if begins is not None else None
            if start is not None and len(history) + len(tokens) < start:
                return None
            if grammar and start is None:
                raise ValueError("a schema without reply_begins")
            return grammar and (grammar, self.request(sequence, value, start, history, tokens))
        except Exception as error:
            print(f"a schema is refused: {type(error).__name__}{f': {error}' if SHOWN else ''}", file=sys.stderr, flush=True)
            return UNUSABLE

    @staticmethod
    def free(matcher):
        free = matcher.accept_string(FREE)
        if free:
            matcher.rollback(1)
        return free

    def blank(self, count):
        return torch.from_numpy(np.full((count, self.width), -1, np.int32))

    def texts(self, request, start, tokens, want):
        skip = max(0, request.begins - start)
        for last in range(len(tokens) - want + 1, len(tokens) + 1):
            text = tokens[skip:last]
            since = self.bound(request.thinking, text) if last >= skip else None
            yield None if since is None else text[since:], request.thinking is None and last == skip

    def mask(self, rows, others=False):
        firsts, verdicts, asked, opening, count = {}, {}, [], [], 0
        for sequence, ((grammar, _), request), start, tokens, want in rows:
            texts, opens = map(list, zip(*self.texts(request, start, tokens, want)))
            firsts[sequence] = count
            opening += [count + at for at, may in enumerate(opens) if may]
            count += want
            if any(text is not None for text in texts):
                asked.append((sequence, request.schema, request, partial(xgrammar.GrammarMatcher, grammar, override_stop_tokens=self.ends), texts))
        bits = self.blank(max(1, count))
        words = bits.numpy().view(np.uint32)
        whole = {sequence for sequence, ((_, json_only), _), *_ in rows if json_only}
        for (sequence, *_, texts), made in zip(asked, self.fillings.masks(asked, others or len(asked) < len(rows))):
            if made is LATE or made is FAILED:
                verdicts[sequence] = False if made is LATE else None
            else:
                own = words[firsts[sequence] : firsts[sequence] + len(texts)]
                own[:] = made.numpy().view(np.uint32)
                if sequence in whole:
                    own[[text is not None for text in texts]] &= self.readable
        for place in opening:
            words[place, self.opens >> 5] |= np.uint32(1 << (self.opens & 31))
        for sequence, _, _, tokens, want in rows:
            own = words[firsts[sequence] : firsts[sequence] + want]
            bare = np.flatnonzero(~own.any(axis=1))
            if len(bare):
                own[bare] = 2**32 - 1
                verdicts.setdefault(sequence, Bare(tokens[len(tokens) - want + 1 :][: bare[0]]))
        return bits, firsts, verdicts
