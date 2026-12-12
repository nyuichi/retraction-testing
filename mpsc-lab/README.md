# Exploring a bounded MPSC channel directly

[日本語](README.ja.md)

When a receive frees a slot, the first waiting sender can run. It may also be cancelled before it runs. The choice of scheduler determines whether the model can expose a missed wake-up in that interval.

## TLC results

Each row includes one baseline and six single-site mutations. The baseline passed every check. Numbers are shortest counterexample lengths. A dash means the mutation was indistinguishable under those inputs.

| Capacity / senders / scheduler | Lost handoff | Bypass | Close misses senders | Drop misses reader | LIFO | Discard |
|---|---:|---:|---:|---:|---:|---:|
| 1 / 2 / manual | 6 | 4 | 4 | 4 | 5 | 3 |
| 2 / 2 / manual | 7 | 5 | 5 | 4 | 6 | 4 |
| 1 / 1 / manual | — | — | 3 | 3 | — | 3 |
| 1 / 2 / eager | — | — | 3 | 3 | 4 | 3 |

For the [lost handoff](tlc-results/c1-n2-manual-lost_handoff.log), A fills the channel, then A and B queue. A receive wakes A, which cancels before running. B remains pending with a free slot. Trying to resume B leaves the mutated implementation in state 176. The eager scheduler completes A before cancellation is possible. The handoff test in [test_lab.py](test_lab.py) also exercises this sequence with asyncio tasks.

## Model and extraction

- [MPSC.tla](tla/MPSC.tla) specifies the channel. The [Python reference](spec.py) is a separate cross-check. TLC never reads it.
- [Channel](channel.py) stores a ring buffer, FIFO waiters and wake flags. Each endpoint can have one outstanding operation. Closing rejects new and uncommitted sends. The receiver drains buffered values before EOF on close or after all senders drop.
- [extract.py](extract.py) serializes the complete core state and invokes each operation in every reachable state. The core uses atomic calls and messages 0 and 1. The asyncio adapter shares that core. We do not enumerate event-loop internals.
- Manual scheduling exposes resumes as inputs. Eager scheduling scans A, B and the receiver until no call completes. At most three calls can complete, so three scans suffice. The eager alphabet omits explicit resumes here.
- [check_tlc.py](check_tlc.py) emits the implementation table. [Equivalence.tla](tla/Equivalence.tla) checks matching responses for each shared input. Determinism makes this sufficient for all finite input sequences. Successful logs include TLC fingerprint collision estimates. The Python checker uses full state keys and shares the extractor.

## Refinement map

For capacity two and two senders, [certify.py](certify.py) pairs states reached by matching input sequences. It constructs a function from 1,120 implementation states to 560 Python reference states and checks outputs and successor correspondence on all 15,680 transitions. Each reference state has two preimages. Implementation states 0 and 9 differ in ring position after one send and receive, yet both map to the initial reference state.

Both machines minimize to 392 states. For example, queued message values after close cannot affect future responses. TLC uses the original tables before minimization.

## Reproduce

Use Python 3.12 and OpenJDK 21 from this directory. Keep assertions enabled.

```sh
curl -fL https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar -o tla2tools.jar
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  tla2tools.jar" | sha256sum -c -
python3 check_tlc.py tla2tools.jar
python3 run.py
python3 verify.py
python3 -m unittest -v
```

The full run covers 28 cases. Use `--quick` for the baseline and lost handoff at both capacities. To replay one saved model directly, run the following commands.

```sh
cd tlc-results/c1-n2-manual-original
java -XX:+UseParallelGC -Xmx768m -Xss4m -cp ../../tla2tools.jar tlc2.TLC -workers 1 -fp 0 -config Equivalence.cfg Equivalence.tla
```

See the [TLC summary](tlc-results/summary.json) and [Python results](results/report.json). The tables in results/ and results/capacity2/ use state IDs for rows and the recorded action order for columns. The entry at index i in refinement.json gives the reference state ID for implementation state i.

## Optional review exercise

The [six-agent experiment](../six/README.md) used TLA+. The following helper instead accepts a Python model. Give the packet alone to a fresh reviewer.

```sh
python3 review.py packet lost_handoff review.zip
python3 review.py score lost_handoff candidate.py --jar tla2tools.jar
```

Review candidate code before executing it. The scorer compares the candidate with the implementation in Python and optionally with the TLA+ reference in TLC. Exit status 1 indicates a disagreement with the implementation. TLC verdicts appear in the console and candidate-results/. Candidate exploration stops at 50,000 states. We tested the scorer with spec.py.
