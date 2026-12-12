"""Bounded MPSC with FIFO admission. All operations belong to one event loop."""
import asyncio
from collections import deque


class Flag:
    """Manual executor's waker. The asyncio adapter uses asyncio.Event instead."""
    def __init__(self):
        self.ready = False

    def set(self):
        self.ready = True

    def is_set(self):
        return self.ready


class Channel:
    def __init__(self, capacity=1, senders=2, event=Flag):
        if capacity < 1 or senders < 1:
            raise ValueError("positive capacity and sender count required")
        self.event = event
        self.open = [True] * senders
        self.closed = False
        self.reader = None
        self.ring = [None] * capacity
        self.head = self.used = 0
        self.queue = deque()
        self.tickets = [None] * senders

    def _write(self, value):
        if self.used >= len(self.ring):
            raise OverflowError("no free slot")
        self.ring[(self.head + self.used) % len(self.ring)] = value
        self.used += 1
        if self.reader is not None:
            self.reader.set()
        return "sent"

    def _notify_head(self):
        if self.queue and self.used < len(self.ring):
            self.tickets[self.queue[0]][1].set()

    def send(self, i, value):
        if not self.open[i]:
            return "dropped"
        if self.tickets[i] is not None:
            return "busy"
        if self.closed:
            return "closed"
        if self.used < len(self.ring) and not self.queue:
            return self._write(value)
        self.tickets[i] = (value, self.event())
        self.queue.append(i)
        return "pending"

    def resume_send(self, i):
        ticket = self.tickets[i]
        if ticket is None:
            return "idle"
        if not ticket[1].is_set():
            return "pending"
        self.queue.remove(i)
        self.tickets[i] = None
        if self.closed:
            return "closed"
        result = self._write(ticket[0])
        self._notify_head()
        return result

    def cancel_send(self, i):
        if self.tickets[i] is None:
            return "idle"
        self.queue.remove(i)
        self.tickets[i] = None
        self._notify_head()
        return "cancelled"

    def recv(self):
        if self.reader is not None:
            return "busy"
        if self.used:
            value = self.ring[self.head]
            self.ring[self.head] = None
            self.head = (self.head + 1) % len(self.ring)
            self.used -= 1
            self._notify_head()
            return ("item", value)
        if self.closed or not any(self.open):
            return "eof"
        self.reader = self.event()
        return "pending"

    def resume_recv(self):
        if self.reader is None:
            return "idle"
        if not self.reader.is_set():
            return "pending"
        self.reader = None
        return self.recv()

    def cancel_recv(self):
        if self.reader is None:
            return "idle"
        self.reader = None
        return "cancelled"

    def close(self):
        self.closed = True
        for i in self.queue:
            self.tickets[i][1].set()
        if self.reader is not None:
            self.reader.set()
        return "ok"

    def drop(self, i):
        if not self.open[i]:
            return "dropped"
        if self.tickets[i] is not None:
            return "busy"
        self.open[i] = False
        if not any(self.open) and self.reader is not None:
            self.reader.set()
        return "ok"


class AsyncChannel:
    """One outstanding call per endpoint. Cancellation is effective until commit."""
    def __init__(self, capacity=1, senders=2, core=Channel):
        self.core = core(capacity, senders, asyncio.Event)

    async def send(self, i, value):
        c = self.core
        status = c.send(i, value)
        if status == "pending":
            try:
                await c.tickets[i][1].wait()
            except asyncio.CancelledError:
                c.cancel_send(i)
                raise
            status = c.resume_send(i)
        return status

    async def recv(self):
        c = self.core
        status = c.recv()
        if status == "pending":
            try:
                await c.reader.wait()
            except asyncio.CancelledError:
                c.cancel_recv()
                raise
            status = c.resume_recv()
        return status

    def close(self):
        return self.core.close()

    def drop(self, i):
        return self.core.drop(i)
