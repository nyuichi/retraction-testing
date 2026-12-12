"""Pure Mealy specification. No wake flags, ring indices, or implementation imports."""
from typing import NamedTuple


class State(NamedTuple):
    live: int
    closed: bool = False
    messages: tuple = ()
    senders: tuple = ()   # (sender, value), oldest first
    receiving: bool = False


def initial(n):
    return State((1 << n) - 1)


def step(s, action, capacity):
    op, *args = action
    buf, q = s.messages, s.senders
    ended = s.closed or s.live == 0
    if op == "close":
        return s._replace(closed=True), "ok"
    if op == "cancel_recv":
        return s._replace(receiving=False), "cancelled" if s.receiving else "idle"
    if op in ("recv", "resume_recv"):
        if op == "recv" and s.receiving:
            return s, "busy"
        if op == "resume_recv" and not s.receiving:
            return s, "idle"
        if buf:
            return s._replace(messages=buf[1:], receiving=False), ("item", buf[0])
        if ended:
            return s._replace(receiving=False), "eof"
        return s._replace(receiving=True), "pending"

    i = args[0]
    own = [x for x in q if x[0] == i]
    if op in ("drop", "send"):
        if not (s.live & (1 << i)):
            return s, "dropped"
        if own:
            return s, "busy"
        if op == "drop":
            return s._replace(live=s.live ^ (1 << i)), "ok"
        if s.closed:
            return s, "closed"
        if q or len(buf) == capacity:
            return s._replace(senders=q + ((i, args[1]),)), "pending"
        return s._replace(messages=buf + (args[1],)), "sent"

    assert op in ("resume_send", "cancel_send")
    if not own:
        return s, "idle"
    rest = tuple(x for x in q if x[0] != i)
    if op == "cancel_send":
        return s._replace(senders=rest), "cancelled"
    if s.closed:
        return s._replace(senders=rest), "closed"
    if q[0][0] == i and len(buf) < capacity:
        return s._replace(senders=rest, messages=buf + (q[0][1],)), "sent"
    return s, "pending"
