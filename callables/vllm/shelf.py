class Shelf:
    def __init__(self, memory):
        self.memory, self.texts, self.blocks = memory, {}, {}

    def save(self, place, stream, live):
        old = self.texts.pop(place, None)
        if stream:
            self.texts[place] = stream
        if old and old not in self.texts.values():
            self.memory.leave(self.blocks.pop(old, []))
            if old.request.request_id not in live:
                self.memory.forget(old)

    def leave(self, stream):
        if stream not in self.texts.values():
            self.memory.forget(stream)

    def stay(self, stream):
        if stream in self.texts.values() and stream not in self.blocks:
            self.blocks[stream] = self.memory.stay(stream.request, stream.start, stream.rests)

    def give_way(self):
        stream = next((stream for stream in self.texts.values() if self.blocks.get(stream)), None)
        if stream:
            self.memory.leave(self.blocks.pop(stream))
        return stream is not None

    def resting(self, live):
        return [stream for stream in self.texts.values() if stream.request.request_id not in live]
