# 段階 6 の F — Windows の API リファレンスを分けた

- 日付: 2026-12-13
- 出所: [windows-architecture の企画](../../windows-architecture/plans/2026-09-19-windows-architecture-plan.md) 5.3 の 4
- 配布物と公開ヘッダーは変えていない（足した Doxyfile は、配布物の `SOURCE-HASH.txt` の元に入らない）

## 変えたこと

| もの | 中身 |
|---|---|
| `windows/WindowsLibraryCApi/Doxyfile` | 新しい。ほかの OS の C ABI と同じ設定（C 向けの見せ方、呼び出しの図なし） |
| `windows/WindowsLibrary/Doxyfile` | C++ のヘッダーだけを読む。LaTeX を出さない。ヘッダーの名を `NativeToolkit/Clipboard.h` の形で出す |
| `website/api-roots.json` | `windows/cpp` と `windows/c` の 2 行。サイドバーには「Windows (C++)」「Windows (C)」と並ぶ |
| `website/api-known-gaps-windows-{cpp,c}.txt` | 説明の抜けの一覧を 2 つに分けた（60 と 36。増減なし） |
| `website/scripts/api_checks.py` | 自分の元ではないヘッダーのページがある木を止める |
| 文書 | README（3 言語）、サイトの入口（3 言語）、手順と `scripts/README.md`。「7 つ」の数は書かない形にした |

## 確かめ

| 確かめ | 結果 |
|---|---|
| 公開の名 | 分ける前は 280、後は C++ 44 と C 236。抜けも重なりも無い |
| 写しの木にコミットして、8 つ全部を作る | 62 秒。抜けなし、`trial` は空。1 版にまとめる検査も通る |
| C の木に C++ のヘッダーを混ぜる | 止まる |
| 見た目 | 2 つの木のページを画面で見た |
| サイトの検査と自己テスト | すべて合格 |

本物の GitHub Actions では、1.16.0 のリリースの PR で初めて流れる。

## レビュー

Codex 1 本（`gpt-6.1-sol`、読むだけ）。変えたものが小さく、主に「古い形が残っていないか」を見ればよいため。

| 重さ | 指摘 | 対応 |
|---|---|---|
| A | 両方の木に同じ名のヘッダー（`Clipboard.h`）があり、ページがフォルダーを言わなければ、混ざっても通る | 直した。元のヘッダー 1 つにページ 1 つだけを認める |
| B | `.hpp` のヘッダーを足すと、正しいのに止まる | 直した |
| C | サイトの入口の文が「まとめて」のまま | 直した（3 言語） |

分けたことで、2 つの API を 1 回で検索することはできなくなった。行き来はサイトのサイドバーからする。リファレンスの中からのリンクは N36 で足す。

## 見つけたこと

Doxygen の 5 つの木は、入口のページが白紙（分ける前から）。項目 N36 に足した。公開した後は作り直せないので、1.16.0 の前に直す。
