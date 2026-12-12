"""Minimize deterministic output machines and compare by breadth-first product."""
from collections import deque


def minimize(rows):
    block = [0] * len(rows)
    while True:
        ids = {}
        new = []
        for row in rows:
            shape = tuple((out, block[t]) for t, out in row)
            new.append(ids.setdefault(shape, len(ids)))
        if new == block:
            break
        block = new
    quotient = [None] * len(ids)
    for i, row in enumerate(rows):
        quotient[block[i]] = [(block[t], out) for t, out in row]
    return quotient, block


def compare(left, right):
    prev = {(0, 0): None}
    work = deque(prev)
    while work:
        p, q = work.popleft()
        for j, ((u, x), (v, y)) in enumerate(zip(left[p], right[q], strict=True)):
            if x != y:
                path = [j]
                point = p, q
                while prev[point] is not None:
                    point, j = prev[point]
                    path.append(j)
                return path[::-1], len(prev)
            if (u, v) not in prev:
                prev[u, v] = ((p, q), j)
                work.append((u, v))
    return None, len(prev)
