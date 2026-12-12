"""Generate the concrete machine only. The reference semantics is in tla/MPSC.tla."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from extract import extract
from interface import label
from mutants import PATCH

ROOT = Path(__file__).resolve().parent
NAMES = ["original", *PATCH]


def tla(x):
    if isinstance(x, tuple) and len(x) == 2 and x[0] == "item":
        return json.dumps("item" + str(x[1]))
    if isinstance(x, (tuple, list)):
        return "<<" + ",".join(map(tla, x)) + ">>"
    return json.dumps(x)


def emit(folder, name, capacity, n, eager, custom=None):
    acts, rows = extract(name, capacity, n, eager) if custom is None else custom
    for filename in ("MPSC.tla", "Equivalence.tla"):
        shutil.copyfile(ROOT / "tla" / filename, folder / filename)
    (folder / "Extracted.tla").write_text(
        "--------------------------- MODULE Extracted ----------------------------\n"
        + "Inputs == " + tla(acts) + "\nLabels == " + tla([label(a) for a in acts])
        + "\nEdges == <<\n" + ",\n".join(map(tla, rows))
        + "\n>>\n========================================================================\n")
    (folder / "Equivalence.cfg").write_text(
        f"CONSTANTS Capacity = {capacity}\n          Senders = {n}\n          Eager = {str(eager).upper()}\n"
        "INIT Init\nNEXT Next\nINVARIANT SameOutput\n")
    return len(rows)


def check(job, custom=None):
    jar, dest, cap, n, eager, name = job
    tag = f"c{cap}-n{n}-{'eager' if eager else 'manual'}-{name}"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        size = emit(p, name, cap, n, eager, custom)
        # Save generated input for reproducing a single run directly with Java.
        if n == 2 and not eager and name in ("original", "lost_handoff"):
            outdir = dest / tag
            outdir.mkdir(parents=True, exist_ok=True)
            for f in p.iterdir():
                shutil.copyfile(f, outdir / f.name)
        proc = subprocess.run(["java", "-XX:+UseParallelGC", "-Xmx768m", "-Xss4m",
                               "-XX:ActiveProcessorCount=2", "-cp", str(jar), "tlc2.TLC",
                               "-workers", "1", "-fp", "0", "-config", "Equivalence.cfg",
                               "Equivalence.tla"], cwd=p, capture_output=True, text=True,
                              timeout=180)
        log = (proc.stdout + proc.stderr).replace(str(p), ".")
        (dest / (tag + ".log")).write_text(log)
        passed = proc.returncode == 0 and "Model checking completed. No error has been found." in log
        violated = "Invariant SameOutput is violated" in log and proc.returncode != 0
        if not (passed or violated):
            raise RuntimeError(tag + "\n" + log[-2100:])
        stats = re.search(r"([\d,]+) states generated, ([\d,]+) distinct states found", log)
        trace = re.findall(r'last = "([^"]+)"', log)[1:]
        assert passed or trace
        print(tag, "PASS" if passed else "MISMATCH", *trace, flush=True)
        return dict(variant=name, capacity=cap, senders=n, eager=eager,
                    equivalent=passed, extracted=size, trace=trace,
                    distinct=int(stats[2].replace(",","")), log=tag+".log")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    jar = args.jar.resolve(strict=True)
    dest = ROOT / "tlc-results"
    dest.mkdir(exist_ok=True)
    configs = [(1,2,False),(2,2,False)]
    if not args.quick:
        configs += [(1,1,False), (1,2,True)]
    variants = ["original", "lost_handoff"] if args.quick else NAMES
    jobs = [(jar, dest, cap, n, eager, v)
            for cap, n, eager in configs for v in variants]
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(check, jobs))
    report = dict(jar_sha256=hashlib.sha256(jar.read_bytes()).hexdigest(), runs=results)
    (dest / ("quick.json" if args.quick else "summary.json")).write_text(
        json.dumps(report, indent=2) + "\n")
