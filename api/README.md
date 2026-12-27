# api/ — リリースごとの公開の API

各リリースの公開の API を、テキストだけで置く。次のリリースの前に `scripts/common/check_api.py` が今の API と比べ、ライブラリの版の上げ方が足りるかを確かめる。版の決まりは [coding-rules/common.md](../agent-rules/coding-rules/common.md) の「版と非推奨」。

| ファイル | 中身 |
|---|---|
| `versions.json` | OS ごとのライブラリの版と、読めた宣言の数 |
| `deprecated.json` | 非推奨の印が付いた API と、印を付けて出した製品の版 |
| `removals.json` | 印を付けずに消した API と、その理由。人が書く。要るときだけ置く（`{"ios": {"名前": "理由"}}`） |
| `<os>/` | C と C++ のヘッダー、Swift の `swiftinterface`、Kotlin の書き出し、Android のリソースとマニフェスト |

- 手で書くのは `removals.json` だけ。ほかは `python3 scripts/common/check_api.py --write <製品の版>` が `dist/<製品の版>/` から書く
- 足すのは、リリースの準備のコミット（製品のタグより前）。タグの後は変えない。検査が、タグの中身と同じことを確かめる
- 残すのは、リリースした版の新しい 2 つ。それより古いものは消してよい（git の履歴に残る）
- `1.15.0/` は、この仕組みより前のリリースなので、後から配布物を元に作った。`deprecated.json` の iOS の版（1.14.0）は、1.13.0 と 1.14.0 の配布物を比べて書いた
