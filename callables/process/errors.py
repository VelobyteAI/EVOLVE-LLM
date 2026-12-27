import os
import sys
from traceback import TracebackException

SAFE = {"MemoryError", "OutOfMemoryError", "AcceleratorError"}
SHOWN = os.environ.get("CALLABLE_MESSAGES") == "1"


def told(error, plain=False):
    lines, part = [], TracebackException.from_exception(error)
    while part:
        name = part.exc_type.__name__
        shown = SHOWN or plain or name in SAFE
        lines.append("Traceback (most recent call last):\n" + "".join(part.stack.format()) + (f"{name}: {part}" if shown else f"{name}, without its message, which could quote a client's text"))
        part = part.__cause__ or (None if part.__suppress_context__ else part.__context__)
    return "\nand before it:\n".join(lines)


def tell(error, plain=False):
    print(told(error, plain), file=sys.stderr, flush=True)
