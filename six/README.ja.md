# 非同期MPSCの変異6件を対象とした仕様復元

送信者2人では容量1・2とも6件全件を検出しました。送信者1人では3件ずつです。TLCで復元仕様と実行結果を比較すると24条件すべてで同値でした。最短反例は traces.md にまとめました。

## 方法

前回の6件を保持するため、最初の実験に用いた通知フラグとリングバッファを持つ Channel を使いました。後から作った簡略版には通知フラグがありません。mutants.py で個別に変異を入れ、prepare.py でコメント、未使用の asyncio アダプタ、空ループ、常に偽の分岐を除去しました。各ディレクトリの channel.py が担当に渡した実物です。

各担当は会話履歴なしで起動し、指定した1ファイルだけを静的に読むよう指示しました。作業ディレクトリは共有です。元仕様、バグの有無、別の実装、期待値は示していません。以下がパス以外を共通にした指示です。

> Your only source is [path]/channel.py. Read it alone, no other files, listings, history or connectors. By static review only, recover the actual behavior of Channel with default Flag as a concise TLA+ state machine. Do not run the code. Write only Recovered.tla beside that file. Interface: module Recovered EXTENDS Naturals, Sequences CONSTANTS Capacity, Senders, Eager. Initial is initial state. Dispatch(s,a) returns [state |-> next, out |-> response]. a is <<public method name, args...>>, one atomic call, sender IDs zero-based, values 0/1, Capacity and Senders each 1 or 2, Eager always FALSE (unused). Encode ('item',v) as "item0" or "item1". OverflowError gives "fault" forever including current call. Preserve other output strings. TLC 2.19. No delegation, uploads or further checks. Parent handles tests. Notify when ready.

## TLCの結果

数字は送信者2人での最短反例の操作数です。全6本の Recovered.tla は初稿をそのまま使いました。

|入力|変異|容量1|容量2|
|---|---|---:|---:|
|kq|キャンセル時の通知引き継ぎ漏れ|6|7|
|rs|後続送信者の割り込み|4|5|
|tx|close 時の送信者通知漏れ|4|4|
|vm|最終 drop 時の受信者通知漏れ|4|4|
|wz|送信待ち順序の逆転|5|6|
|yp|close 時に未受信データを破棄|3|3|

送信者1人では kq、rs、wz は元仕様と区別できません。送信者ごとの保留は最大1件なので、次の送信者が関与する操作列が成立しません。

results/summary.json に3種類の検査を記録しています。specs は元仕様と復元仕様を直接比較します。replay は復元仕様と実装の全到達状態を列挙した遷移表を比較し、audit は元仕様と同じ実行表を比較します。各条件のディレクトリに設定、モジュール、TLCログがあります。再開も入力にした決定的な遷移系で、同じ入力に対する応答一致を不変条件として検査します。実イベントループの公平性や内部の並列動作は扱いません。

specs と audit の判定と最短反例長は全条件で一致しました。verify.py は specs の全反例を元の基準実装、変異、各担当に提示したソースでも再生し、最初に応答が異なる位置とその値を照合します。各変異についてAIの復元試行は1回です。一般の検出率や通常のレビューとの差は分かりません。

## 再現

このディレクトリで Python 3.12、Java 21、TLC 2.19 を使用しました。jar は同梱していません。

```sh
curl -fL https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar -o tla2tools.jar
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  tla2tools.jar" | sha256sum -c -
python3 run.py tla2tools.jar
python3 verify.py
```

結果だけを確認するには最後のコマンドのみ実行できます。検証には assert を使うため最適化は無効にします。
