from collections import deque


class Rounds:
    def __init__(self, engine, late):
        self.engine, self.scheduler, self.late = engine, engine.scheduler, late
        self.places, self.calls = self.scheduler.max_num_active_reqs, deque()

    def patience(self):
        return self.engine.batch_queue_size + len(self.calls)

    def due(self, able, aside):
        for _ in range(len(self.calls)):
            call = self.calls[0]
            self.calls.rotate(-1)
            streams = [stream for _, _, stream, _, end in call if not stream.planned(end)]
            if aside and not aside.planned(aside.goal) and any(side.token is None for _, before, *_ in call for side in before):
                streams.append(aside)
            if streams := [stream for stream in streams if able(stream)]:
                return streams
        return [] if self.late and any(planned.total_num_scheduled_tokens for _, planned, _ in self.engine.batch_queue) else None

    def choose(self, begun, going, aside):
        waiting, running = {*self.scheduler.waiting}, {*begun}
        streams = self.due(lambda stream: stream in running or stream.request in waiting, aside)
        if streams is None:
            return going, None
        return [stream for stream in begun if stream in streams], [stream.request for stream in dict.fromkeys(streams) if stream.request in waiting]

    def plan(self, running, joining):
        self.scheduler.running[:] = running
        if joining:
            self.scheduler.waiting.remove_requests(joining)
            self.scheduler.waiting.prepend_requests(reversed(joining))
        self.scheduler.max_num_active_reqs = self.places if joining is None else len(running) + len(joining)
