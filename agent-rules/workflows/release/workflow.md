引数: $ARGUMENTS

以下の手順を実行してください。

**リリースは Mac で行う。** 配布物の照合（ステップ 3 の iOS・macOS の `check_*_dist.py` は Xcode の道具を使う）に Mac が要る。Mac 以外で実行されたら、続けずにその旨をユーザーに伝える。API リファレンスとマニュアルは GitHub Actions が作って公開する（ステップ 5・6・8）ので、手元では作らない。

## ステップ1: 引数解析

`$ARGUMENTS` を解析する:
- `version=X.Y.Z` が含まれていればリリースバージョンとして使用する
- `lang=ja` が含まれていれば日本語、`lang=en` または指定なしは英語に設定する

## ステップ2: インタラクティブ入力

ダイアログで以下を確認する:

1. **リリースバージョン** — ステップ1 で取得済みの場合はスキップ
   - 例: `1.3.0`
   - ステップ1 で取得済みの場合、このステップで確認することは何もないので、ダイアログを出さずに
     ステップ3 へ進む

**マージ方式は選択させない。** ステップ5・ステップ6 とも `--merge`（merge commit）で固定であり、
squash は使用しない。

- 理由: `/commit-msg` で 1 コミットずつ理由を書き込む運用のため、squash するとその記述が
  develop と main の履歴から失われる
- 1.8.0 以前は feature→develop を squash で運用していた。`git log <前タグ>..<タグ>` の件数が
  バージョン間で揃わないのはこのため（1.7.0..1.8.0 は 2 件で、うち NTKIT-12 の作業は
  `feature: feature/NTKIT-12 (#20)` の 1 件に潰れている。1.8.0..1.9.0 は 17 件）
- 偽コンフリクトを防いでいるのはステップ6 の `--merge` だけである（ステップ6 参照）。
  ステップ5 を merge commit にすることは履歴の粒度の話であり、コンフリクトとは関係しない

## ステップ3: リリース前チェックリスト

**先に、マニュアルの版を進める。** 次を行う。`website/release.json` がもう `<version>` でも流す（配布物を組み直すと、OS ごとの版が変わることがあるため。変わりが無ければ 3 は要らない）。ここは下の「続行しますか？」で越えない:

1. `dist/<version>/` に 4 つの OS の配布物がそろっていることを確かめる。無ければ止めて、ユーザーに伝える
2. `python3 -I website/scripts/set_release.py <version>` を流す。配布物の名から OS ごとのライブラリの版を読み、`release.json` を書く。止まったときは、`release.json` を手で書かず、言われた原因を直す
3. `git diff website/release.json` をユーザーに見せ、OS ごとの版が今回のリリースで正しいことを確かめる
4. 概要の「Version」（`website/src/content/docs/index.md` の `<!-- id: version -->` の下）に `### <version>` があり、今回変わったことが書いてあるかを、英語・日本語・韓国語で見る。無ければ `agent-rules/workflows/write-manual/workflow.md` のステップ 8 の (c) で書く
5. 変わったものがあれば、commit-msg の手順でコミットしてから続ける

以下を順に確認し、結果を ✅ / ❌ / 対象外 で一覧表示する。区分は 3 つ（利用者の決定、2026-12-27。分けた理由は `artifact/topics/sdk-maintenance/designs/2026-12-27-one-person-steps-design-v1.md`）:

- **必須**: 通らなければ出さない
- **条件付き**: 項目に書いた所が前の版のタグから変わっていれば必須。変わっていなければ「対象外」
- **任意**: あれば良い。❌ でも出せる

