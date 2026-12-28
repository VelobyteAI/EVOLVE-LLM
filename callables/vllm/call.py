class Call:
    def __init__(self, number, again):
        self.number, self.again, self.rows = number, again, []

    def late(self, want, before, stream, first, end):
        return stream.put_off >= self.number or self.again and want == 1 and not before and not stream.told

    def settled(self, want, before, stream, first, end):
        return bool(stream.told) if stream.put_off >= self.number else stream.reaches(end) and all(side.token is not None for side in before)

    def has_news(self):
        told = [self.settled(*row) or self.late(*row) and None for row in self.rows if row[0]]
        return None if False in told else True in told or not told

    def holds(self, other):
        return other.number > self.number and other.has_news() and not {row[2] for row in self.rows}.isdisjoint(row[2] for row in other.rows)

    def ready(self, calls):
        news = self.has_news()
        return news or news is False and any(self.holds(other) for other in calls)

    def put_off(self):
        late = [bool(self.late(*row)) for row in self.rows]
        for off, (_, _, stream, _, _) in zip(late, self.rows):
            stream.put_off = max(stream.asked, stream.put_off) if off else stream.put_off
        return late
