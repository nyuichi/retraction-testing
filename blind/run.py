"""Run TLC directly on two specs, or audit either against actual API transitions."""
import argparse
import json
from pathlib import Path
import pickle
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def alphabet(n, eager):
    keys = [("send", i, v) for i in range(n) for v in range(2)]
    keys += [("recv",), ("close",), ("cancel_recv",)]
    keys += [(name, i) for name in ("drop", "cancel_send") for i in range(n)]
    keys += [("resume_send", i) for i in range(n)] + [("resume_recv",)]
    return keys


def encode(x):
    if type(x) in (list, tuple):
        return "<<" + ",".join(map(encode, x)) + ">>"
    assert type(x) in (str, int), x
    return json.dumps(x)


def execute(cap, n, eager, ops):
    from trial1.channel import Channel
    seed = pickle.dumps(Channel(cap, n, eager))
    states = [seed]
    ids = {seed: 0}
    rows = []
    for src in states:
        row = []
        for a in ops:
            instance = pickle.loads(src)
            output = instance.dispatch(a)
            dest = pickle.dumps(instance)
            if dest not in ids:
                ids[dest] = len(states)
                states.append(dest)
            row.append((ids[dest], output))
        rows.append(row)
    return rows


def check(job):
    mode, cap, n, eager, jar = job
    title = f"{mode}-c{cap}-n{n}-{'eager' if eager else 'manual'}"
    dest = ROOT / 'results' / title
    dest.mkdir(exist_ok=True, parents=True)
    ops = alphabet(n, eager)
    main = 'Compare' if mode == 'specs' else 'Audit'
    (dest/'Inputs.tla').write_text("---- MODULE Inputs ----\nOps == " + encode(ops) + "\n====\n")
    (dest/(main+'.cfg')).write_text(
        f"CONSTANTS Capacity = {cap}\n Senders = {n}\n Eager = {str(eager).upper()}\n"
        "INIT Init\nNEXT Next\nINVARIANT SameOutput\n")
    code = (ROOT/(main+'.tla')).read_text()
    count = None
    if mode != 'specs':
        if mode == 'replay':
            code = code.replace('INSTANCE MPSC', 'INSTANCE Recovered')
        rows = execute(cap, n, eager, ops)
        count = len(rows)
        (dest/'Executed.tla').write_text("---- MODULE Executed ----\nRows == <<\n"
             + ",\n".join(map(encode,rows)) + "\n>>\n====\n")
    (dest/(main+'.tla')).write_text(code)
    if mode != 'replay':
        shutil.copyfile(ROOT/'MPSC.tla', dest/'MPSC.tla')
    if mode != 'audit':
        shutil.copyfile(ROOT/'trial2/Recovered.tla', dest/'Recovered.tla')
    with TemporaryDirectory() as tmp:
        p = subprocess.run(['java','-XX:+UseParallelGC','-Xmx768m','-Xss4m',
            '-XX:ActiveProcessorCount=2','-cp',str(jar),'tlc2.TLC','-workers','1',
            '-fp','0','-metadir',tmp,'-config',main+'.cfg',main+'.tla'],
            text=True,capture_output=True,cwd=dest,timeout=180)
    log = (p.stdout+p.stderr).replace(str(dest),'.')
    (dest/'tlc.log').write_text(log)
    ok = p.returncode == 0 and 'No error has been found' in log
    if not ok and 'Invariant SameOutput is violated' not in log:
        raise RuntimeError(title + '\n' + log[-1800:])
    distinct = int(re.search(r'([0-9,]+) distinct states found',log)[1].replace(',',''))
    print(title, 'PASS' if ok else 'MISMATCH', distinct, flush=True)
    return dict(mode=mode,capacity=cap,senders=n,eager=eager,inputs=len(ops),
        implementation_states=count,tlc_states=distinct,equivalent=ok,log=title+'/tlc.log')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('jar', type=Path)
    parser.add_argument('modes',nargs='*',default=['specs','audit','replay'])
    args = parser.parse_args()
    for mode in args.modes:
        assert mode in ('specs','audit','replay')
        jobs = [(mode,c,n,e,args.jar.resolve(strict=True)) for c in (1,2)
                for n,e in [(2,False),(1,False),(2,True),(1,True)]]
        with ThreadPoolExecutor(3) as pool:
            data = list(pool.map(check,jobs))
        (ROOT/'results'/(mode+'.json')).write_text(json.dumps(data,indent=2)+'\n')
