import sys
import time
from os.path import commonprefix
from threading import Condition, Lock, Thread

HELPERS, SLOW, AGAIN, MARKS = 4, 0.05, 20, 10_000
CALL, ALONE, ROW, MORE, GAP, GONE = 0.005, 0.025, 0.0002, 0.001, 1, 5
LATE, FAILED = object(), object()


class Reply:
    def __init__(self, whose, first, waited=0):
        self.whose, self.first, self.waited = whose, first, waited
        self.matcher, self.tokens, self.job, self.late, self.free = None, [], None, None, False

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


class Job:
    def __init__(self, reply, schema, make, texts, bits):
        self.reply, self.schema, self.make, self.texts, self.bits = reply, schema, make, texts, bits
        self.begun = self.done = self.tried = self.trusted = self.put_off = self.free = self.bound = False
        self.slowest = self.took = self.error = None

    def run(self, free):
        reply, start = self.reply, time.thread_time()
        try:
            if reply.matcher is None:
                reply.matcher = self.make()
            for place, text in enumerate(self.texts):
                if text is None:
                    continue
                known, begun = len(reply.tokens), time.thread_time()
                binds = reply.follow(text)
                between = time.thread_time()
                if binds:
                    self.free = not self.trusted and free(reply.matcher)
                    if not (self.trusted or self.tried or self.free):
                        self.put_off = True
                        break
                    self.bound = self.bound or not self.free
                    reply.matcher.fill_next_token_bitmask(self.bits, place)
                    self.slowest = max(self.slowest or 0, time.thread_time() - between, (between - begun) / max(1, len(reply.tokens) - known))
        except Exception as error:
            self.error = type(error).__name__
            reply.matcher, reply.tokens = None, []
        self.took = time.thread_time() - start


class Fillings:
    def __init__(self, blank, seconds, free):
        self.blank, self.seconds, self.free = blank, seconds, free
        self.replies, self.known, self.awaited = {}, {}, set()
        self.passed, self.trials, self.running, self.trying = {}, {}, {}, False
        self.lock = Lock()
        self.work, self.finished = Condition(self.lock), Condition(self.lock)
        for _ in range(HELPERS):
            Thread(target=self.help, daemon=True).start()

    def masks(self, rows, others=False):
        with self.lock:
            held, free = {job.schema for job in self.running}, len(self.running) < HELPERS
            jobs = [self.ask(*row) for row in rows]
            left = {job for job in jobs if not job.done}
            self.awaited = {job for job in left if free and job.schema not in held and self.ready(job)}
            alone = not others and left == set(jobs)
            if alone and not self.awaited:
                self.awaited = left
            begun, usual = time.monotonic(), CALL + ROW * len(rows)
            self.work.notify()
            while self.awaited and (rest := begun + (max(ALONE, usual) if alone and not any(job.done for job in jobs) else usual) - time.monotonic()) > 0:
                left = len(self.awaited)
                self.finished.wait(min(MORE, rest))
                len(self.awaited) == left and self.work.notify()
            self.awaited = set()
            return [self.told(sequence, job) for (sequence, *_), job in zip(rows, jobs)]

    def ask(self, sequence, schema, whose, make, texts):
        first = next(text for text in texts if text is not None)
        reply, now = self.replies.get(sequence), time.monotonic()
        waited = 0
        if reply and reply.whose is whose and first[: len(reply.first)] == reply.first:
            waited = reply.waited + (min(now - reply.late, GAP) if reply.late else 0)
        elif reply:
            self.drop(reply.job)
            reply = None
        if reply and reply.job and reply.job.texts != texts:
            job = reply.job
            self.drop(job)
            reply = None if job.begun and not job.done else reply
        if reply is None:
            reply = self.replies[sequence] = Reply(whose, first)
        reply.first, reply.waited, reply.late, reply.asked = first, waited, None, now
        if reply.job is None or reply.job.texts != texts:
            reply.job = Job(reply, schema, make, texts, self.blank(len(texts)))
            self.line(reply.job)
        return reply.job

    def line(self, job):
        (self.passed if self.ready(job) else self.trials.setdefault(job.schema, {}))[job] = None

    def told(self, sequence, job):
        reply = job.reply
        if job.done and job.error is None:
            return job.bits
        if job.done:
            why = f"its mask cannot be made: {job.error}"
        elif reply.waited > self.seconds:
            why = f"it has waited {self.seconds} s in all for its masks"
        else:
            reply.late = time.monotonic()
            return LATE
        print(f"a request with a schema fails, {why}", file=sys.stderr, flush=True)
        self.drop(job)
        del self.replies[sequence]
        return FAILED

    def drop(self, job):
        if job:
            job.reply.job = None
            self.passed.pop(job, None)
            jobs = self.trials.get(job.schema, {})
            jobs.pop(job, None)
            jobs or self.trials.pop(job.schema, None)

    def take(self):
        while (job := self.pick()) and job not in self.awaited and time.monotonic() - job.reply.asked > GONE:
            job.reply.job = None
        if job:
            job.begun, job.trusted, job.tried = True, self.quick(job.schema), not self.ready(job)
            self.trying = self.trying or job.tried
            self.running[job] = time.monotonic()
        return job

    def pick(self):
        stuck = {job.schema for job, since in self.running.items() if time.monotonic() - since > MORE}
        job = next((job for job in self.passed if job.schema not in stuck), None)
        if job:
            del self.passed[job]
        elif self.trials and not self.trying:
            schema = min(self.trials, key=lambda schema: (schema in self.known, self.known.get(schema, (0, 0))[0] > 0))
            jobs = self.trials.pop(schema)
            job = next(iter(jobs))
            del jobs[job]
            if jobs:
                self.trials[schema] = jobs
        return job

    def help(self):
        while True:
            with self.lock:
                while (job := self.take()) is None:
                    self.work.wait()
            job.run(self.free)
            with self.lock:
                self.end(job)

    def end(self, job):
        del self.running[job]
        job.done, job.reply.free = not job.put_off, job.free
        if job.put_off:
            job.begun = job.put_off = False
            if job.reply.job is job:
                self.line(job)
        if job.tried:
            self.trying = False
        if job.done and job.slowest is not None and (job.bound or job.slowest > CALL):
            self.mark(job.schema, job.slowest > SLOW, job.took)
        if job in self.awaited:
            self.awaited.discard(job)
            self.awaited or self.finished.notify()

    def quick(self, schema):
        owed, last = self.known.get(schema, (AGAIN, 0))
        return not owed and last <= CALL

    def ready(self, job):
        return self.quick(job.schema) or job.reply.free and job.schema not in self.known

    def mark(self, schema, slow, last):
        owed, _ = self.known.get(schema, (0, 0))
        self.known[schema] = AGAIN if slow or owed and last > CALL else max(0, owed - 1), last
        if self.quick(schema):
            self.passed.update(self.trials.pop(schema, {}))
        elif jobs := {job: None for job in self.passed if job.schema == schema}:
            self.passed = {job: None for job in self.passed if job not in jobs}
            self.trials.setdefault(schema, {}).update(jobs)
        if len(self.known) > MARKS:
            del self.known[next(iter(self.known))]
