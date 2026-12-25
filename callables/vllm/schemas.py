import json
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from os.path import commonprefix

import numpy as np
import torch
import xgrammar
from pydantic import TypeAdapter
from vllm.entrypoints.generate.base.protocol import AnyResponseFormat, structured_outputs_from_response_format
from vllm.sampling_params import SamplingParams
from vllm.tokenizers import cached_tokenizer_from_config
from vllm.v1.structured_output.backend_xgrammar import XgrammarBackend, validate_xgrammar_grammar
from vllm.v1.structured_output.request import get_structured_output_key

MENU = {"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
MOST = 256
UNUSABLE = object()


class Reply:
    def __init__(self, value, matcher):
        self.value, self.matcher, self.tokens = value, matcher, []

    def follow(self, tokens):
        same = len(commonprefix([self.tokens, tokens]))
        if same < len(self.tokens):
            self.matcher.rollback(len(self.tokens) - same)
            del self.tokens[same:]
        for token in tokens[same:]:
            if self.matcher.is_terminated() or not self.matcher.accept_token(token):
                return False
            self.tokens.append(token)
        return not self.matcher.is_terminated()


def piece(history, tokens, start, end):
    return history[start:end] if end <= len(history) else history[start:] + tokens[max(0, start - len(history)) : end - len(history)]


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
        self.pool, self.known, self.replies, self.looked = ThreadPoolExecutor(config.get("schema_threads", 4)), {}, {}, {}
        self.width = -(-vocabulary // 32)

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

    def thinking(self, sequence, history, tokens, begins):
        if self.after is None:
            return False
        if begins > len(history) + len(tokens):
            return None
        end, start, tail, thinking = self.looked.get(sequence, (None, 0, [], None))
        if end != begins or piece(history, tokens, start, begins) != tail:
            prompt = piece(history, tokens, 0, begins)
            start, thinking = self.look(prompt)
            self.looked[sequence] = begins, start, prompt[start:], thinking
        return thinking

    def look(self, prompt):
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
        wanted = structured_outputs_from_response_format(None, TypeAdapter(AnyResponseFormat).validate_python(json.loads(value)))
        if wanted is None:
            return None
        params = SamplingParams(structured_outputs=wanted)
        validate_xgrammar_grammar(params)
        return self.backend.compile_grammar(*get_structured_output_key(params.structured_outputs), stop_token_ids=set(self.ends)).ctx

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

    def reply(self, sequence, value, grammar):
        held = self.replies.get(sequence)
        if held is None or held.value != value:
            held = self.replies[sequence] = Reply(value, xgrammar.GrammarMatcher(grammar, override_stop_tokens=self.ends))
        return held

    def begin(self, sequence, given, history, tokens):
        value, begins = given.get("response_format"), given.get("reply_begins")
        if value is None:
            return None
        try:
            grammar = self.find(value)
            if grammar and begins is None:
                raise ValueError("a schema without reply_begins")
            begins = grammar and json.loads(begins)["from"]
            return grammar and (value, grammar, begins, self.thinking(sequence, history, tokens, begins))
        except Exception:
            traceback.print_exc()
            return UNUSABLE

    def mask(self, rows):
        firsts, count = {}, sum(want for *_, want in rows)
        bits = torch.from_numpy(np.full((max(1, count), self.width), -1, np.int32))
        place = 0
        for sequence, (value, grammar, begins, thinking), start, tokens, want in rows:
            reply = self.reply(sequence, value, grammar)
            skip = max(0, begins - start)
            firsts[sequence] = place
            for last in range(len(tokens) - want + 1, len(tokens) + 1):
                text = tokens[skip:last]
                since = self.bound(thinking, text) if last >= skip else None
                if since is not None and reply.follow(text[since:]):
                    reply.matcher.fill_next_token_bitmask(bits, place)
                    if thinking is None and not text:
                        bits.numpy().view(np.uint32)[place, self.opens >> 5] |= np.uint32(1 << (self.opens & 31))
                place += 1
        return bits, firsts
