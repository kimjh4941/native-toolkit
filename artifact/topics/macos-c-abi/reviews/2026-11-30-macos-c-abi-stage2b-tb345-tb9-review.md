# レビュー結果

- 日付: 2026-11-30
- 対象:
  - TB-3〜TB-5（`mac/MacLibraryCApi` の Clipboard・Dialog・通知の入力。それまで別のモデルのレビューを受けていなかった部分）
  - TB-9（ビルドのスクリプト、`check_mac_dist.py`・共通の `builder_paths_in`・`check_ios_dist.py` の paths、smoke とその runner）
- トピック名: macos-c-abi（段階 2b）
- 別モデルによる独立レビュー: Codex（読むだけ。読むだけの git・`shasum`・`python3 -I` の短い式と、Python の自己テスト・dist の照合だけを許した）
- 全文: scratchpad の `review/tb345-codex-v1.md`・`v2.md`、`review/tb9-codex-v1.md`・`v2.md`
- 致命的の定義: この Mac の私物を壊す・消す・漏らす・誤操作する現実的な道、秘密が漏れる、基準を誤らせる、の 3 つ。C ABI の契約（第 1 部 5.7）を破る利用者のアプリの落ちは、定義の外でも必ず直す

## 件数と判定

| 回 | 対象 | A | うち致命的（Codex） | B | C | 親の判定 |
|---|---|---|---|---|---|---|
| v1 | TB-3〜TB-5 | 1 | 1 | 2 | 1 | 直す |
| v2 | TB-3〜TB-5 | 0 | 0 | 0 | 0 | 閉じる |
| v1 | TB-9 | 3 | 3 | 5 | 1 | 親も 3 件を致命的と判定。直す |
| v2 | TB-9 | 1 | 1 | 2 | 0 | 残った A-3 は致命的でないと判定。直して v3 は回さずに閉じる |

## 指摘と直したこと

| # | 指摘 | 直したこと |
|---|---|---|
| TB-3〜5 A-1 | Clipboard の受け手が、コールバックの深さを管理せず、コールバックの中の解除と run loop の再入で、最外のコールバックが戻る前に user_data を release しうる（第 1 部 5.7 の違反） | `b0a5ad76`: Registry と同じ深さの管理と release の遅らせ方を入れ、成功の done の中の解除の穴（`.starting`）も塞いだ。検出器がコールバックの間の release を失敗にする |
| TB-3〜5 B-1 | C の受け口のログが、自動の監査に入っていない | `a4564cf3`: `check_c_abi_contract_mac.py` に `logs` と `objc`（D-11）を足した |
| TB-3〜5 B-2 | `detect_values` の旧ブリッジとの比べと全欄の golden が無い | `b0a5ad76`: 1.14.0 のブリッジの encoder の写しと byte で比べる |
| TB-3〜5 C-1 | Dialog の取り消しの後の遅い結果が、受け口に届いていない | `b0a5ad76`: 届く形にした |
| TB-9 A-1 | `--build-dir` にソースの親を渡すと、ビルドの前にソースを消せる（この Mac の作業を壊す） | `8d16a089`・`30a6a18c`: macOS と iOS のビルドのスクリプトが、消す・書く先を物理パスで照らし、印のある領域だけを消す |
| TB-9 A-2 | ばらのヘッダーを個人の場所への symlink にしても dist が通る | `8d16a089`: dist を lstat で列挙し、絶対・外向き・壊れたリンクを断る |
| TB-9 A-3 | パスの表し方（エスケープ・UTF-16・plist）を変えると照らしを抜ける | `8d16a089`・`6df46382`: エスケープ・UTF-16・JSON・plist（XML と binary、UTF-16 の XML、文字参照）・zip の中も照らす。v2 の残り（UTF-16 の XML plist の `&#47;`）は、組み立ての道具が普通に作らない形なので致命的でないと判定し、直して閉じた |
| TB-9 B-1 | smoke の runner の VM の確かめが、VM の資格の確かめとつながっていない | `8d16a089`・`30a6a18c`: runner と app に `VMGate` と同じ関門を入れた。資格とのつながりは運用で閉じた（smoke の run は `test_mac.sh` の資格を通った VM でだけ流す。`6df46382`） |
| TB-9 B-2・B-3・B-5・C-1 | zip の深さ、entitlements の false、失敗の出力のパス、コメント | `8d16a089`・`6df46382` |
| TB-9 B-4 | 同じ Team の Library Validation の正の例を確かめられない | 証明書を使うので、利用者に尋ねる事項に残した |

## 残る限界

- 静的なレビューで、試験の合格は 2b の最後の両 VM の回で確かめる
- `dist/1.15.0` の Android・Windows の写しに残る組んだ人のパス（作業の記録 13.9）と、1.14.0 以前の dist の扱いは、利用者に尋ねる
