from collections import Counter, deque
from itertools import islice


class Blocks:
    def __init__(self, numbers, size):
        self.free, self.size, self.users, self.held = deque(numbers), size, Counter(), {}

    def cover(self, length):
        return -(-length // self.size)

    def drop(self, place):
        for block in self.held.pop(place, []):
            self.users[block] -= 1
            if not self.users[block]:
                self.free.append(block)

    def fresh(self, count):
        if count > len(self.free):
            raise MemoryError(f"{count} blocks are needed and {len(self.free)} are free")
        blocks = [self.free.popleft() for _ in range(count)]
        self.users.update(blocks)
        return blocks

    def share(self, source, target, length):
        blocks = self.held[source][: self.cover(length)]
        self.users.update(blocks)
        self.drop(target)
        self.held[target] = blocks

    def take(self, target, length):
        self.drop(target)
        if self.cover(length) > len(self.free):
            return None
        self.held[target] = self.fresh(self.cover(length))
        return self.held[target]

    def arrange(self, texts):
        texts = {place: rest for place, *rest in texts}
        kept = {place: self.held.get(source, [])[: self.cover(keep)] for place, (source, keep, _) in texts.items()}
        for blocks in kept.values():
            self.users.update(blocks)
        for place in kept:
            self.drop(place)
        self.held.update(kept)
        copies = []
        for place, (_, keep, length) in texts.items():
            blocks = self.held[place]
            if length > keep and keep % self.size and self.users[blocks[-1]] > 1:
                old, new = blocks[-1], self.fresh(1)
                self.users[old] -= 1
                blocks[-1:] = new
                copies.append((old, *new))
            blocks += self.fresh(self.cover(length) - len(blocks))
            if not length:
                self.drop(place)
        return copies

    def spots(self, place, start, end):
        first = start // self.size
        for block in islice(self.held[place], first, self.cover(end)):
            yield block, max(0, start - first * self.size)
            start = 0
