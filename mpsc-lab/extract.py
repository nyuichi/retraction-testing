"""Extract just from the implementation and input alphabet, without importing spec."""
import json
import pickle
from pathlib import Path

from interface import driver, explore, label
from mutants import make, PATCH


def advance(key, a):
    if key is None:
        return None, "fault"
    c = pickle.loads(key)
    try:
        out = getattr(c, a[0])(*a[1:])
    except OverflowError:
        return None, "fault"
    return pickle.dumps(c, protocol=4), out


def extract(name="original", capacity=1, n=2, eager=False):
    start = pickle.dumps(make(name)(capacity, n), protocol=4)
    actions, transition = driver(advance, n, eager)
    return actions, explore(start, actions, transition)


def save(path, actions, rows):
    path.write_text(json.dumps({"initial": 0, "actions": list(map(label, actions)),
                                "rows": rows}, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent / "results"
    for capacity, directory in ((1, root), (2, root / "capacity2")):
        directory.mkdir(parents=True, exist_ok=True)
        for name in ["original", *PATCH]:
            actions, rows = extract(name, capacity)
            save(directory / (name + ".json"), actions, rows)
            print(capacity, name, len(rows), "states")
