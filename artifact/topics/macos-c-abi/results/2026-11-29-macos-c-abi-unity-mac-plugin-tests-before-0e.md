# UnityMacPluginTests の 1 回の実行（0e の前。D-22）

- 日付: 2026-11-29（UTC 02:17 ごろ）
- 目的: 0e で `UnityMacPlugin` をワークスペースのビルドと `test_mac.sh` から外す前に、`UnityMacPluginTests` の 75 件を一度流して結果を残す（計画の 0d・0e の行、DoD の D-22）。基準には入れない

## 流した木

- `7bcbd341`（0d を閉じたコミット）の `mac/` そのもの。`git archive 7bcbd341 mac` を VM の作業用のフォルダーに展開して組んだ
- 作業ツリーには 0e の直し（`UnityMacPlugin` をワークスペースから外したもの、未コミット）が入っていて、その木では組めないため、コミットから取った

## 流した VM と理由

- **26 の VM**（`ntk-macos-26`、macOS 26.6.2 25G83、Xcode 26.6 17F113、ad-hoc 署名）
- 理由: 0e の始めの Support の直しの確かめで 26 の VM がちょうど起きていて、VM は 1 台ずつしか動かさない（メモリ）ため、切り替えずに流せた。テストは一般の貼り付け板を消すものを含むが、VM の中なのでこの Mac の私物には届かない（D-21 の改め、2026-11-28）。この Mac では流していない

## 手順

```sh
xcodebuild test -workspace MacWorkspace.xcworkspace -scheme UnityMacPlugin \
  -destination "platform=macOS,arch=arm64" -derivedDataPath <作業用>/dd \
  -resultBundlePath <作業用>/r.xcresult -collect-test-diagnostics never \
  CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual DEVELOPMENT_TEAM= PROVISIONING_PROFILE_SPECIFIER=
```

- DerivedData は空から（ビルドを含む）。結果は `xcresulttool get test-results summary` で読んだ。作業用のフォルダーと結果の束は、読んだ後に VM から消した

## 結果

| 項目 | 値 |
|---|---|
| 結果 | `** TEST SUCCEEDED **`（`result: Passed`） |
| 件数 | 75 件（Swift Testing の `@Test` 75 個） |
| 通った | 75 |
| 落ちた | 0 |
| 飛ばした | 0 |
| 所要時間 | 全体（ビルドとテスト）約 22 秒、xcresult の開始から終わりまで約 21 秒 |

- 落ちたテストは無い
- ビルドの警告（参考）: `UnityMacNotificationJsonParser.swift:198` の 1 件（`NotificationAuthorizationStatus` の `switch` が未知の値を扱っていない。Swift 6 の言語モードでは誤り）と、App Intents のメタデータの抽出を飛ばした知らせが 3 件
