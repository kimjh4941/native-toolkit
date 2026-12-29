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
5. `python3 scripts/common/check_api.py --write <version>` を流し、`api/<version>/` を作る。リリースした版のフォルダーが 2 つより多くなれば、古いものを `git rm` で消す（`api/README.md`）
6. `python3 scripts/common/check_api.py --dist <version>` を流し、「破壊的」と「足しただけ」の一覧をユーザーに見せる。版が足りなければ、止めて伝える（版を上げて配布物を組み直し、2 からやり直す）。印を付けずに消した API があれば止まる。印で予告できなかったものだけ、理由を `api/<version>/removals.json` に書く（書くかはユーザーが決める）
7. 変わったものがあれば、commit-msg の手順でコミットしてから続ける
8. `python3 scripts/common/release_assets.py make <version>` を流し、Release に添付するもの（OS ごとの zip、iOS・macOS のデバッグシンボル、`SHA256SUMS`）が作れることを確かめる。シンボルは、iOS・macOS の配布物を組んだときに `build/symbols/<version>/` に出る（コミットしない）。無いか、別のビルドのものだと言われたら、その OS を `README.md` のコマンドで組み直し、2 からやり直す

次に、機械で決まる検査をまとめて流す（約 10 分。区分と、分けた理由は `artifact/topics/sdk-maintenance/designs/` の 2026-12-27 の 2 つの設計）:

```bash
python3 scripts/common/check_release.py <version>
```

表をそのままユーザーに見せる。`FAIL` か `MISSING` が 1 つでもあれば、**リリースを止めて**直すものを示す。越える指定は無い。直した後は、落ちたものを `--only <名前>` で確かめてから、**最後に全部を流し直す**（`--only` だけでは合格にならない）。`N/A` は今回は要らないもの、`NOTE` は止めないもので、内訳を示して続けるかを尋ねる。

| 結果の名前 | 見ているもの・落ちたとき |
|---|---|
| `branch`、`committed` | `feature/` か `release/` の枝で、未コミットの変更が無い |
| `site-version` | `website/release.json` が `<version>` と `dist/<version>/` の版を指す |
| `dist-<os>` | 配布物の照合器（`scripts/<os>/check_<os>_dist.py`）。今のソースから作られ、中身・版・公開する関数が合う。`source` が落ちたら、組んだ後にライブラリのソースかビルドの設定が変わっているので、`README.md` のコマンド（2 つのモジュールを一度に組む。Windows は `build_windows_library_dll.ps1` の全体ビルド）で組み直す。NDK の道具が見つからないときの渡し方は照合器の説明にある |
| `c-<os>`、`cpp-windows` | 公開のヘッダーと実装の受け口の照合 |
| `c-names` | 4 つの OS の公開の C ヘッダーの名前の決まり（`agent-rules/coding-rules/common.md` の「名前の付け方」） |
| `api` | 前のリリースから変わった公開の API と、ライブラリの版の上げ方。`api/<version>/` が配布物と同じか |
| `examples-<os>`、`manual`、`site` | マニュアルの C の例、原稿の整合（`agent-rules/workflows/verify-manual/workflow.md`）、サイトの組み上がり |
| `test-<回>` | 製品のテストの記録。テストのランナーが `build/test-records/` に書いたものを読む。`MISSING` には、流すコマンドが出る。合格した後に、その OS のフォルダーかランナーが変わると、もう一度要る（版の番号だけの変更は除く）。Windows の分は、Windows の機械の `build/test-records/windows*.json` をこの Mac の同じ場所に写す。`test-windows-asan` は、前のリリースから Windows のライブラリのソースが変わったときだけ要る |
| `readmes` | `artifact/` の README が 20 KB を超えていない（止めない） |
| `self-tests` | scripts の自己テスト。約 6 分。落ちたら、検査かランナーが今の木で正しく動いていない |

**機械で決まらないものを、人が見る。** 1 つずつユーザーに示し、確かめた結果を ✅ / ❌ / 対象外 で書く:

