# TLCの最短反例とPythonでの再現結果

## 容量1、送信者2人

- kq lost_handoff（6操作） `send(0, 0) → send(0, 0) → send(1, 0) → recv() → cancel_send(0) → resume_send(1)` で元仕様は `sent`、復元仕様と変異実装は `pending` を返しました。
- rs barging（4操作） `send(0, 0) → send(0, 0) → recv() → send(1, 0)` で元仕様は `pending`、復元仕様と変異実装は `sent` を返しました。
- tx close_sleep（4操作） `send(0, 0) → send(0, 0) → close() → resume_send(0)` で元仕様は `closed`、復元仕様と変異実装は `pending` を返しました。
- vm drop_sleep（4操作） `recv() → drop(0) → drop(1) → resume_recv()` で元仕様は `eof`、復元仕様と変異実装は `pending` を返しました。
- wz lifo（5操作） `send(0, 0) → send(0, 0) → send(1, 0) → recv() → resume_send(0)` で元仕様は `sent`、復元仕様と変異実装は `pending` を返しました。
- yp discard（3操作） `send(0, 0) → close() → recv()` で元仕様は `item0`、復元仕様と変異実装は `eof` を返しました。

## 容量2、送信者2人

- kq lost_handoff（7操作） `send(0, 0) → send(0, 0) → send(0, 0) → send(1, 0) → recv() → cancel_send(0) → resume_send(1)` で元仕様は `sent`、復元仕様と変異実装は `pending` を返しました。
- rs barging（5操作） `send(0, 0) → send(0, 0) → send(0, 0) → recv() → send(1, 0)` で元仕様は `pending`、復元仕様と変異実装は `sent` を返しました。
- tx close_sleep（5操作） `send(0, 0) → send(0, 0) → send(0, 0) → close() → resume_send(0)` で元仕様は `closed`、復元仕様と変異実装は `pending` を返しました。
- vm drop_sleep（4操作） `recv() → drop(0) → drop(1) → resume_recv()` で元仕様は `eof`、復元仕様と変異実装は `pending` を返しました。
- wz lifo（6操作） `send(0, 0) → send(0, 0) → send(0, 0) → send(1, 0) → recv() → resume_send(0)` で元仕様は `sent`、復元仕様と変異実装は `pending` を返しました。
- yp discard（3操作） `send(0, 0) → close() → recv()` で元仕様は `item0`、復元仕様と変異実装は `eof` を返しました。

## 容量1、送信者1人

- kq lost_handoff は同値です。
- rs barging は同値です。
- tx close_sleep（4操作） `send(0, 0) → send(0, 0) → close() → resume_send(0)` で元仕様は `closed`、復元仕様と変異実装は `pending` を返しました。
- vm drop_sleep（3操作） `recv() → drop(0) → resume_recv()` で元仕様は `eof`、復元仕様と変異実装は `pending` を返しました。
- wz lifo は同値です。
- yp discard（3操作） `send(0, 0) → close() → recv()` で元仕様は `item0`、復元仕様と変異実装は `eof` を返しました。

## 容量2、送信者1人

- kq lost_handoff は同値です。
- rs barging は同値です。
- tx close_sleep（5操作） `send(0, 0) → send(0, 0) → send(0, 0) → close() → resume_send(0)` で元仕様は `closed`、復元仕様と変異実装は `pending` を返しました。
- vm drop_sleep（3操作） `recv() → drop(0) → resume_recv()` で元仕様は `eof`、復元仕様と変異実装は `pending` を返しました。
- wz lifo は同値です。
- yp discard（3操作） `send(0, 0) → close() → recv()` で元仕様は `item0`、復元仕様と変異実装は `eof` を返しました。

