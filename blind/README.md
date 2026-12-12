# Recovering an MPSC specification from code

[日本語](README.ja.md)

One agent read [MPSC.tla](MPSC.tla) and wrote [channel.py](trial1/channel.py). A second agent received only the implementation and interface conventions. It produced [Recovered.tla](trial2/Recovered.tla) by static inspection. The agents had separate conversation histories and shared a filesystem. We restricted access by instruction. Both first drafts went straight into the checks. See [prompts](prompts.md).

## How the checks work

[Compare.tla](Compare.tla) runs both specifications on the same operations. Each state and input determines one response and successor. Checking `SameOutput` at every reachable pair therefore checks response equality for every finite input sequence.

For an independent audit, we clone each Python state with pickle and run every operation. [Audit.tla](Audit.tla) compares the resulting table with each specification separately. The recovery agent never saw the table.

## Results

All three comparisons passed in every configuration. TLC states include the last action and outputs. The reference scans for completions three times. The recovered model recurses until a scan yields no new completions.

| Capacity | Senders | Scheduling | Python states | TLC states comparing specifications |
|---|---|---|---:|---:|
|1|2|Manual|240|2953|
|1|1|Manual|48|391|
|1|2|Eager|59|761|
|1|1|Eager|17|144|
|2|2|Manual|560|6889|
|2|1|Manual|104|849|
|2|2|Eager|123|1587|
|2|1|Eager|37|312|

The input alphabet includes repeated calls while busy, calls after drop, and explicit resumes in both modes. There are nine operations with one sender and fourteen with two. In eager mode the fixed scan also checks sender B when only A exists. That check returns idle.

## Replay

Run from this directory with Python 3.12 and OpenJDK 21.

```sh
curl -fL https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar -o tla2tools.jar
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  tla2tools.jar" | sha256sum -c -
python3 run.py tla2tools.jar specs
python3 run.py tla2tools.jar audit replay
```

See [specification comparison](results/specs.json), [original vs. execution](results/audit.json), and [recovery vs. execution](results/replay.json). Each run directory contains the TLA+ modules, configuration and TLC log. The model treats operations as atomic. It does not address fairness, liveness or races inside the runtime.
