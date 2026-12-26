import contextlib
import importlib.util
import io
import json
import random
import sys
from array import array
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path[:0] = [f"{here}/../vllm", f"{here}/../process", here]
import engine
import serve

COUNT, LENGTH, VOCABULARY, FAILED, AGAIN, LATER = 6, 64, 1000, serve.FAILED, serve.AGAIN, serve.LATER
UNUSABLE, MODEL, FORMAT, KINDS = object(), 5, 6, {None: "base", "base": "base", "poet": "poet", "cook": "cook"}
tally = {"turned": 0, "helped": 0, "stored": 0, "waited": 0, "failed": 0, "errors": 0}
file = sys.argv[1] if len(sys.argv) > 1 else f"{here}/../vllm/model.py"


class Schemas:
    ready = True

    def __init__(self, *_):
        pass

    def begin(self, sequence, given, history, tokens):
        return UNUSABLE if given.get("response_format") == b"[]" else False if "response_format" in given and not Schemas.ready else None


class Engine(engine.Engine):
    fails, worn, fed = False, {}, 0

    def add_lora(self, request):
        return True

    def missing(self):
        return []

    def launch(self, output, updates, *rest):
        if Engine.fails:
            self.cells = dict.fromkeys(self.cells, "ruined")
            raise RuntimeError("planted")
        for new in output.scheduled_new_reqs:
            self.worn[new.req_id] = new.lora_request or "base"
            new.prompt_token_ids = [(token, self.worn[new.req_id]) for token in new.prompt_token_ids]
        updates = [(name, start, tokens if tokens == [-1] else [(token, self.worn[name]) for token in tokens]) for name, start, tokens in updates]
        Engine.fed += sum(output.num_scheduled_tokens.values())
        super().launch(output, updates, *rest)
        self.last = {name: last if isinstance(last, tuple) else (last, self.worn[name]) for name, last in self.last.items()}


class Text:
    def __init__(self, tokens, kind, known=True, asked=None):
        self.tokens, self.kind, self.known, self.asked, self.chosen = tokens, kind, known, asked, {}


turned, turn = [], serve.Entry.turn


def seen(self, texts):
    differs = self.keep and self.base.kind != self.kind
    turn(self, texts)
    turned.append(bool(differs and self.keep))


serve.Entry.turn = seen


def right(tokens, kind):
    return hash(tuple((token, kind) for token in tokens)) % VOCABULARY


