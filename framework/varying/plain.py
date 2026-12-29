"""The same engine with the library's own first numbers, for whoever may know its parts and not its numbers. LOG on the input, the other log on the output"""
import sys

from .forms import is_number, part_of, put_at, read_forms, swap, write
from .library import Library
from .opened import NoRange, Ranges, both
from .selection import Selection


class HasNoPlain(SystemExit):
    pass


def numbers(term):
    """The numbers in a term. What follows `yield` is no number, but the way to a part"""
    if isinstance(term, str):
        return [term] if is_number(term) else []
    return [] if term[:1] == ("yield",) else [found for part in term for found in numbers(part)]


class Plain:
    def __init__(self, steps, library):
        kinds = [step[0] for step in steps]
        if kinds.count("bind") != 1 or any(step[0] not in ("bind", "state") and numbers(step) for step in steps):
            raise HasNoPlain("its log writes numbers in other steps than the one that binds the engine")
        self.steps, self.library, self.ranges = steps, library, Ranges(library)
        self.bind = next(step for step in steps if step[0] == "bind")
        self.holes = [hole for hole in Selection([self.bind], library).holes if hole.is_number]

    def first(self, hole):
        around = self.bind
        for at in hole.path[:-1]:
            around = around[at]
        part = part_of(around)
        parameter = self.library.signature(part).names[hole.path[-1] - 1]
        listed = self.library.usual_numbers(part).get(parameter)
        try:
            allowed, _ = self.ranges.of(hole.name, part, parameter)
        except NoRange as why:
            raise HasNoPlain(str(why)) from None
        return listed if listed and allowed.least <= int(listed) <= allowed.most else str(allowed.least)

    def with_each(self, values):
        found = self.bind
        for hole, value in zip(self.holes, values, strict=True):
            found = put_at(found, hole.path, value)
        return found

    def log(self):
        words = [f"number_{at}" for at in range(len(self.holes))]
        open_bind, firsts = self.with_each(words), dict(zip(words, map(self.first, self.holes)))
        if left := numbers(open_bind):
            raise HasNoPlain(f"some of its numbers have no name in the library: {len(left)} of them")
        return "log", *(self.filled(open_bind if step is self.bind else self.stated(step, open_bind), firsts) for step in self.steps
                        if step is self.bind or not numbers(self.stated(step, open_bind)))

    def stated(self, step, open_bind):
        """A statement of a part that holds numbers, said of the same part with its numbers open. One that speaks of a number alone keeps it, and is left out"""
        for old, new in both(self.bind[2], open_bind[2]):
            if old != new and not isinstance(old, str):
                step = swap(step, old, new)
        return step

    def filled(self, term, firsts):
        if isinstance(term, str):
            return firsts.get(term, term)
        return tuple(self.filled(part, firsts) for part in term)


def main():
    form, = read_forms(sys.stdin.read())
    print(write(Plain(form[1:], Library()).log()))


if __name__ == "__main__":
    try:
        main()
    except HasNoPlain as why:
        print(why, file=sys.stderr)
        sys.exit(3)
