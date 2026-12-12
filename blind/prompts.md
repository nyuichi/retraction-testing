# 仕様の往復で使った指示

パスはリポジトリ内の相対パスに置き換えました。実験の入出力に関係しない作業時間やファイル受け渡しの指示を省略しています。

## 実装担当

> Controlled blind experiment. Read ONLY MPSC.tla as source, no other files, listings, history or connectors. Independently implement the channel defined there in idiomatic standard-library Python, with a concrete efficient representation, and write ONLY trial1/channel.py. Provide class Channel(capacity, senders, eager), public method dispatch(self, action) taking Python tuples, returning strings or nested tuples exactly per Dispatch; values 0/1. Use finite, picklable object state, no history. No reference text, TLA+ or hints about original specification in the implementation. Quick local sanity tests allowed.

## 復元担当

> Blind code review experiment. Your ONLY input is trial1/channel.py. Read that file only, never list directories or read any other files, context, results or connectors. From its source by code review alone, reconstruct its actual behavior including any imperfections as a concise abstract TLA+ functional state machine. Do not run it. Write only trial2/Recovered.tla using shell heredoc, notify when ready. Interface required for comparison: module Recovered, EXTENDS Naturals, Sequences, CONSTANTS Capacity, Senders, Eager (constructor args), operator Initial for the initial abstract state, Dispatch(s,a) returning [state |-> nextState, out |-> output], translate Python tuples to TLA+ sequences; use exactly implementation input tokens, output strings, labels and nesting. Values 0 and 1. TLC 2.19 compatible.