def play(config, seed):
    sys.modules["schemas"] = engine.ModuleType("schemas")
    vars(sys.modules["schemas"]).update(MENU={"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}, UNUSABLE=UNUSABLE, Schemas=Schemas)
    engine.put("vllm.lora.request", LoRARequest=lambda name, number, path: name)
    sys.modules["adapters"].layers = lambda path: ({"q_proj"}, 8, "another model")
    engine.Engine, Engine.fails, Engine.worn, Schemas.ready = Engine, False, {}, True
    forward, _, *stores = engine.open({"file": file, "blocks": 98 if config.get("share") else 200, "schemas": True, "late": 2, "store": 1, "dtype": "torch.bfloat16", "base": "base", "adapters": {"poet": "a", "cook": "b"}, **config}, [COUNT, LENGTH, VOCABULARY], 128)
    dice, told, sent, texts, stored = random.Random(seed), [], [], {n: Text([], None) for n in range(COUNT)}, {}
    lines = serve.Sequences(forward, (COUNT, LENGTH, VOCABULARY), 128, lambda raised, answers: told.append((raised, list(answers))), *stores, kinds={MODEL: b'"base"'})

    def settings(name, waits):
        value = json.dumps(name).encode()
        return ([MODEL, len(value), *value] if name else []) + ([FORMAT, 2, *waits] if waits else [])

    def judge():
        while told:
            (entries, given, late, failed), (raised, answers) = sent.pop(0), told.pop(0)
            assert failed or not raised, "a call fails, and nothing was planted"
            if raised:
                for text in texts.values():
                    text.known = False
                continue
            news = {n: Text([], None) for n in given}
            for sequence, source, keep, tokens, want, name, waits in entries:
                got, answers = answers[:want], answers[want:]
                base, kind = texts[source], KINDS[name]
                fails = waits == b"[]" or bool(keep) and not base.known
                first = base.chosen[keep] if tokens[0] >= LATER else tokens[0]
                text = news[sequence] = Text([*base.tokens[:keep], first, *tokens[1:]], kind, known=not fails and not (waits and late), asked=(name, waits))
                end = len(text.tokens)
                wanted = [right(text.tokens[:place], kind) for place in range(end - want + 1, end + 1)]
                assert got == ([FAILED] * want if fails else [AGAIN] * want if waits and late else wanted), f"{(sequence, source, keep, tokens, want, name)} on a text under {base.kind} answers {got}, and right is {wanted}"
                text.chosen = dict(zip(range(end - want + 1, end + 1), wanted))
                tally["waited"] += bool(waits and late and not fails)
                tally["failed"] += fails
            texts.update(news)

    broken = False
    for _ in range(260):
        lines.finish() if dice.random() < 0.4 else None
        judge()
        entries, open_calls = [], len(sent)
        late, failed = dice.random() < 0.15, dice.random() < 0.06
        if late or failed or any(not text.known for text in texts.values()):
            lines.finish()
            judge()
            open_calls = 0
        given = [*range(COUNT)] if broken else [] if open_calls or dice.random() < 0.8 else [dice.randrange(COUNT)]
        if broken:
            lines.step(0, array("I", [word for sequence in given for word in (sequence, sequence, 0, 0, 0, 0)]))
            lines.finish()
            told.clear()
            given, broken = [], False
        for sequence in dice.sample(sorted({*range(COUNT)} - {*given}), dice.randrange(1, 5)):
            name = dice.choice([None, "base", "poet", "poet", "cook"])
            source = sequence if dice.random() < 0.5 or open_calls else dice.choice(sorted({*range(COUNT)} - {*given}))
            base, waits = texts[source], dice.choice([b""] * 6 + [b"{}"] * 3 + [b"[]"])
            if open_calls:
                before = [entry for entry in sent[-1][0] if entry[0] == sequence]
                if not before:
                    continue
                _, _, had, fed, _, old, waited = before[0]
                keep = had + len(fed)
                name, waits = (old, waited) if dice.random() < 0.7 else (name, waits)
                tokens = [LATER + keep]
            elif not base.known:
                keep, tokens = 0, [*base.tokens, dice.randrange(VOCABULARY)]
                source = sequence
                name, waits = base.asked if base.asked and dice.random() < 0.7 else (name, waits)
            else:
                keep = len(base.tokens) if dice.random() < 0.6 else dice.randrange(len(base.tokens) + 1)
                tokens = [LATER + keep] if keep in base.chosen and keep and dice.random() < 0.5 else [dice.randrange(VOCABULARY) for _ in range(dice.randrange(1, 7))]
            if keep + len(tokens) > LENGTH - 2:
                source, keep, tokens = sequence, 0, [dice.randrange(5) for _ in range(9)]
            tally["turned"] += bool(keep and base.kind != KINDS[name])
            entries.append((sequence, source, keep, tokens, dice.randrange(1, len(tokens) + 1), name, waits))
        if not entries:
            continue
        notes = []
        if config.get("places") and not open_calls:
            for sequence, text in texts.items():
                if text.known and text.tokens and sequence not in given and dice.random() < 0.15:
                    notes += [1, 0, sequence, 1, dice.randrange(3)]
            for query in range(len(entries)):
                for place in range(3):
                    notes += [2, query + len(given), 1, place] if dice.random() < 0.4 else []
        Schemas.ready, Engine.fails = not late, failed
        tally["errors"] += failed
        sent.append((entries, given, late, failed))
        made = lines.made
        lines.step(0, array("I", [word for sequence in given for word in (sequence, sequence, 0, 0, 0, 0)] + [word for sequence, source, keep, tokens, want, *_ in entries for word in (sequence, source, keep, len(tokens), 0, want, *tokens)] + [FAILED] + [0] * len(given) + [word for *_, name, waits in entries for own in [settings(name, waits)] for word in (len(own), *own)] + notes))
        tally["stored"] += lines.made - made
        tally["helped"] += sum(turned)
        turned.clear()
        if late or failed:
            lines.finish()
            broken = any(raised for raised, _ in told)
        Schemas.ready, Engine.fails = True, False
    lines.finish()
    judge()
    lines.leave()


spec = importlib.util.spec_from_file_location("adapters", f"{here}/../vllm/adapters.py")
sys.modules["adapters"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sys.modules["adapters"])
sys.modules["adapters"].layers = lambda path: ({"q_proj"}, 8, path)
for names, wanted in (({"poet": "sea/one", "cook": None}, ["the adapter poet was made for sea/one, and the model is sea/two", "the adapter cook was made for a model it does not name, and the model is sea/two"]),
                      *(({"poet": "a", name: "b"}, None) for name in ("köch", 'a"b', "a\\b", "a\nb", ""))):
    with contextlib.redirect_stderr(io.StringIO()) as said:
        try:
            sys.modules["adapters"].Adapters({"adapters": names, "base": "base", "model": "sea/two"})
            assert said.getvalue().splitlines() == wanted, said.getvalue()
        except ValueError as error:
            assert wanted is None and "cannot be used" in str(error), error
entry = serve.Entry(0, 0, serve.Text([1], [2], kind="a"), 1, [LATER + 1], 0, 1)
entry.kind, entry.told = "a", lambda: sys.exit("FAIL an entry under the same adapter is worked on")
entry.turn({})
for config in ({}, {"share": True}, {"share": True, "rows": 3}, {"places": 3, "store_bytes": 40}, {"share": True, "places": 3, "store_bytes": 40}):
    for seed in range(8):
        play(config, seed)
assert min(tally.values()) > 100, tally
print(f"ok   no text is continued under another adapter: {json.dumps(tally)}")
