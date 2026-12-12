# Retraction Testing

[日本語](README.ja.md)

Can an AI agent recover a program's specification **including its bugs**? We gave one agent a TLA+ specification for a bounded multi-producer, single-consumer (MPSC) channel and asked it to write Python. A second agent read the code without seeing the specification. We used TLC to check whether the recovered TLA+ model agreed with the original on every finite sequence of operations in the model.

## A six-step counterexample

Suppose a channel holds one message. A and B are waiting to send, in that order. The receiver frees a slot and wakes A. If A cancels before it runs, who wakes B?

| Operation | Original specification | Recovered specification |
|---|---|---|
| Send A's first message | sent | sent |
| Send A's second message | pending | pending |
| Send B's message | pending | pending |
| Receive one message | item0 | item0 |
| Cancel A's pending send | cancelled | cancelled |
| Resume B | **sent** | **pending** |

We deliberately removed a notification from the [implementation](six/kq/channel.py). The [recovered specification](six/kq/Recovered.tla) preserved the omission. [TLC found the sequence above](six/results/kq-specs-c1-n2-manual/tlc.log).

## Experiments

- [Round trip](blind/README.md). Compare the [original specification](blind/MPSC.tla) with the [model recovered](blind/trial2/Recovered.tla) from the [generated implementation](blind/trial1/channel.py). The two agreed in all eight configurations. See the [agent prompts](blind/prompts.md) and [comparison model](blind/Compare.tla).
- [Six mutations](six/README.md). We used a separate ring-buffer implementation with explicit wake flags. Six agents independently read one variant each, without being told about the mutations. TLC detected all six with two senders and three with one sender. We replayed the [shortest counterexamples](six/traces.md) in Python.
- [Direct exploration](mpsc-lab/README.md). Enumerating reachable implementation states provides a second way to check the results. It also shows which failures disappear when the scheduler immediately runs every task it wakes.

## Reproduce the checks

From the repository root, verify the recorded results with Python 3.12 and the standard library. Keep assertions enabled.

```sh
(cd blind && sha256sum -c SHA256SUMS)
(cd six && sha256sum -c SHA256SUMS && python3 verify.py)
(cd mpsc-lab && python3 verify.py && python3 -m unittest)
```

To rerun TLC, we used OpenJDK 21 and TLC 2.19. These commands overwrite the recorded logs. A `MISMATCH` is expected for an observable mutation.

```sh
curl -fL https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar -o tla2tools.jar
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  tla2tools.jar" | sha256sum -c -
(cd blind && python3 run.py ../tla2tools.jar)
(cd six && python3 run.py ../tla2tools.jar && python3 verify.py)
(cd mpsc-lab && python3 check_tlc.py ../tla2tools.jar && python3 run.py && python3 verify.py)
```

## Scope

We ran recovery once per implementation. The commands replay checks on the saved outputs. Across the 24 mutation configurations (six variants, two capacities, two sender counts), each recovered specification matched its implementation's observable responses under exhaustive exploration.

The model uses two message values, 0 and 1, and atomic operations. It does not cover thread races inside operations, scheduler fairness, or liveness. Agreement between the two specifications alone cannot establish that the recovered model faithfully represents the implementation.
