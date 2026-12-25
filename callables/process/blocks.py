from collections import Counter


class Blocks:
    def __init__(self, count, size):
        self.free, self.size, self.users, self.held = list(range(count)), size, Counter(), {}

    def cover(self, length):
        return -(-length // self.size)

    def drop(self, place):
        for block in self.held.pop(place, []):
            self.users[block] -= 1
            if not self.users[block]:
                self.free.append(block)

    def share(self, source, target, length):
        blocks = self.held[source][: self.cover(length)]
        self.users.update(blocks)
        self.drop(target)
        self.held[target] = blocks

    def take(self, target, length):
        self.drop(target)
        need = self.cover(length)
        if need > len(self.free):
            return None
        blocks, self.free = self.free[:need], self.free[need:]
        self.users.update(blocks)
        self.held[target] = blocks
        return blocks
