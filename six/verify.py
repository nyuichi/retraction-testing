from prepare import names
from pathlib import Path
import json,re,ast
from mutants import make
from importlib import import_module

rows=json.loads(Path('results/summary.json').read_text())
assert len(rows)==72
idx={(r['tag'],r['capacity'],r['senders'],r['mode']):r for r in rows}
def last(r,key):
    log=Path('results',r['log']).read_text()
    return re.findall(key+r' = "([^"]+)"',log)[-1]
def run(cls,cap,n,actions):
    c=cls(cap,n)
    out=[]
    for a in actions:
        try:
            response=getattr(c,a[0])(*a[1:])
            out.append('item'+str(response[1]) if isinstance(response,tuple) else response)
        except OverflowError:
            out.append('fault')
    return out

with open('traces.md','w') as f:
    print('# TLCの最短反例とPythonでの再現結果\n',file=f)
    for cap,n in [(1,2),(2,2),(1,1),(2,1)]:
        print(f'## 容量{cap}、送信者{n}人\n',file=f)
        for tag,name in names.items():
            s,r,a=[idx[tag,cap,n,m] for m in ('specs','replay','audit')]
            assert r['equivalent']
            assert s['equivalent']==a['equivalent']
            assert len(s['trace'])==len(a['trace'])
            if s['equivalent']:
                print(f'- {tag} {name} は同値です。',file=f)
                continue
            acts=[ast.literal_eval('['+x[2:-2]+']') for x in s['trace']]
            expected=run(make('original'),cap,n,acts)
            actual=run(make(name),cap,n,acts)
            assert actual==run(import_module(tag+'.channel').Channel,cap,n,acts)
            assert expected[:-1]==actual[:-1] and expected[-1]!=actual[-1]
            assert expected[-1]==last(s,'expected') and actual[-1]==last(s,'actual')
            seq=' → '.join(op+'('+', '.join(map(str,args))+')' for op,*args in acts)
            print(f'- {tag} {name}（{len(acts)}操作） `{seq}` で元仕様は `{expected[-1]}`、復元仕様と変異実装は `{actual[-1]}` を返しました。',file=f)
        print(file=f)
print('All 72 checks verified.')
