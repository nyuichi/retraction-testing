"""Build a source-only packet or score a reviewed, trusted candidate."""
import argparse
import ast
import importlib.util
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from compare import compare, minimize
from extract import extract
from interface import explore, label
from mutants import PATCH

HERE = Path(__file__).resolve().parent


def packet(name, dest):
    src = (HERE / "channel.py").read_text(encoding="utf-8")
    if name != "original":
        a, b = PATCH[name]
        assert src.count(a) == 1
        src = src.replace(a, b)
    tree = ast.parse(src)
    # Remove prose, including docstrings and comments, for every variant.
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if ast.get_docstring(node) is not None:
                node.body.pop(0)
    text = ast.unparse(tree) + "\n"
    assert ast.dump(ast.parse(text)) == ast.dump(tree)
    with ZipFile(dest, "w", compression=ZIP_DEFLATED) as z:
        z.writestr("channel.py", text)
        z.write(HERE / "REVIEW.md", "REVIEW.md")


def score(name, path, jar):
    # This intentionally executes the supplied Python file. Review it first.
    info = importlib.util.spec_from_file_location("candidate", path)
    mod = importlib.util.module_from_spec(info)
    import sys
    sys.modules[info.name] = mod
    info.loader.exec_module(mod)
    success = True
    for cap in (1, 2):
        actions, actual = extract(name, cap, 2)
        def advance(s, a):
            return mod.step(s, a, cap)
        proposed = explore(mod.initial(2), actions, advance, limit=50000)
        if jar:
            from check_tlc import check
            dest = HERE / "candidate-results"
            dest.mkdir(exist_ok=True)
            for row in proposed:
                for _, out in row:
                    if out not in {"dropped", "busy", "closed", "pending", "sent",
                                   "idle", "cancelled", "ok", "eof", "fault",
                                   ("item", 0), ("item", 1)}:
                        raise ValueError(f"unknown output {out!r}")
            print("TLC: TLA+ specification vs candidate")
            check((jar.resolve(strict=True), dest, cap, 2, False, "candidate"),
                  (actions, proposed))
        witness, _ = compare(actual, proposed)
        print(f"capacity={cap}: candidate={len(proposed)}, minimal={len(minimize(proposed)[0])}")
        if witness is None:
            print("equivalent to implementation")
        else:
            success = False
            i = j = 0
            print("Shortest discrepancy (implementation | candidate)")
            for k in witness:
                i, x = actual[i][k]
                j, y = proposed[j][k]
                print(f"  {label(actions[k])}: {x!r} | {y!r}")
    return 0 if success else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("packet", "score"))
    parser.add_argument("variant", choices=["original", *PATCH])
    parser.add_argument("path", type=Path)
    parser.add_argument("--jar", type=Path, help="Also run TLC against the original TLA+ specification")
    args = parser.parse_args()
    if args.action == "packet":
        packet(args.variant, args.path)
    else:
        raise SystemExit(score(args.variant, args.path, args.jar))
