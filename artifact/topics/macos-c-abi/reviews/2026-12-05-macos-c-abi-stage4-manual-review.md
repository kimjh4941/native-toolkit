# 段階 4 のマニュアル（英語）のレビューの結果

- 日付: 2026-12-05
- 対象: `manual/1.15.0/{index,dialog,notification,share,clipboard}.md` の macOS の部分（Swift の API、C ABI、組み込み、署名と Library Validation、通知の delegate、確かめた範囲、1.x からの移行）。日本語と韓国語は、このレビューの直しの後に訳した
- レビューした者（どれも読むだけ）: 観点で 2 つに分けた。事実の誤りと、読み手が組み込めるか・移行の表の抜けは、出どころが違うため
  - Codex（事実。ソース・見出し・サンプル・設計に照らす）: v1 と、直した所だけを見る v2
  - Claude のサブエージェント（読み手。iOS の 1.14.0 の章との揃い、組み込みの手順、移行の表の抜け、書き方の決まり、`verify_manual.sh`）
- 判定: v1 は Codex A 4・B 7・C 1、Claude A 0・B 10・C 17。v2 は Codex A 5・B 1（どれも 1 文の直し）。すべて直して閉じた（v2 の A は直した文の誤りで、直した後に致命的なものが残らないため、v3 は行わない）

## 主な指摘と対応

| ID | 重さ | 問題 | 対応 |
|---|---|---|---|
| Codex v1 A1 | A | nil の completion で操作すると書いた | ライブラリの不具合として直した（`71b844c5`）。文はそのまま |
| Codex v1 A2〜A4 | A | listener も完了と同じく 1 回と書いた / C の update が builder の ID を見ると書いた / deprecated の名前付きサービスは断られないと書いた | 直した |
| Codex v1 B5〜B11・C12 | B・C | 1.x の権限の 1003 と 1002、install のスレッドの検査が先、0 埋めのパネルの要求、`shared` と取り消しの例、snapshot は型だけを読む、unique の貼り付け板、ホストのアラートの例、`Log` | 直した |
| Claude B-1〜B-10 | B | 4 つ目のボタン、完了つきの取り除き、1 秒未満の間隔、Share の 1.x の形のエラー、移行の表の抜け（`@Sendable` の完了、`setCategories` からの呼び出し、deprecated の受け手）、symlink を保つ写し方、sandbox の範囲、Unity の案内、新しい Share の形、パネルの C と Swift の違い | 直した |
| Claude C-1〜C-17 | C | 移行の表の小さな抜け、症状の書き足し、確かめた範囲の書き方、言葉の揃え、空行、`verify-manual` の手順 | 15 件を直した。C-4（ログの category は今は型ごと）は事実に合わせて書き直し、C-15（通知の概観の画像）は画面が古いので撮り直しに回した |
| Codex v2 A | A | update は 1 秒未満を断らない / 貼り付けのボタンの重なった押下 / 変更の listener の寿命 / 型で絞らないときの数 / ad-hoc と Hardened Runtime は Library Validation が有効なときだけ読めない | 直した |
| Codex v2 B | B | 「各イベントが 2 度」 | 「各通知の応答が 2 度」に直した |

- 親が、例のログの subsystem の文字列（サンプルの bundle id）を `Bundle.main.bundleIdentifier` に替えた（個人の名前を含むため）
- 確かめ: `check_manual_c_examples_mac.py 1.15.0 --require-examples --require-compile` は headers・coverage（104）・symbols・compile（17 例）が OK（parity は訳の後）。`verify_manual.sh 1.15.0` で英語のページに残るのは、1.14.0 からある Android の画像の 1 件だけ
