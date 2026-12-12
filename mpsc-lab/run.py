"""Rebuild all artifacts. Python 3.10+, standard library only."""
import json
from pathlib import Path

import spec
from certify import certificate
from compare import compare, minimize
from extract import extract, save
from interface import driver, explore, label
from mutants import make, PATCH

ROOT = Path(__file__).resolve().parent / "results"
ROOT.mkdir(exist_ok=True)


def check(cap, n, eager, write=False):
    actions, step = driver(lambda s, a: spec.step(s, a, cap), n, eager)
    expected = explore(spec.initial(n), actions, step)
    minimum, sb = minimize(expected)
    print(f"capacity={cap} senders={n} eager={eager} alphabet={len(actions)}"
          f" specification={len(expected)} -> {len(minimum)}")
    folder = ROOT if cap == 1 else ROOT / "capacity2"
    if write:
        folder.mkdir(exist_ok=True)
        save(folder / "spec.json", actions, expected)
        save(folder / "spec.min.json", actions, minimum)
        # Decorate state IDs with human-readable spec values for inspection.
        states = [spec.initial(n)]
        for state, row in zip(states, expected):
            for act, (idx, _) in zip(actions, row):
                target = step(state, act)[0]
                if idx == len(states):
                    states.append(target)
                assert target == states[idx]
        assert len(states) == len(expected)
        (folder / "states.json").write_text(json.dumps([s._asdict() for s in states]) + "\n")
    result = dict(capacity=cap, senders=n, eager=eager, alphabet=len(actions),
                  specification=len(expected), spec_min=len(minimum), variants={})
    for name in ["original", *PATCH]:
        inputs, actual = extract(name, cap, n, eager)
        assert inputs == actions
        reduced, ib = minimize(actual)
        path, pairs = compare(expected, actual)
        assert path == compare(minimum, reduced)[0]
        trace = []
        if path is not None:
            s = t = 0
            for index in path:
                s, want = expected[s][index]
                t, got = actual[t][index]
                trace.append([label(inputs[index]), want, got])
            assert want != got
        else:
            assert len(minimum) == len(reduced)
        if name == "original":
            assert path is None
        if write:
            save(folder / (name + ".json"), inputs, actual)
            if name == "original":
                save(folder / "original.min.json", inputs, reduced)
                # Both explorations use BFS in identical alphabet order; equivalent
                # machines' quotient classes have the same first reaching words.
                assert minimum == reduced
                (folder / "quotient.json").write_text(json.dumps(
                    {"spec_to_class": sb, "original_to_class": ib}) + "\n")
            if path:
                # Cross-check shortest witness by calling the actual methods,
                # without any state serialization or cloning.
                obj = make(name)(cap, n)
                for idx, (_, _, got) in zip(path, trace):
                    op, *args = actions[idx]
                    try:
                        observed = getattr(obj, op)(*args)
                    except OverflowError:
                        observed = "fault"
                    assert observed == got
        result["variants"][name] = dict(states=len(actual), minimal=len(reduced),
                                        pairs_discovered=pairs, equivalent=path is None,
                                        witness=trace)
        print(f"  {name:14} {len(actual):4} -> {len(reduced):4}  ",
              "equivalent" if not trace else f"{len(trace)}: " +
              " ".join(t[0] for t in trace) + f" [{want!r} != {got!r}]")
    if write:
        certificate(folder)
    return result


if __name__ == "__main__":
    runs = [check(1, 2, False, True), check(1, 2, True), check(1, 1, False),
            check(2, 2, False, True)]
    (ROOT / "report.json").write_text(json.dumps(runs, indent=2) + "\n")