| 区分 | 項目 | 確認方法 |
|---|---|---|
| 必須 | ブランチ | `git branch --show-current` が `feature/` または `release/` 系であること |
| 必須 | 未コミット変更 | `git status --porcelain` の出力が空であること |
| 必須 | dist | `dist/<version>/` が存在し、android / ios / mac / windows の各アーティファクトが揃っていること |
| 必須 | dist 整合（Android） | `python3 scripts/android/check_android_dist.py <version>` が FAIL 0 件で終了すること（`dist/<version>/android/` の 2 つの AAR・`include/NativeToolkitC/`・`m2/` を見る。ヘッダーが今のソースと同じか、`libntk.so` の ABI・16 KB の整列・公開する関数、POM と Module Metadata の版と依存、マニュアルの依存の一覧が合っているか。`<version>` が `website/release.json` の `release` と違うと manual の項目が失敗する（`--skip-manual` は古い版の dist をわざと調べるときのもので、リリースでは使わない）。NDK のツールは PATH・`ANDROID_NDK_HOME`・SDK の `ndk/` から探す。見つからなければ `--readelf` / `--nm` / `--strip` で渡す） |
| 必須 | dist 整合（iOS） | `python3 scripts/ios/check_ios_dist.py <version>` が FAIL 0 件で終了すること（`dist/<version>/ios/` の 2 つの xcframework と `include/NativeToolkitC/` を見る。スライス、capi が公開する関数が今のヘッダーと同じか、依存・install name・版・最小 iOS・bundle id、capi が Swift のモジュールを配らないこと、プライバシーマニフェスト、署名が無いこと。`artifact/topics/ios-c-abi/README.md` の 7.3） |
| 必須 | dist 整合（macOS） | `python3 scripts/mac/check_mac_dist.py <version>` が FAIL 0 件で終了すること（`dist/<version>/mac/` の 2 つの xcframework と `include/NativeToolkitC/` を見る。スライス `macos-arm64_x86_64`、capi が公開する関数が今のヘッダーと同じか、依存・install name・rpath・版・最小 macOS・bundle id、capi が Swift のモジュールを配らず `MacLibrary.framework` を埋め込まないこと、版付きの framework の symlink と ad-hoc で署名し直せること、署名が無いこと、組んだ Mac のパスがどのファイルにも無いこと。`artifact/topics/macos-c-abi/plans/2026-11-22-macos-c-abi-plan.md` の 7.3） |
| 必須 | dist 整合（Windows） | `python3 scripts/windows/check_windows_dist.py <version>` が FAIL 0 件で終了すること（`dist/<version>/windows/` が今のソースから作られたか、ヘッダー・版番号付きのファイル名・DLL の関数名が合っているかを見る。`source` が ❌ なら `build_windows_library_dll.ps1` の全体ビルドで作り直す） |
| 必須 | 公開面の照合 | 次の 5 つがどれも終わりの値 0 で、FAIL が 0 件であること。`python3 scripts/android/check_c_abi_contract_android.py`、`DEVELOPER_DIR=<配布物を組んだ Xcode> python3 scripts/ios/check_c_abi_contract_ios.py --require-compile --require-complete`、同じく `scripts/mac/check_c_abi_contract_mac.py --require-compile --require-complete`、`python3 scripts/windows/check_c_abi_contract_windows.py`、`python3 scripts/windows/check_cpp_api_contract.py`（公開のヘッダー・`.def`・設計の表と、実装の受け口が合っているか。`symbols` の SKIP は ❌ にしない: 配布物が公開する関数は、上の dist 整合が見る） |
| 必須 | 製品のテスト | 4 つの OS の全件のテストに合格した記録（コマンド、件数、流したコミット）があること。Android は `scripts/android/test_android.sh --serial <エミュレーター> --include-host`。iOS は `scripts/ios/test_ios.sh --udid <シミュレーター>` と、同じ指定に `--capi`、`--capi-ui` を付けた 2 回。macOS は `scripts/mac/test_mac.sh --where vm` と `--where vm26` のそれぞれで、付けない回と `--capi`、`--capi-ui` の 3 回ずつ。Windows は Windows の機械で `scripts/windows/test_windows.ps1`。流したコミットから HEAD までに、その OS のフォルダー（`android/`・`ios/`・`mac/`・`windows/`）が変わっていなければ、その記録を使う（`git diff --stat <流したコミット> HEAD -- <フォルダー>/` が空。配布物を組むときに書く版の番号だけの差は除く）。変わっていれば、その OS の分を流し直す |
| 条件付き | 実機の確かめ | 通知・Share・パネルなど、画面に出るものの動きが変わっていれば、変わった OS の実機で確かめた記録があること。実機とこの Mac の操作は、`agent-rules/device-testing.md` のとおり利用者の許可を得てから行う。許可が無いか実機が無いときは ❌ とし、確かめずに出すかを利用者に決めてもらって、「確かめていない」とリリースノートに書く |
| 条件付き | Windows の ASan | 前の版のタグから Windows のソースが変わっていれば（`git diff --stat <前タグ> HEAD -- windows/WindowsLibrary windows/WindowsLibraryCApi` が空でない）、Windows の機械で `scripts/windows/test_windows.ps1 -Asan` を流した合格の結果（報告 0 件）があること。Mac では流せないので、件数と、流したコミットを書いた記録を受け取る。流したコミットから HEAD までに同じ 2 つのフォルダーが変わっていれば（配布物を組むときに版を書く `.rc` だけの差は除く）、流し直してもらう。ソースが変わっていない版では「対象外」とする |
| 必須 | ライブラリの版 | 前の版のタグからの公開面と動きの変更が、OS ごとのライブラリの版（`website/release.json` の `lib`）の上げ方と合うこと。決まりは `agent-rules/coding-rules/common.md` の「版と非推奨」。あわせて、最低の OS や道具の版を上げるなら前のリリースノートで予告してあること、`website/src/content/docs/spec/versions.md` の対応の表が今のビルドの設定と合うことを見る |
| 必須 | スクリプトの自己テスト | `./scripts/common/test_scripts.sh` が `all <N> files passed` で終わること（全 OS と `website/` の自己テスト。並べて流し、約 6 分。scripts を変えていない版でも流す。公開ヘッダーや製品のテストのソースも読むので、そちらを変えただけで落ちることがある。端末は使わない。Windows の機械が要る部分は SKIP になる。落ちたものは、照合器やテストのランナーが今の木で正しく動かないことを示すので、直してから続ける） |
| 必須 | manual | `website/release.json` の `release` が `<version>` であること（上で進めたもの。マニュアルの原稿 `website/src/content/docs/` は版のフォルダーを持たず、成果物の版はこのファイルが持つ。1.15.0 までのマニュアルは `manual/<version>/` とそのタグにある） |
| 任意 | artifact の README | `find artifact -name README.md -size +20k` が何も出さないこと（README を小さく保つ。`artifact/README.md`「README に書くもの」） |
| 必須 | manual 整合 | `./scripts/common/verify_manual.sh` が停止項目 0 件で終了し、`website/` の `npm run check` が問題 0 件で終了すること（版の引数は取らない。画像・リンクとアンカー・成果物名・原稿と訳の決まり・組み上がりを検出する。警告項目は ❌ にしない） |
| 条件付き | C の例の照合 | 公開の C ヘッダーか、マニュアルの C の例が変わっていれば、C の例の 4 つの照合器（`agent-rules/workflows/verify-manual/workflow.md` のステップ 3）が FAIL 0 件で終了すること |
| 任意 | 訳の追い付き | 日本語・韓国語のページが英語に追い付いていること（遅れた訳には、サイトが注記を出す） |

