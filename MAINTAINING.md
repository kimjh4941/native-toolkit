# 保守の手順（人が手で回すためのもの）

直してから出すまでに、打つコマンドだけを順に書く。AI が無くても、これだけでリリースできる。理由と、落ちたときの直し方は、各章の終わりに書いた文書にある。

- リポジトリの一番上のフォルダーで、Mac から打つ（Windows の行だけは Windows の PC）
- `<版>` は製品の版（例: `1.16.0`）、`<ライブラリの版>` は OS ごとの版（例: Android `3.0.0`）
- 重いもの（VM・エミュレーター・シミュレーター・ビルド）は 1 つずつ動かす

## 1. 用意

```bash
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer
~/Library/Android/sdk/emulator/emulator -list-avds     # Android の端末の名前
xcrun simctl list devices available                    # iOS のシミュレーターの UDID
tart list                                              # macOS の VM の名前
```

足りないものがあれば（新しい Mac、壊れた VM など）、`agent-rules/test-environment.md` で作る。

## 2. 直す

1. 枝を切る: `git switch -c feature/<名前> develop`（急ぎの直しは `git switch -c release/<版> main`）
2. 不具合なら、先に失敗するテストを足してから直す
3. 公開の API を変えたら、版の上げ方が足りるかを見る

```bash
python3 scripts/common/check_api.py                    # 前のリリースとの比べ
python3 scripts/common/check_c_names.py                # C の関数の名前の決まり
```

詳しく: `agent-rules/coding-rules/`、不具合の受け方は `agent-rules/issue-triage.md`

## 3. 確かめる（直している間）

```bash
scripts/common/test_feature.py plan --changed          # 何を流すかを見るだけ
scripts/common/test_feature.py run --changed --android <serial> --ios <UDID> --mac vm --skip windows
scripts/common/test_scripts.sh                         # scripts/ を変えたとき
python3 -I scripts/common/verify_manual.py             # ガイドを変えたとき
```

`--mac vm` の前に VM を起動する。終わったら `tart stop <VM の名前>`。

```bash
tart run ntk-macos-15-new --no-graphics --no-clipboard
```

自分の iPhone と、この Mac の画面を使うテストは、ここには入らない。流すときは `agent-rules/device-testing.md` を読む。

## 4. 組む

版を上げ、全部コミットしてから組む。配布物は `dist/<版>/` に入り、これもコミットする。

```bash
scripts/android/build_android_library_aar.sh -b release -m android_library -m android_library_capi -v <ライブラリの版> -r <版> --m2
scripts/ios/build_ios_library_xcframework.sh -c release -m IosLibrary -m IosLibraryCApi -v <ライブラリの版> --output-dir dist/<版>/ios
scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -m MacLibraryCApi -v <ライブラリの版> --output-dir dist/<版>/mac
```

```powershell
./scripts/windows/build_windows_library_dll.ps1 -c release -v <ライブラリの版> -r <版> -Package
```

組んだ後にライブラリのソースを変えたら、その OS を組み直す。

## 5. 全件のテスト

リリースには、ここの全部の合格の記録が要る。足りないものと、流すコマンドは次で分かる。

```bash
python3 scripts/common/test_record.py status
```

```bash
scripts/android/test_android.sh --serial <serial> --include-host
scripts/ios/test_ios.sh --udid <UDID>                  # 続けて --capi、--capi-ui を付けて 1 回ずつ
scripts/mac/test_mac.sh --where vm                     # 続けて --capi、--capi-ui。VM は ntk-macos-15-new
scripts/mac/test_mac.sh --where vm26                   # 同じく 3 回。VM は ntk-macos-26-7
```

Windows の PC では `scripts\windows\test_windows.ps1` と、`-Asan` を付けた回を流す。できた `build/test-records/windows*.json` を、この Mac の同じ場所に写す。

## 6. リリースの検査

```bash
python3 -I website/scripts/set_release.py <版>         # サイトの版を進める
python3 scripts/common/check_api.py --write <版>       # 公開の API の一覧を残す
python3 scripts/common/check_api.py --dist <版>        # 前のリリースから変わったものを読む
python3 scripts/common/release_assets.py make <版>     # Release に添付するものを作る
python3 scripts/common/check_vulnerabilities.py        # Android の部品に、知られた脆弱性が無いか
```

変わったものをコミットしてから、最後に全部をまとめて見る。

```bash
python3 scripts/common/check_release.py <版>
```

- `check_release.py` に `FAIL` か `MISSING` が 1 つでもあれば出さない
- 概要のページ（`website/src/content/docs/index.md` と `ja/`・`ko/`）の「Version」に、今回変わったことを書く
- 機械で決まらない確かめ（動きの変更、実機など）は、`agent-rules/workflows/release/workflow.md` のステップ 3 の 2 つ目の表を見る

## 7. 出す

ここから先は取り消せない。1 行ずつ、結果を見てから次へ進む。

```bash
gh pr create --base develop                            # site-build の合格を待ってからマージ（--merge）
gh pr create --base main --head develop                # 同じく。squash はしない
git switch main && git pull
python3 scripts/common/release_assets.py make <版>
git tag -a <版> -m "Release <版>" && git push origin <版>
gh release create <版> --draft --verify-tag --title <版> --notes-file <リリースノート> build/release-assets/<版>/*
gh release download <版> --dir <空のフォルダー>
python3 scripts/common/release_assets.py check <版> --from <空のフォルダー>
gh release edit <版> --draft=false --latest
```

その後、文書のサイトに版を足す: `agent-rules/workflows/publish-site/workflow.md` の「版を足す」。

詳しく: `agent-rules/workflows/release/workflow.md`

## 8. 年に 1 回

11 月に、OS・道具・依存の版をまとめて上げる: `agent-rules/yearly-update.md`
