"""Compare TLC's results to the standalone Python breadth-first checker."""
import json
from pathlib import Path

base = Path(__file__).resolve().parent
runs = json.loads((base / "tlc-results/summary.json").read_text())["runs"]
controls = json.loads((base / "results/report.json").read_text())
seen = set()
for entry in runs:
    key = entry["capacity"], entry["senders"], entry["eager"]
    group, = [g for g in controls if key == (g["capacity"], g["senders"], g["eager"])]
    control = group["variants"][entry["variant"]]
    assert entry["equivalent"] == control["equivalent"]
    assert entry["extracted"] == control["states"]
    assert len(entry["trace"]) == len(control["witness"])
    assert (base / "tlc-results" / entry["log"]).is_file()
    seen.add((*key, entry["variant"]))
assert len(seen) == sum(len(g["variants"]) for g in controls) == len(runs) == 28
print("28/28 agree on verdict and shortest counterexample length")
