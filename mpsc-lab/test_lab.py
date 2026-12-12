"""Real asyncio regression plus checks on the finite experiment."""
import asyncio
import unittest
from collections import Counter

import spec
from channel import AsyncChannel
from compare import compare, minimize
from extract import extract
from interface import driver, explore
from mutants import make, PATCH


async def handoff(name):
    ch = AsyncChannel(core=make(name))
    assert await ch.send(0, 0) == "sent"
    a = asyncio.create_task(ch.send(0, 1))
    b = asyncio.create_task(ch.send(1, 1))
    try:
        await asyncio.sleep(0)
        assert not a.done() and not b.done() and list(ch.core.queue) == [0, 1]
        # Immediate read makes A runnable. No event loop turn between read and cancel.
        assert await ch.recv() == ("item", 0)
        assert ch.core.tickets[0][1].is_set()
        assert a.cancel()
        try:
            await a
        except asyncio.CancelledError:
            pass
        assert a.cancelled()
        await asyncio.sleep(0)
        if b.done():
            status = b.result()
            assert ch.core.used == 1 and await ch.recv() == ("item", 1)
            return status
        assert ch.core.used == 0 and list(ch.core.queue) == [1]
        assert not ch.core.tickets[1][1].is_set()
        return "pending"
    finally:
        for task in (a, b):
            task.cancel()
        await asyncio.gather(a, b, return_exceptions=True)


class AsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_handoff(self):
        self.assertEqual(await handoff("original"), "sent")
        self.assertEqual(await handoff("lost_handoff"), "pending")

    async def test_receiver_cancel(self):
        ch = AsyncChannel()
        r = asyncio.create_task(ch.recv())
        await asyncio.sleep(0)
        self.assertEqual(await ch.send(1, 0), "sent")
        r.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await r
        self.assertEqual(await ch.recv(), ("item", 0))

    async def test_close(self):
        ch = AsyncChannel()
        await ch.send(0, 0)
        a = asyncio.create_task(ch.send(0, 1))
        b = asyncio.create_task(ch.send(1, 1))
        await asyncio.sleep(0)
        ch.close()
        self.assertEqual(await asyncio.wait_for(asyncio.gather(a, b), 1), ["closed", "closed"])
        self.assertEqual(await ch.recv(), ("item", 0))
        self.assertEqual(await ch.recv(), "eof")

    async def test_last_drop(self):
        ch = AsyncChannel()
        r = asyncio.create_task(ch.recv())
        await asyncio.sleep(0)
        ch.drop(0)
        await asyncio.sleep(0)
        self.assertFalse(r.done())
        ch.drop(1)
        self.assertEqual(await asyncio.wait_for(r, 1), "eof")

    async def test_fifo(self):
        ch = AsyncChannel()
        await ch.send(1, 0)
        a = asyncio.create_task(ch.send(0, 1))
        b = asyncio.create_task(ch.send(1, 0))
        await asyncio.sleep(0)
        self.assertEqual(await ch.recv(), ("item", 0))
        self.assertEqual(await asyncio.wait_for(a, 1), "sent")
        self.assertEqual(await ch.recv(), ("item", 1))
        self.assertEqual(await asyncio.wait_for(b, 1), "sent")
        self.assertEqual(await ch.recv(), ("item", 0))


class FiniteTests(unittest.TestCase):
    def test_results(self):
        for eager in (False, True):
            acts, step = driver(lambda s, a: spec.step(s, a, 1), 2, eager)
            ref = explore(spec.initial(2), acts, step)
            for name in ["original", *PATCH]:
                inputs, rows = extract(name, eager=eager)
                self.assertEqual(acts, inputs)
                trace, _ = compare(ref, rows)
                equal = name == "original" or (eager and name in {"lost_handoff", "barging"})
                self.assertEqual(trace is None, equal)
                if not eager and name == "lost_handoff":
                    self.assertEqual(len(trace), 6)

    def test_quotient(self):
        acts, step = driver(lambda s, a: spec.step(s, a, 2), 2, False)
        ref = explore(spec.initial(2), acts, step)
        inputs, rows = extract(capacity=2)
        self.assertEqual(acts, inputs)
        self.assertEqual((len(ref), len(rows)), (560, 1120))
        a, left = minimize(ref)
        b, right = minimize(rows)
        self.assertEqual(len(a), 392)
        self.assertEqual(a, b)
        self.assertEqual(Counter(right), Counter(left) + Counter(left))


if __name__ == "__main__":
    unittest.main()
