# リポジトリの大きさ（配布物とドキュメントの版ごとのコミット）

- 記録日: 2026-10-25
- 分類: リポジトリ運用（横断課題）
- 状態: 一部対応（2026-12-29 に決めた。古い版を作業ツリーから消すのは、1.16.0 のサイトを公開した後。下の「決定」）
- 関連: `agent-rules/workflows/release/workflow.md`（dist の確認と `gh release create`）、`scripts/common/publish_docs.sh`（`docs/<版>` と `docs/latest`）、`scripts/android/check_android_dist.py`・`scripts/windows/check_windows_dist.py`（dist の照合）

## 決定（2026-12-29）

測り方と数のもとは[設計](../sdk-maintenance/designs/2026-12-29-stage5-distribution-design-v2.md)の 2.2。

| 対象 | 決めたこと | 理由 |
|---|---|---|
| `dist/` の新しい版 | コミットし続ける。加えて、GitHub の Release に OS ごとの zip と `SHA256SUMS` を添付する（1.16.0 から） | 履歴の増え方は 1 リリースで 3 MB ほど（1.13.0〜1.15.0）。照合・CI・更新のテストがコミットした `dist/` を読む |
| `docs/`・`manual/` の新しい版 | コミットしない（[manual-website](../manual-website/README.md) で済み） | サイトが版ごとに組む |
| デバッグシンボル | コミットせず、Release に添付する | コミットすると、1 リリースの増え方が数倍になる |
| 作業ツリーの古い版（`docs/` 1.0 GB、`dist/` 481 MB、`manual/` 481 MB） | 1.16.0 のサイトを公開した後に、利用者の許可を得て消す。`dist/` は、最新の 2 つと、OS ごとに今より古いライブラリの版を持つ最も新しいものを残す | タグからいつでも読める。Android の更新のテスト（IT-27）は、今より古い版の AAR を使う |
| 履歴の書き換え | しない（2026-12-12 に決めたとおり） | GitHub の数字は約 166 MB で、上限の 10 GB まで遠い |

残り: 上の「作業ツリーの古い版」。消すときは `docs/README.md` と `scripts/common/test_features.json` の `manual/**` の行も直す。

下は 2026-10-25 の検討の記録である。

## 何が問題か

リリースのたびに、配布物（`dist/<版>/`）、API リファレンス（`docs/<版>/` と `docs/latest/`）、マニュアル（`manual/<版>/`）を版ごとに丸ごとコミットしている。版ごとのフォルダーは前の版を写して作るので、中身がほとんど同じでも作業ツリーは版の数だけ増える。git は一度コミットしたものを履歴から簡単には消せない。

今すぐ困ることは無い（GitHub のリポジトリの上限は 10 GB）。長く運用すると、上限より先に clone の時間と作業ツリーの大きさが効いてくる。

## 今の大きさ（2026-10-25、ブランチ `feature/NTKIT-18`）

| 測ったもの | 値 | 測り方 |
|---|---|---|
| GitHub の数字 | 約 126 MB（129,118 KB） | `gh api repos/kimjh4941/native-toolkit --jq .size` |
| 手元の履歴（圧縮後） | 127 MB（pack）、全オブジェクト 134 MiB | `git count-objects -vH`、`git rev-list --objects --all --disk-usage` |
| 作業ツリー | `docs/` 876 MB、`manual/` 393 MB、`dist/` 380 MB | `du -sh` |

圧縮後の履歴が作業ツリーよりずっと小さいのは、版ごとのフォルダーの多くが前の版と同じ中身で、git が同じ blob を 1 つにまとめているため。

圧縮後の履歴で大きいフォルダー: `dist/1.12.0` 46 MB、`docs/1.10.0` 29 MB、`docs/1.0.0` 6 MB、`windows/WindowsLibraryExample` 6 MB、`docs/1.13.0` 6 MB。

リリースごとの履歴の増え方（`git rev-list --objects --disk-usage <前のタグ>..<タグ>`）:

| 区間 | 増えた量 |
|---|---|
| 1.9.0 → 1.10.0 | 3.9 MiB |
| 1.10.0 → 1.11.0 | 2.0 MiB |
| 1.11.0 → 1.12.0 | 52.3 MiB（Windows の再編。DLL などの新しい配布物） |
| 1.12.0 → 1.13.0 | 11.9 MiB |
| 1.13.0 → 今 | 1.5 MiB |

1 リリースで数 MB〜50 MB ほど。このままでも 10 GB までは 100 回以上のリリースの余裕があるが、配布物のバイナリ（xcframework・AAR・DLL）は差分が効きにくく、OS や成果物が増えるほど 1 回の増え方が大きくなる（iOS 2.0.0 で xcframework が 2 つになる。[feature-split-distribution](../feature-split-distribution/README.md) で成果物を機能ごとに分けるとさらに増える）。

## 対応方針（案）

これから増やさない方から始める。過去の履歴を減らすには履歴の書き換え（`git filter-repo` など）と force push が要り、公開リポジトリでは clone した人やフォークへの影響が大きいので、最後の手段にする。**（2026-12-12 に撤回: 履歴の書き換えはしない。artifact の記録を git の履歴に残す運用にしたため。`../../README.md`「文書の残し方と畳み方」、`../sdk-maintenance/plans/2026-12-06-sdk-maintenance-items.md` の L）**

| 案 | 中身 | 良い点 | 気になる点 |
|---|---|---|---|
| A（第一の候補） | 配布物を GitHub Releases の添付にし、`dist/` に新しい版をコミットしない | リポジトリの容量に数えない。配布物の置き場として一般的 | 今は dist をコミットして照合（`check_*_dist.py`）、2c の検証、マニュアルの依存の照合に使っている。手元で作った dist を照合してから添付する流れに変える必要がある。`unity-native-plugin` が dist を参照していないかも確かめる |
| B | ドキュメント（`docs/`）を公開用のブランチか別のリポジトリに移し、履歴を持たない形で更新する | `main` の履歴が増えない | 今は GitHub Pages が有効でない（API が 404）。どこで公開しているか、`publish_docs.sh` と `docs/latest` の使われ方を確かめてから決める |
| C | Git LFS | 手軽 | LFS にも容量と転送の上限があり、公開リポジトリで clone する人にも LFS が要る。優先は低い |
| D | 古い版の `manual/` と `docs/` をリポジトリから消す（履歴には残る） | 作業ツリーと clone の後のチェックアウトが軽くなる | 履歴は減らない。古い版を読む人への案内が要る |

## 着手するときに確かめること

- dist を使っている所の全部（リリースの手順、照合のスクリプト、マニュアル、`unity-native-plugin`、移行の手引き）
- `docs/` の公開先と、`docs/latest` を参照している所
- 着手の時期: 今は ios-c-abi の作業中なので、その後に行う。案 A は、配布物の形が変わる [feature-split-distribution](../feature-split-distribution/README.md) と合わせて決めるのがよい
