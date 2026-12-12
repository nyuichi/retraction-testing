from collections import OrderedDict, deque


class Channel:
    """Bounded FIFO channel with cancellable sends and a single receiver."""

    def __init__(self, capacity, senders, eager):
        self.capacity = capacity
        self.eager = eager
        self.live = set(range(senders))
        self.closed = False
        self.buffer = deque()
        self.waiters = OrderedDict()
        self.reading = False

    def dispatch(self, action):
        result = self._step(*action)
        if not self.eager:
            return result

        events = [result]
        while True:
            before = len(events)
            for sender, label in enumerate(("resume_send(A)", "resume_send(B)")):
                status = self._finish(sender)
                if status not in ("idle", "pending"):
                    events.append((label, status))
            status = self._read(True)
            if status not in ("idle", "pending"):
                events.append(("resume_recv()", status))
            if len(events) == before:
                return tuple(events)

    def _step(self, op, sender=None, value=None):
        if op in ("send", "drop"):
            if sender not in self.live:
                return "dropped"
            if sender in self.waiters:
                return "busy"
            if op == "drop":
                self.live.remove(sender)
                return "ok"
            if self.closed:
                return "closed"
            if self.waiters or len(self.buffer) == self.capacity:
                self.waiters[sender] = value
                return "pending"
            self.buffer.append(value)
            return "sent"
        if op in ("resume_send", "cancel_send"):
            return self._finish(sender, cancel=op == "cancel_send")
        if op == "close":
            self.closed = True
            return "ok"
        if op in ("recv", "resume_recv"):
            return self._read(op == "resume_recv")
        if op == "cancel_recv":
            if not self.reading:
                return "idle"
            self.reading = False
            return "cancelled"
        raise ValueError(op)

    def _finish(self, sender, cancel=False):
        if sender not in self.waiters:
            return "idle"
        if cancel or self.closed:
            del self.waiters[sender]
            return "cancelled" if cancel else "closed"
        if next(iter(self.waiters)) != sender or len(self.buffer) == self.capacity:
            return "pending"
        self.buffer.append(self.waiters.pop(sender))
        return "sent"

    def _read(self, resume):
        if self.reading != resume:
            return "idle" if resume else "busy"
        if self.buffer:
            self.reading = False
            return f"item{self.buffer.popleft()}"
        if self.closed or not self.live:
            self.reading = False
            return "eof"
        self.reading = True
        return "pending"
