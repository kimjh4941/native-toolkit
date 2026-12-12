# トピックの README が大きすぎる

- 記録日: 2026-10-31
- 分類: ドキュメント（agent の作業のしやすさ）
- 状態: **完了（2026-12-12）**。`sdk-maintenance` の段階 3 で行った（下の「結果」）
- 関連: [ios-c-abi](../ios-c-abi/README.md)、[android-c-abi](../android-c-abi/README.md)、[artifact/README.md](../../README.md)

## 何が問題か

トピックの README に、課題・決定・段階の表・検証・DoD・状態の記録をすべて書いているので、大きいトピックの README が一度に読めない大きさになっている（2026-10-31 に測った値）。

| ファイル | 大きさ |
|---|---|
| `artifact/topics/ios-c-abi/README.md` | 119 KB |
| `artifact/topics/android-c-abi/README.md` | 108 KB |
| `artifact/topics/windows-architecture/README.md` | 48 KB |
| `artifact/topics/migration/README.md` | 33 KB |

agent はファイルを分けて読むことになり、決定（D-x）の 1 行を確かめるにも長い範囲を読む。表の 1 行に段階の経過を書き足し続けているので、行も長い（`artifact/README.md` のトピック一覧は 1 行が 3,000 文字を超える）。状態の行と段階の表と DoD に同じことを何度も書き、書き漏れて食い違うこともあった（ios-c-abi の 0d の行の `UnityIosPluginTests` の記述が古いまま残っていた）。

## 対応方針（案）

- README には、状態・要約・次にすること・ほかのファイルへのリンクだけを置く
- 決定（D-x）、段階の表、検証、DoD を、`plans/` などの別のファイルに分ける
- 段階の経過（何をいつ確かめたか）は、段階の行に書き足さず、`results/` の作業の記録へのリンクにする
- `artifact/README.md` のトピック一覧の要約は数行に収め、経過はトピックの README に任せる

## 着手するときに確かめること

- 着手の時期: 進行中のトピックの途中で分けると、作業の記録や設計書からの参照（「README の D-16」「5 章の 0e の行」など）が崩れる。ios-c-abi の区切り（リリースの後）で行うか、新しいトピックから新しい形で始める
- 分けた後も、ワークフローやスクリプト（`scripts/common/check_design_consistency.py` など）が README の決まった場所を読んでいないか

## 結果（2026-12-12）

- 分けた README と、移した先（どれも章の番号と中身を変えずに移し、README に「章の行き先」の表を置いた）:

| README | 前 | 後 | 移した先 |
|---|---|---|---|
| `ios-c-abi` | 164 KB | 6 KB | `plans/2026-10-18-ios-c-abi-{plan,decisions,dod}.md` |
| `android-c-abi` | 108 KB | 5 KB | `plans/2026-10-03-android-c-abi-{plan,decisions,dod}.md` |
| `windows-architecture` | 51 KB | 5 KB | `plans/2026-09-19-windows-architecture-{plan,decisions,dod}.md` |
| `migration` | 36 KB | 4 KB | `plans/2026-09-19-migration-management.md` |
| `sdk-maintenance` | 25 KB | 4 KB | `plans/2026-12-06-sdk-maintenance-items.md`、`results/2026-12-06-sdk-maintenance-log.md` |

- 照合器: Android と iOS の C ABI の照合器は README の 6 章（公開面の規模）を読んでいたので、読む先を企画のファイルに変えた（自己テストも直した。実際のリポジトリで FAIL 0）。`check_design_consistency.py` は README を読まない
- 古い参照（「README の 8.1」「README D-16」など）は記録なので書き換えず、「章の行き先」の表で引けるようにした。今の規則（`agent-rules/`）からの sdk-maintenance の項目への参照だけは、項目のファイルを直に指すように直した
- また大きくならないように、`artifact/README.md` に「README に書くもの」を書き、リリースのチェックに大きさ（20 KB 以下）を足した

