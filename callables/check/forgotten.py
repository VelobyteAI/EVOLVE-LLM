import ctypes
import json
import select
import sys
import tempfile
from os.path import abspath, dirname

WORD, ROOM, WORDS, LATER, FAILED, AGAIN = ctypes.c_uint32, 5000, 151646, 2**31, 2**32 - 1, 2**32 - 2
PROMPT, KEPT, OWN = list(range(100, 110)), 6, [7, 8]
SCHEMA = [word for place, value in enumerate((b'{"type": "json_object"}', b'{"from": %d}' % len(PROMPT))) for word in (place, len(value), *value)]
here = dirname(abspath(__file__))


class Port:
    def __init__(self, library, count):
        self.port, self.asked = ctypes.CDLL(library), 0
        config = json.dumps({"command": [sys.executable, f"{here}/../process/serve.py", f"{here}/shaped_later.py"], "late": 1, "count": count}).encode()
        assert not self.port.callable_open(config, ctypes.c_size_t(len(config)), self.words(4, 64, WORDS), ctypes.c_size_t(3), self.words(0, 0), ctypes.c_size_t(2))
        self.watch = self.port.callable_begin(self.words(0))

    def words(self, *values):
        return (WORD * len(values))(*values)

    def ask(self, sequence, source, keep, tokens, settings=()):
        batch = self.words(sequence, source, keep, len(tokens), 0, 1, *tokens, FAILED, len(settings), *settings)
        self.asked += 1
        assert not self.port.callable_submit(self.asked, 0, batch, ctypes.c_size_t(len(batch)), ctypes.c_size_t(1))
        ticket, count, answers = WORD(), WORD(), (WORD * ROOM)()
        while not (state := self.port.callable_collect(ctypes.byref(ticket), ctypes.byref(count), answers, ctypes.c_size_t(ROOM))):
            select.select([self.watch], [], [], 30)
        assert state == 1 and ticket.value == self.asked, "the callable is given up"
        return answers[0]


if __name__ == "__main__":
    with tempfile.NamedTemporaryFile() as count:
        port = Port(sys.argv[1], count.name)
        assert port.ask(0, 0, 0, PROMPT, SCHEMA) == AGAIN, "the schema is ready at once"
        text = PROMPT[:KEPT] + OWN
        first = port.ask(1, 0, KEPT, OWN)
        assert first < WORDS, f"a text that starts from one that is not ready gives {first}"
        found, wanted = port.ask(1, 1, len(text), [LATER + len(text)]), port.ask(2, 2, 0, [*text, first])
        assert found == wanted, f"the answer after one that was told is {found}, not {wanted}, if its text started from one that is not ready"
        assert port.ask(0, 0, len(PROMPT), [LATER + len(PROMPT)], SCHEMA) == AGAIN, "what rests on the entry that is not ready gets an answer"
        begun = port.ask(0, 0, 0, PROMPT, SCHEMA)
        assert begun < WORDS and port.ask(0, 0, len(PROMPT), [LATER + len(PROMPT)], SCHEMA) < WORDS, "a text asked again under its schema gives no answer"
        port.port.callable_close()
    print("ok   a text that started from one that is not ready keeps its own answers")