必須と、対象になった条件付きの項目に ❌ が 1 件でもあれば、リリースを止めて、直すものを示す（実機の確かめだけは、上のとおり利用者に決めてもらう）。直した後は、このステップを初めから行う。任意の項目だけが ❌ なら、内訳を示して「任意の項目に未通過があります。続行しますか？」を確認する。続行するなら次へ、しないなら終了する。

**manual 整合が ❌ の場合は、内訳を提示する。**
前のリリースのタグを `git worktree add` で取り出し、その木の verify-manual のワークフローに書かれた検査を流して差分を取り、今回のリリースで作り込んだものか、前のリリースから引き継いだものかを区別して示す。前のタグが `website/` より前の形（1.15.0 まで）なら、検査の項目も道も違って比べられないので、すべて今回のものとして示す。
詳細は `agent-rules/workflows/verify-manual/workflow.md` を参照する。

## ステップ4: リリースノート生成

1. `git log main..HEAD --oneline` を実行してコミット一覧を取得する
2. conventional commits の type 別に分類する:
   - `feat` → Features
   - `fix` → Fixes
   - `docs` → Documentation
   - `chore` / `refactor` / その他 → Chores
3. 以下のフォーマットで Markdown を生成する:

```
## [X.Y.Z] - YYYY-MM-DD

### Features
- ...

### Fixes
- ...

### Documentation
- ...

### Chores
- ...
```

- 該当するコミットがないセクションは省略する
- 日付は今日の日付を使用する

4. 生成内容を表示し、「このリリースノートで進めますか？」を確認する:
   - 進める: 次へ
   - 修正する: 修正内容をテキスト入力で受け付け、内容を更新して再確認
   - キャンセル: 終了

## ステップ5: feature → develop PR を作成する

（急ぐ直しと脆弱性の直しは、このステップを飛ばして `main` へ直接出す。`agent-rules/issue-triage.md` の「急ぐもの」に従う）

1. `gh pr create --base develop --title "feature: <現在のブランチ名>" --body "<ステップ4のリリースノート>"` を実行する
2. PR URL を表示する
3. **文書の組み立てを待つ**（下の「PR の `site-build` を確かめる」）。合格するまでマージに進まない
4. 「PR をマージしますか？」を確認する:
   - マージする: `gh pr merge <PR番号> --merge --delete-branch` を実行する
     （`--squash` は使用しない。ステップ2 参照）
   - あとで手動でマージする: PR URL を表示して終了

### PR の `site-build` を確かめる（ステップ5・ステップ6 で使う）

`site-build` は、サイトとすべての API リファレンスを、公開するときと同じ道具で組む。**合格しなければマージしない。「続行しますか」で越えない。** API リファレンスの元（ソース、Doxyfile、Gradle の設定）の誤りは、製品のタグを押した後では、製品の版を上げないと直せないため。

