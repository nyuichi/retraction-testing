"""Single-site mutations. Only source from the local channel.py is used."""
import sys
import types
from pathlib import Path
from channel import Channel

PATCH = {
    "lost_handoff": ('        self._notify_head()\n        return "cancelled"',
                     '        return "cancelled"'),
    "barging": (" < len(self.ring) and not self.queue:", " < len(self.ring):"),
    "close_sleep": ("        for i in self.queue:", "        for i in ():"),
    "drop_sleep": ("if not any(self.open) and self.reader is not None:", "if False:"),
    "lifo": ("self.queue.append(i)", "self.queue.appendleft(i)"),
    "discard": ("self.closed = True", "self.closed = True\n        self.used = 0"),
}


def make(name):
    if name == "original":
        return Channel
    module_name = "_mpsc_" + name
    if module_name not in sys.modules:
        src = Path(__file__).with_name("channel.py").read_text(encoding="utf-8")
        before, after = PATCH[name]
        assert src.count(before) == 1
        mod = types.ModuleType(module_name)
        sys.modules[module_name] = mod
        exec(compile(src.replace(before, after), module_name, "exec"), mod.__dict__)
    return sys.modules[module_name].Channel