| 区分 | 項目 | 確認方法 |
|---|---|---|
| 必須 | 動きの変更と版 | `check_api.py` は宣言だけを見て、「少なくともこれだけ上げる」を言う。名前が同じで動きだけが変わったもの（`agent-rules/coding-rules/common.md` の「版と非推奨」）があれば、その分も版に入っていること |
| 必須 | 道具から見えない値 | Swift の enum の生の値と、公開の定数の値は、`check_api.py` から見えない。`git diff <前タグ> HEAD -- ios/IosLibrary/IosLibrary mac/MacLibrary/MacLibrary` で、変わっていないこと |
| 必須 | 消した API の理由 | `api/<version>/removals.json` があれば、理由が正しく、移行の手引きに書いてあること |
| 必須 | 対応の表と予告 | 最低の OS や道具の版を上げるなら、前のリリースノートで予告してあること。`website/src/content/docs/spec/versions.md` の対応の表が、今のビルドの設定と合うこと |
| 必須 | 配布する部品の脆弱性 | `python3 scripts/common/check_vulnerabilities.py`（Android。外の OSV に部品の名前と版を尋ねる）が 0 件で、GitHub の Dependabot alerts に、配布するものに入る部品の知らせが残っていないこと。あれば `agent-rules/issue-triage.md` の「使っている部品の脆弱性」に従う |
| 条件付き | 実機の確かめ | 通知・Share・パネルなど、画面に出るものの動きが変わっていれば、変わった OS の実機で確かめた記録があること。実機とこの Mac の操作は、`agent-rules/device-testing.md` のとおり利用者の許可を得てから行う。許可が無いか実機が無いときは ❌ とし、確かめずに出すかを利用者に決めてもらって、「確かめていない」とリリースノートに書く |
| 任意 | 訳の追い付き | 日本語・韓国語のページが英語に追い付いていること（`python3 -I scripts/common/translation_status.py`。遅れた訳には、サイトが注記を出す） |

必須と、対象になった条件付きの項目に ❌ が 1 件でもあれば、リリースを止めて、直すものを示す（実機の確かめだけは、上のとおり利用者に決めてもらう）。直した後は、このステップを初めから行う。任意の項目だけが ❌ なら、内訳を示して「任意の項目に未通過があります。続行しますか？」を確認する。続行するなら次へ、しないなら終了する。

**`manual` か `site` が落ちた場合は、内訳を提示する。**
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
2. `python3 scripts/common/release_assets.py make <version>` を流す。`build/release-assets/<version>/` に、このコミットの配布物から添付するものができる
3. `git tag -a <version> -m "Release <version>"` を実行し、`git push origin <version>` を実行する
4. 下書きの Release を作り、添付する。**変えられないリリースには、公開した後に添付を足せない**ので、公開は 6 で行う:
   `gh release create <version> --draft --verify-tag --title "<version>" --notes "<ステップ4のリリースノート>" build/release-assets/<version>/*`
5. 添付を空のフォルダーに落とし直し、作ったものと同じことを確かめる。違えば、公開せずに止める:
   `gh release download <version> --dir <空のフォルダー>`、`python3 scripts/common/release_assets.py check <version> --from <そのフォルダー>`
6. `gh release edit <version> --draft=false --latest` で公開する
7. Release URL を表示し、ステップ8 へ進む

4 から 6 の途中で落ちたら、下書きを消さずに続ける。添付が欠けるか違うときは、`gh release upload <version> build/release-assets/<version>/* --clobber` で付け直す。余分なものが付いているときは、`gh release delete-asset <version> <名前> --yes` で外す。その後、空のフォルダーを新しく作って 5 からやり直す。

## ステップ8: 文書のサイトに版を足す

`agent-rules/workflows/publish-site/workflow.md` の「版を足す」を行う（初めての公開なら、その前に「最初の 1 回だけ」も）。外への操作は、そこに書かれたとおり毎回ユーザーの許可を取る。

**`docs/<version>-1` の公開が済むまで、ライブラリのソース（テストを含む）の変更を `main` に入れない。** API リファレンスは製品のタグと同じソースから作るので、変わっていると最初の公開が止まる。

ここで止まっても、製品のリリースは済んでいる。止まった所と、次にすることをユーザーに伝えて終える。
