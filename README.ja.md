# Retraction Testing

AI が形式仕様から生成した実装を、別の AI が静的に読んで形式仕様に戻します。元仕様と復元仕様に同じ操作列を与え、観測できる応答が一致するかを TLA+ のモデル検査器 TLC で調べる実験です。

## 実験を読む

1. [仕様の往復](blind/README.ja.md) では、[元仕様](blind/MPSC.tla) から [Python 実装](blind/trial1/channel.py) を生成し、元仕様を渡さずに [TLA+ 仕様](blind/trial2/Recovered.tla) を復元しました。[比較モデル](blind/Compare.tla) で容量、送信者数、再開方式を変えた8条件を検査し、すべてで応答が一致しました。[指示文](blind/prompts.md)も収録しています。
2. [欠陥を含む実装の仕様復元](six/README.ja.md) では、通知フラグとリングバッファを持つ別の実装に6種類の変異を個別に入れました。それぞれ別のエージェントにコードだけを渡し、欠陥の存在を伝えずに仕様を復元しました。送信者2人では全6種、1人では3種の変異を検出しました。[TLC の最短反例](six/traces.md)を実装でも再現しました。
3. [全状態探索による対照実験](mpsc-lab/README.ja.md) では、実装から機械的に抽出した遷移系を調べます。送信待ちを再開するタイミングを選べるかどうかで、検出できる変異が変わります。

### 例：キャンセル後に送信者が取り残される

容量1のチャネルに A が送信し、続いて A と B がこの順に送信を待ちます。受信者が1件取り出した直後、A が再開する前にキャンセルされると、B に空きが通知されるはずです。[変異実装](six/kq/channel.py)ではその通知が抜けており、[復元仕様](six/kq/Recovered.tla)もこの挙動を保持しました。[TLC のログ](six/results/kq-specs-c1-n2-manual/tlc.log)で6操作目の応答が送信成功から待機中に変わる様子を確認できます。

## 再現手順

Python 3.12、OpenJDK 21、TLC 2.19 で実行しました。Python は標準ライブラリのみです。まず保存済みの検査結果と反例を確認できます。

```sh
(cd blind && sha256sum -c SHA256SUMS)
(cd six && sha256sum -c SHA256SUMS && python3 verify.py)
(cd mpsc-lab && python3 verify.py && python3 -m unittest)
```

TLC を再実行する場合は次のコマンドを使います。各ディレクトリのログと結果ファイルを更新します。変異を検出した場合の MISMATCH は期待した結果です。

```sh
curl -fL https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar -o tla2tools.jar
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  tla2tools.jar" | sha256sum -c -
(cd blind && python3 run.py ../tla2tools.jar)
(cd six && python3 run.py ../tla2tools.jar && python3 verify.py)
(cd mpsc-lab && python3 check_tlc.py ../tla2tools.jar && python3 run.py && python3 verify.py)
```

## 結果の範囲

保存した AI の出力に対して検査を再実行できます。各コードの復元は1回です。実装と復元仕様の忠実性を別途確認するため、変異6種 × 容量2通り × 送信者数2通りの全24条件で実装の到達状態を列挙し、復元仕様と応答が一致することを確認しました。

対象はメッセージ値を 0、1 に限定し、各操作を原子的に扱う有限モデルです。実際のランタイムのスレッド競合、活性、一般的な欠陥検出率は評価していません。元仕様と復元仕様の一致から実装の正しさを結論するには、仕様抽出の忠実性が別途必要です。
