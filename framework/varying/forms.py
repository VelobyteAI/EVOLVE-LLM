import re


def read_forms(text):
    stack = [[]]
    for word in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+', text):
        if word == "(":
            stack.append([])
        elif word == ")":
            done = tuple(stack.pop())
            stack[-1].append(done)
        else:
            stack[-1].append(word)
    return stack[0]


def write(term):
    return term if isinstance(term, str) else "(" + " ".join(map(write, term)) + ")"


def subterms(term):
    yield term
    if not isinstance(term, str):
        for part in term:
            yield from subterms(part)


def swap(term, old, new):
    if term == old:
        return new
    return term if isinstance(term, str) else tuple(swap(part, old, new) for part in term)


def put_at(term, path, new):
    if not path:
        return new
    return tuple(put_at(part, path[1:], new) if at == path[0] else part for at, part in enumerate(term))


def is_number(term):
    return isinstance(term, str) and term.isdigit()


def is_open_name(term):
    return isinstance(term, str) and re.fullmatch("[a-z0-9_]+", term) and not term.isdigit()


def part_of(term):
    head = term if isinstance(term, str) else term[0] if term and isinstance(term[0], str) else ""
    return head if re.match(r"[a-z0-9_]+\.", head) else ""


def arguments(term):
    return () if isinstance(term, str) else term[1:]


def short(part):
    package, _, name = part.partition(".")
    return package if package == name else part


def short_name(term):
    return short(part_of(term))
