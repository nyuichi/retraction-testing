"""The shared vocabulary. No expected outputs or scheduling rules of the channel."""
def alphabet(n):
    return ([("send", i, v) for i in range(n) for v in (0, 1)]
            + [("recv",), ("close",)]
            + [(op, i) for op in ("cancel_send", "resume_send", "drop") for i in range(n)]
            + [("resume_recv",), ("cancel_recv",)])


def label(a):
    name, *args = a
    if args:
        args[0] = chr(65 + args[0])
    return f"{name}({', '.join(map(str, args))})"


def explore(start, actions, advance, limit=None):
    ids = {start: 0}
    states = [start]
    rows = []
    for state in states:
        row = []
        for a in actions:
            dest, out = advance(state, a)
            if dest not in ids:
                if limit and len(ids) >= limit:
                    raise ValueError("candidate state limit reached, inconclusive")
                ids[dest] = len(states)
                states.append(dest)
            row.append((ids[dest], out))
        rows.append(row)
    return rows


def driver(step, n, eager):
    # Eager policy: run all ready calls after every external action until quiescent.
    # The observation includes each completion in A, B, ... , receiver scan order.
    actions = alphabet(n)
    if not eager:
        return actions, step
    ticks = [a for a in actions if a[0].startswith("resume_")]

    def macro(s, a):
        s, out = step(s, a)
        result = [out]
        while True:
            old = len(result)
            for tick in ticks:
                s, status = step(s, tick)
                if status not in ("idle", "pending"):
                    result.append((label(tick), status))
            if len(result) == old:
                return s, tuple(result)
    return [a for a in actions if a not in ticks], macro
