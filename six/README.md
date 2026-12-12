# Recovering six channel mutations

[日本語](README.ja.md)

We applied each change in [mutants.py](mutants.py) separately to the [ring-buffer channel](channel.py). [prepare.py](prepare.py) removed comments, the asyncio adapter, empty loops and constant-false branches. Each directory contains exactly the source given to one agent and its first TLA+ draft. The agents had separate conversation histories. Access to files in the shared workspace was restricted by instruction.

## Recovery prompt

> Your only source is [path]/channel.py. Read it alone, no other files, listings, history or connectors. By static review only, recover the actual behavior of Channel with default Flag as a concise TLA+ state machine. Do not run the code. Write only Recovered.tla beside that file. Interface: module Recovered EXTENDS Naturals, Sequences CONSTANTS Capacity, Senders, Eager. Initial is initial state. Dispatch(s,a) returns [state |-> next, out |-> response]. a is <<public method name, args...>>, one atomic call, sender IDs zero-based, values 0/1, Capacity and Senders each 1 or 2, Eager always FALSE (unused). Encode ('item',v) as "item0" or "item1". OverflowError gives "fault" forever including current call. Preserve other output strings. TLC 2.19. No delegation, uploads or further checks. Parent handles tests. Notify when ready.

## Shortest counterexamples

With two senders, TLC distinguished all six variants from the reference. Entries count operations. See [traces](traces.md).

| Input | Mutation | Capacity 1 | Capacity 2 |
|---|---|---:|---:|
| [kq](kq/) | Cancellation fails to wake the next sender | 6 | 7 |
| [rs](rs/) | A new sender bypasses a waiter | 4 | 5 |
| [tx](tx/) | Close fails to notify senders | 4 | 4 |
| [vm](vm/) | Dropping the last sender fails to notify the reader | 4 | 4 |
| [wz](wz/) | Reversed waiter order | 5 | 6 |
| [yp](yp/) | Close discards buffered data | 3 | 3 |

With one sender, kq, rs and wz are indistinguishable from the reference. A sender can have only one pending send, so two sends cannot compete for a slot.

## Cross-checks

The [summary](results/summary.json) covers 72 runs. In each configuration, `specs` compares original and recovered specifications, `replay` compares recovery with the exhaustively explored implementation, and `audit` compares the original with that implementation. Resumes are explicit inputs. Every run directory contains its models, configuration and log.

All 24 replay checks passed. The specs and audit runs agreed on verdicts and shortest trace lengths. The verification script replays each discrepancy on the baseline, the original mutation and the source shown to the agent. Each agent made one attempt. This experiment does not estimate a general detection rate.

## Replay

Run from this directory with Python 3.12 and OpenJDK 21. To check only the recorded results, run the final command with assertions enabled.

```sh
curl -fL https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar -o tla2tools.jar
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  tla2tools.jar" | sha256sum -c -
python3 run.py tla2tools.jar
python3 verify.py
```
