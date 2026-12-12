"""Construct a refinement map using only two exported Mealy tables. No channel imports."""
import json
from collections import Counter
from pathlib import Path


def read(path):
    doc = json.loads(path.read_text())
    assert doc["initial"] == 0 and len(set(doc["actions"])) == len(doc["actions"])
    rows = doc["rows"]
    for row in rows:
        assert len(row) == len(doc["actions"])
        assert all(0 <= t < len(rows) for t, _ in row)
    return doc["actions"], rows


def check_map(concrete, abstract, mapping):
    assert mapping[0] == 0 and len(mapping) == len(concrete)
    for i, row in enumerate(concrete):
        target = abstract[mapping[i]]
        for (j, obs), (k, want) in zip(row, target, strict=True):
            assert obs == want and mapping[j] == k


def synthesize(concrete, abstract):
    # Pair states by runs on the same word. A functional relation need not exist
    # between arbitrary equivalent, nonminimal machines; fail explicitly then.
    mapping = [None] * len(concrete)
    mapping[0] = 0
    work = [0]
    for i in work:
        for (j, x), (k, y) in zip(concrete[i], abstract[mapping[i]], strict=True):
            if x != y:
                raise ValueError("different outputs")
            if mapping[j] is None:
                mapping[j] = k
                work.append(j)
            elif mapping[j] != k:
                raise ValueError("relation is not a function into the raw specification")
    assert len(work) == len(concrete)
    check_map(concrete, abstract, mapping)
    return mapping


def certificate(folder):
    alphabet, concrete = read(folder / "original.json")
    other, abstract = read(folder / "spec.json")
    assert alphabet == other
    mapping = synthesize(concrete, abstract)
    dest = folder / "refinement.json"
    dest.write_text(json.dumps(mapping) + "\n")
    check_map(concrete, abstract, json.loads(dest.read_text()))
    fibers = Counter(mapping)
    assert set(fibers) == set(range(len(abstract)))
    print(f"{len(concrete)} -> {len(abstract)}, preimage sizes {dict(Counter(fibers.values()))},"
          f" checked {len(concrete) * len(alphabet)} transitions")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent / "results"
    certificate(root)
    certificate(root / "capacity2")