1. PR の先頭のコミットを取る: `gh pr view <PR番号> --json headRefOid --jq .headRefOid`
2. **そのコミット**の `site-build` の実行を探す: `gh run list --event pull_request --commit <コミット> --json databaseId,name,status,conclusion,url --jq '.[] | select(.name == "site-build")'`（`--workflow` は使わない。ワークフローが `main` に入る前の PR では 404 になる）
   - 出ていなければ、少し待って探し直す。**検査が無いことを、合格と取り違えない**（コンフリクトのある PR では実行が作られない。先にコンフリクトを解く）
3. 終わるまで待つ: `gh run watch <databaseId> --exit-status`（10 分ほど）
4. 仕事ごとの結果を見る: `gh run view <databaseId> --json jobs --jq '.jobs[] | [.name, .conclusion] | @tsv'`。**`plan`・`api`・`build` の 3 つとも `success`** なら合格。`release` は PR では `skipped` が正しい。`api` が `skipped` は不合格
5. 不合格なら、ログを見て原因を直し、push して 1 からやり直す（コミットが変わるので、前の結果は使わない）。取り先が落ちていたなど、こちらの誤りでないものは流し直す（`gh run rerun <databaseId> --failed`）

## ステップ6: develop → main PR を作成する

（ステップ5 でマージした場合のみ実行）

- **マージ方式は必ず `--merge`（merge commit）を使用する。squash は使用しない**
  - 理由: develop→main を squash すると、main 側のコミットが develop の履歴と親子関係を持たなくなる
    - 次回リリース時に `git merge-base develop main` が実際より古いコミットまで遡ってしまい、develop 側で既に取り込み済みの変更が「両側で別々に変更された」と誤認されて偽コンフリクトが発生する
    - `--merge` ならマージコミットの第 2 親が develop の先端になるため、`git merge-base` が正しい位置を指す
  - **偽コンフリクトを防いでいるのはこのステップだけである。** ステップ5 も merge commit だが、
    それは履歴の粒度のためであって、コンフリクト対策ではない
- `--delete-branch` は付けない（`develop` は残す必要がある）

1. `git fetch origin && git checkout develop && git pull origin develop` を実行する
2. `gh pr create --base main --title "Release v<version>" --body "<ステップ4のリリースノート>"` を実行する
3. PR URL を表示する
4. ステップ5 の「PR の `site-build` を確かめる」を、この PR で行う。合格するまでマージに進まない
5. 「develop → main PR をマージしますか？」を確認する:
   - マージする: `gh pr merge <PR番号> --merge` を実行する
     - コンフリクトが発生した場合:
       - `gh pr checkout <PR番号> && git fetch origin main` を実行する
       - コンフリクトファイルについて、`origin/main` 側の blob ハッシュが develop の過去コミット（前回リリース時点など）の blob ハッシュと一致するか確認する（squash-merge 由来の偽コンフリクトである可能性が高いため）
       - 一致する場合: `git merge -X ours origin/main` で develop 側の内容を採用してマージし、push する。PR の先頭が変わるので、4 からやり直す
       - 一致しない場合（真のコンフリクト）: 内容を確認しユーザーに解決方針を確認する
   - あとで手動でマージする: PR URL を表示し、「手動マージ後にタグ・GitHub Release を作成しますか？」を確認する
     - 作成する: ステップ7 へ
     - スキップ: 終了

## ステップ7: タグを打って GitHub Release を作成する

（ステップ6 で main へマージした、またはユーザーが手動マージ後に続行を選択した場合のみ実行）

**最初の 1 回だけ**: 変えられないリリース（Immutable releases）がまだ有効でなければ、先に `agent-rules/workflows/publish-site/workflow.md` の「最初の 1 回だけ」の 1 を行う（リポジトリの設定。ユーザーの許可を取る）。Release は公開したときの設定で固まるので、後から有効にしても、この版の Release には効かない。

1. `git checkout main && git pull origin main` を実行する
2. `git tag <version>` を実行する
3. `git push origin <version>` を実行する
4. `gh release create <version> --title "<version>" --notes "<ステップ4のリリースノート>"` を実行する
5. Release URL を表示し、ステップ8 へ進む

## ステップ8: 文書のサイトに版を足す

`agent-rules/workflows/publish-site/workflow.md` の「版を足す」を行う（初めての公開なら、その前に「最初の 1 回だけ」も）。外への操作は、そこに書かれたとおり毎回ユーザーの許可を取る。

**`docs/<version>-1` の公開が済むまで、ライブラリのソース（テストを含む）の変更を `main` に入れない。** API リファレンスは製品のタグと同じソースから作るので、変わっていると最初の公開が止まる。

ここで止まっても、製品のリリースは済んでいる。止まった所と、次にすることをユーザーに伝えて終える。
