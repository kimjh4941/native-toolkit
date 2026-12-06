# 1b の前の測りの試作

段取りと通る条件は `../../2026-11-30-macos-c-abi-1a-before-1b-plan.md`。組み立ての物（`.app`）はリポジトリに入れない。画面・通知・貼り付け板・パネルを使うものは区分 3（`agent-rules/device-testing.md`）で、条件を満たす VM の中だけで流す。この Mac では組めることの確かめ（`--build-only`）と、画面を使わない静的な確かめ（`1a1-1a3-headers-rpath/check.sh` を `--run` なしで、`1a2-interface/check.sh`）だけを行う。

| フォルダー | 項目 | 組み方・流し方 |
|---|---|---|
| `common/` | 共通: `build-app.sh`（1 つ以上の Swift のソースから ad-hoc で署名した `.app` を作る。sandbox・Hardened Runtime・`disable-library-validation`・framework の埋め込み・`Contents/PlugIns`）と `log.swift`（時刻付きの行のログ。sandbox では container の tmp に書く） | 各フォルダーの script から使う |
| `mm12-launch-state/` | MM-12: 起動の各時点の `isFinishedLaunching`・`NSApp.isRunning`、install の時期ごとのコールドスタートの分類、起動の後の install | `run.sh`（クリックの要らない起動）と `uitest/Mm12ColdStartTests.swift`（バナーのクリック） |
| `mm2-mm4-modal/` | MM-2（列の 2 つ目と始まりの時間）、MM-3（ホストのモーダルの下の取り消しと「前面に戻ったら閉じる」）、MM-4（`runModal` の戻り値） | `common/build-app.sh NtkMm2 dev.ntkprobe.mm2 common/log.swift:mm2-mm4-modal/main.swift` で組み、`open -W` で流す（自分で閉じる） |
| `mm5-mm11-share-order/` | MM-5（同じ回の 2 つのピッカー）、MM-11（ピッカーとアラートの順） | 同上（サービスは選ばず `close()` で閉じる） |
| `mm13-permission-background/` | MM-13（後ろからの権限の要求） | 同上で組み、`uitest/Mm13PermissionTests.swift`（各前に 0a の `ncreset.sh`） |
| `1a11-clipboard-privacy/` | 1a-11（一般の貼り付け板の確認） | `build.sh`（書き手と読み手、読み手にだけプレビューの設定）と `uitest/Clip1a11Tests.swift` |
| `1a5-bundleless/` | 1a-5（bundle の無いプロセス） | `run.sh` |
| `1a4-signing-sandbox/` | 1a-4（署名の組と起動、sandbox のパネルのファイル） | `run.sh <1a-9 の雛形の出力>` と `uitest/Sign1a4Tests.swift` |
| `1a1-1a3-headers-rpath/` | 1a-1（ヘッダーの置き場と include の形）、1a-3（rpath と置き場） | `check.sh <1a-9 の雛形の出力> [--run]`（`--run` の起動は VM で） |
| `1a2-interface/` | 1a-2（26.6 で組んだ interface を 26.3 で読む） | `check.sh <リポジトリ>`（組み立てだけ） |
