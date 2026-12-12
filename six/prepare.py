from mutants import PATCH
from pathlib import Path
import ast
names=dict(zip("kq rs tx vm wz yp".split(),PATCH))
def source(name):
    src=Path("channel.py").read_text().split('class AsyncChannel')[0]
    if name!='original':
        a,b=PATCH[name]
        assert src.count(a)==1
        src=src.replace(a,b)
    src=src.replace('        for i in ():\n            self.tickets[i][1].set()\n','').replace('        if False:\n            self.reader.set()\n','').replace('import asyncio','')
    tree=ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n,(ast.Module,ast.ClassDef)) and ast.get_docstring(n):
            n.body.pop(0)
    return ast.unparse(tree)+'\n'
if __name__=='__main__':
    for tag,name in names.items():
        Path(tag).mkdir(exist_ok=True)
        Path(tag,'channel.py').write_text(source(name))
