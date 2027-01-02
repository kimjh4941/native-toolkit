# テスト環境を最初から作る

この Mac が壊れた、買い替えた、VM が壊れたときに、[MAINTAINING.md](../MAINTAINING.md) の 5 章（全件のテスト）を流せるようになるまでの手順。上から順に行う。

- **確かめた範囲**（2026-12-30）: 2 つの VM を作ったときに実際に流した手順を、記録と今の環境からまとめた。新しい Mac で最初から通したことはまだ無い。次に VM を作るとき（macOS 27。[毎年の更新](yearly-update.md)）にこの手順で作り、違った所を直す
- 版の数字は、書いた日の値。版の正本は「正本」の列のファイルで、違っていればファイルの方に従う
- VM の作成・複製・更新・削除は、agent は毎回利用者の許可を得てから行う（[device-testing.md](device-testing.md)）

## 1. この Mac にしか無いもの

GitHub から取り直せるものは、ここに書かない。

| もの | 場所 | 失ったら |
|---|---|---|
| macOS の VM 2 つ | `~/.tart/vms/`（計 73 GB） | 4 章で作り直す |
| VM に入る鍵 | `~/.tart/ntk-ssh/` | 4 章で作り直す |
| push していないコミット・stash | このリポジトリの `.git` | 戻せない。区切りごとに push する |
| テストの記録 | `build/test-records/` | 全件を流し直す |
| Apple の開発用の証明書 | キーチェーン | iPhone のテストの署名にだけ使う。Xcode で作り直す。配布物は署名しない |
| Claude のメモと会話 | `~/.claude/` | 戻せない。決めたことは `artifact/` に書いてあるので、仕事は続けられる |

**Mac 全体のバックアップ（Time Machine など）があれば、2 章より後のほとんどは要らない。** VM は止めてからバックアップを取る。

## 2. Mac の道具

Apple silicon の Mac。メモリーは 16 GB で足りるが、VM・エミュレーター・シミュレーターは 1 つずつ動かす。空きは 200 GB ほど見ておく（Xcode、シミュレーター、VM 2 つ、テストの出力）。

| 道具 | 版 | 正本 | 入れ方 |
|---|---|---|---|
| Xcode（組む・iOS のテスト） | 26.6 | `scripts/ios/ios_ui_runner.py` の `CAPI_UI_XCODE`、`website/api-tools.json` | <https://developer.apple.com/download/all/>（Apple ID が要る）。`/Applications/Xcode26.6.app` に置く |
| Xcode（利用者に求める下限。15 の VM でも使う） | 26.3 | `scripts/mac/mac_ui_runner.py` の `VM_XCODE` | 同じ。`/Applications/Xcode26.3.app` に置き、`sudo xcode-select -s /Applications/Xcode26.3.app/Contents/Developer` |
| Python | 3.12 | - | <https://www.python.org/downloads/> |
| JDK | JetBrains Runtime 21 | `android/gradle/gradle-daemon-jvm.properties` | <https://github.com/JetBrains/JetBrainsRuntime/releases> の `jbrsdk` を `~/Library/Java/JavaVirtualMachines/` に展開する。`/usr/libexec/java_home -v 21` で見つかればよい |
| Node | 26.15.0 | `website/.nvmrc` | nvm で `nvm install 26.15.0` |
| Doxygen | 1.18.0 | `website/api-tools.json`（違う版では止まる） | Homebrew。版が違えば、同じファイルの `url` から取る |
| Graphviz、GitHub CLI | - | - | `brew install graphviz gh`、`gh auth login` |
| tart | 2.30.1 | - | `brew install cirruslabs/cli/tart` |

Xcode を置いたら、Finder から開かずに、それぞれの初回の設定をターミナルで行う。ブラウザーで落とした Xcode を Finder から開くと、`xcode-select` の既定が一時的な場所に書き換わることがある（2026-12-29）。

```bash
sudo DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer xcodebuild -license accept
sudo DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer xcodebuild -runFirstLaunch
xcode-select -p                                        # 26.3 のまま
```

リポジトリを取り、コミットの名前とメールをこのリポジトリだけに設定する（`git config user.name`・`user.email`）。公開のリポジトリなので、個人や会社のメールを入れない。

## 3. Android と iOS

**Android**: Android Studio を入れ、SDK Manager で次を入れる。場所は既定の `~/Library/Android/sdk`。Gradle に場所を知らせるため、コミットしない `android/local.properties` を作る。

```bash
echo "sdk.dir=$HOME/Library/Android/sdk" > android/local.properties
```

| もの | 版 | 正本 |
|---|---|---|
| SDK Platform、Build-Tools | 36 | `android/` の `build.gradle.kts` の `compileSdk` |
| NDK | 30.0.16248370 | `android/android_library_capi/build.gradle.kts` の `ndkVersion` |
| CMake | 3.31.6 | 同じファイルの `cmake` の `version` |
| エミュレーター | Pixel 8、API 35、`google_apis_playstore`、arm64-v8a | `scripts/android/baselines/` のファイル名（`sdk_gphone64_arm64-35`） |

**iOS**: シミュレーターは 2 つ。iPhone 17（26.2）は基準があり、リリースの記録に使う（正本は `scripts/ios/ios_ui_runner.py` の `BASELINE_ENVIRONMENTS`）。iPhone 16（18.3）は、最低の版の側を見るための追加で、基準は無い。Xcode の設定の Components か `xcodebuild -downloadPlatform iOS -buildVersion <版>` で入れる。

`Simulator.app` と Device Hub は開かない（Mac のクリップボードを分け合う。[device-testing.md](device-testing.md)）。

## 4. macOS の VM

| | macOS 15 | macOS 26 |
|---|---|---|
| 名前（`--where`） | `ntk-macos-15-new`（`vm`） | `ntk-macos-26-7`（`vm26`） |
| 元のイメージ（`ghcr.io/cirruslabs/`） | `macos-sequoia-vanilla:15.7.7` | `macos-tahoe-vanilla:26.6.2` |
| 上げた先 | 15.8.3（24H241） | 26.7.5（25G450） |
| Xcode | 26.3（既定）と 26.6（C ABI 用） | 26.6 |
| ディスク | 80 GB | 90 GB |

正本は `scripts/mac/mac_ui_runner.py` の `VM_PROFILES`。イメージの利用者は `admin`、パスワードも `admin`（公開されている値）で、VM はこの Mac の中のネットワークにだけつなぐ。

以下は 26 の例。15 は、上の表の値に置き換える。取り込みは 1 つに 1〜2 時間、macOS の更新は約 1 時間かかった。

### 4.1 作る

```bash
tart clone ghcr.io/cirruslabs/macos-tahoe-vanilla:26.6.2 ntk-macos-26-7
tart set ntk-macos-26-7 --cpu 4 --memory 8192 --disk-size 90 --display 1024x768px
tart run ntk-macos-26-7 --no-graphics --no-clipboard   # このターミナルは開いたままにする
```

- `--display` の `px` を落とさない。落とすと通知の UI テストが落ちる
- `--no-clipboard` を必ず付け、`--dir` を付けない。ランナーが照らし、違えば流さない

### 4.2 鍵で入れるようにする

別のターミナルで行う。個人の `~/.ssh` の鍵と設定は使わない（`-F /dev/null`）。

```bash
mkdir -p ~/.tart/ntk-ssh && chmod 700 ~/.tart/ntk-ssh
[ -f ~/.tart/ntk-ssh/id_ed25519 ] || ssh-keygen -t ed25519 -N '' -f ~/.tart/ntk-ssh/id_ed25519
K=~/.tart/ntk-ssh; IP=$(tart ip ntk-macos-26-7)
ssh -F /dev/null -o UserKnownHostsFile=$K/known_hosts -o StrictHostKeyChecking=accept-new -o PubkeyAuthentication=no "admin@$IP" \
  'mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys' < $K/id_ed25519.pub
vm() { ssh -F /dev/null -i $K/id_ed25519 -o UserKnownHostsFile=$K/known_hosts -o IdentitiesOnly=yes "admin@$IP" "$@"; }
vm sw_vers
```

起動の直後は「Too many authentication failures」で切られることがあり、少し待つと通る。通ったら、パスワードで入る道を閉じる。

```bash
vm 'printf "PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n" | sudo tee /etc/ssh/sshd_config.d/100-ntk-keys-only.conf; sudo sshd -t'
```

ランナーは `known_hosts` を VM の IP アドレスで照らす。IP アドレスが変わったら、今の IP アドレスに残る古い鍵を消し、VM 専用の鍵で 1 回入って覚えさせる。

```bash
IP=$(tart ip ntk-macos-26-7); ssh-keygen -R "$IP" -f $K/known_hosts
ssh -F /dev/null -i $K/id_ed25519 -o UserKnownHostsFile=$K/known_hosts -o StrictHostKeyChecking=accept-new -o IdentitiesOnly=yes "admin@$IP" sw_vers
```

### 4.3 macOS を上げる

中の空きが足りないと、更新は始まらない（26 では 21.71 GB が要った）。イメージの復旧用の区画が macOS の区画のすぐ後ろにあり、ディスクを広げても macOS の区画は広がらない。先に VM を止めて、復旧用の区画を後ろへ動かす。15 は動かさずに上げられた（中の空き 18 GiB）。

```bash
vm 'sync; sudo shutdown -h now'
python3 -I scripts/mac/move_vm_recovery_partition.py --vm ntk-macos-26-7          # 読むだけ
python3 -I scripts/mac/move_vm_recovery_partition.py --vm ntk-macos-26-7 --write
```

道具が「the backup table is not at the end of the disk」と言ったら、起動し直して `vm 'yes | sudo diskutil repairDisk disk0'` を流し、止めてからやり直す。

起動し直してから、広げて、上げる。版の名前は `softwareupdate --list` に出たものを使う。

```bash
vm 'sudo diskutil apfs resizeContainer disk0s2 0; softwareupdate --list'
vm 'printf "admin\n" | sudo softwareupdate --install "macOS Tahoe 26.7.5-25G450" --restart --agree-to-license --user admin --stdinpass'
vm sw_vers                                             # 再起動の後に
```

- 欲しい版が一覧に無くなっていたら、そのメジャーの最新に上げ、4.6 で新しい版として入れる
- 100% まで進んでも再起動せずに終わることがあった（15.4.1 のイメージから 15.8.3）。より新しいイメージから作り直すと通った

### 4.4 Xcode を写す

`scp -r` は framework の中のリンクを実体に変えて署名を壊すので、`tar` で送る。15 は 26.3 と 26.6 の両方を写し、両方で `-runFirstLaunch` を行い、最後の `xcode-select` は 26.3 にする。

```bash
tar -C /Applications -cf - Xcode26.6.app | vm 'sudo tar -C /Applications -xf -'
vm 'sudo xcode-select -s /Applications/Xcode26.6.app/Contents/Developer; sudo xcodebuild -license accept; sudo xcodebuild -runFirstLaunch; xcodebuild -checkFirstLaunchStatus; echo $?; xcodebuild -version'
```

### 4.5 テストのための設定

```bash
vm 'sudo automationmodetool enable-automationmode-without-authentication; sudo DevToolsSecurity -enable; sudo dseditgroup -o edit -a admin -t user _developer'
vm 'sudo softwareupdate --install-rosetta --agree-to-license; arch -x86_64 /usr/bin/true && echo rosetta ok'
vm 'sudo pmset -a sleep 0 displaysleep 0; defaults read -g AppleLanguages'      # en-US であること
```

- Apple アカウントでサインインしない。Handoff は切る
- 通知の「画面の共有中も許可」は、ランナーが毎回 VM の中で設定する。15 で `dnd_prefs` が無いと言って止まったら、VM のシステム設定の「通知」を一度開いてから流し直す（この直し方は確かめていない）

### 4.6 ランナーに覚えさせる

ランナーは VM を IOPlatformUUID で見分けるので、作り直した VM は、そのままでは断られる。

```bash
vm 'ioreg -rd1 -c IOPlatformExpertDevice' | awk -F'"' '/IOPlatformUUID/{printf "%s", $4}' | shasum -a 256
```

1. 出た値を `VM_PROFILES` のその VM の `uuidSha256` に入れる。OS と Xcode の版、元のイメージ（`provenance`）が変わったら、それも直す
2. `scripts/common/test_scripts.sh mac/test_mac_ui_runner` を流す
3. `mac_ui_runner.py` は VM の私物の守りを持つので、差分を別のモデルか人が見てからコミットする
4. `scripts/mac/test_mac.sh --where vm26 --feature Dialog` で、資格の確かめと 1 つの機能が通ることを見る
5. OS と Xcode の版が前と同じなら、基準（`scripts/mac/baselines/`）はそのまま使える。版が変わったら、全件を `--baseline` を付けて流し、取り直す

`unity-native-plugin` も同じ 2 つの VM を使い、自分の `mac_vm_harness.py` に名前などを持つ。名前か UUID が変わったら、そちらにも知らせる。

## 5. iPhone と Windows の PC

**iPhone**: 流し方と許可の手順は [device-testing.md](device-testing.md)。Xcode に Apple ID を入れて開発用の証明書を作り、iPhone の開発者モードを有効にする。

**Windows の PC**: 下の順に用意する。書き方の決まりは [coding-rules/windows.md](coding-rules/windows.md)。

2027-01-02 に、テストに使っている PC に入っているものから書いた。**この手順で新しい PC を最初から通したことは無い。** 次に PC を用意するときにこの手順で行い、違った所を直す。入れた日が残っていないものは、順番を推定した。Visual Studio のインストーラーで手で選んだものと、ワークロードに付いて入ったものは、この PC の記録からは見分けられなかった。

### 入れるもの（入れる順）

| 順 | もの | 今の版 | 入れ方 | 何に要るか |
|---|---|---|---|---|
| 1 | Windows 11 | Home 26H2、ビルド 26300.10251 | Windows Update | UI テストは、ログオンしている本物の画面で流す |
| 2 | Git for Windows | 2.42.0 | <https://git-scm.com/download/win> | `core.autocrlf` は `true` |
| 3 | Python | 3.9.6（`python` で動くもの） | <https://www.python.org/downloads/>。`PATH` に足す | 照合器、スクリプトの自己テスト、テストの記録。3.10.11 と 3.12.1 も入っているが、確かめは 3.9.6 で行った |
| 4 | Visual Studio Community 2022 | 17.14.16（2025-10-03 に入れた） | <https://visualstudio.microsoft.com/> のインストーラー。選ぶものは下 | 組み立て、`vstest.console`、`dumpbin` |
| 5 | .NET 10 SDK（x64） | 10.0.400（2026-08-20 に入れた） | <https://dotnet.microsoft.com/download/dotnet/10.0> | UI テスト（`net10.0-windows`）。プロジェクトを作る前に入れる。Visual Studio に付いてくるのは 9.0.305 で、足りない |
| 6 | GitHub CLI | 2.100.0（2026-09-13 に入れた） | <https://cli.github.com/>、`gh auth login` | PR の状態を見る。テストには要らない |
| 7 | Windows App Runtime 2.7（x64） | 2.7.2.0 以上（NuGet の `2.7.2` が求める版） | <https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads> の 2.7.2 の x64 のインストーラー。この PC には前から入っていて、入れ直していない | 通知のテストとサンプルアプリ。framework・Main・Singleton が要る。DDLM は、Windows 11 のこの PC では無くても通る |

`python3` は、Microsoft Store を開くだけの別名（版 0.0.0.0）のままになっている。手で流すときは `python` と打つ。

Doxygen 1.14.0 も入っているが、今の文書は Mac で 1.18.0 を使って組むので、Windows には要らない。

### Visual Studio で選ぶもの

ワークロードは 3 つ入っている。

| ワークロード | 識別子 |
|---|---|
| C++ によるデスクトップ開発 | `Microsoft.VisualStudio.Workload.NativeDesktop` |
| .NET デスクトップ開発 | `Microsoft.VisualStudio.Workload.ManagedDesktop` |
| Windows アプリケーション開発 | `Microsoft.VisualStudio.Workload.Universal` |

次のコンポーネントが入っていることを、「個別のコンポーネント」で確かめる。

| コンポーネント | 識別子 | 何に要るか |
|---|---|---|
| MSVC v143 x64/x86 ビルドツール | `Microsoft.VisualStudio.Component.VC.Tools.x86.x64` | ライブラリ、C ABI、サンプル |
| Windows 11 SDK 10.0.26100 | `Microsoft.VisualStudio.Component.Windows11SDK.26100` | 同じ。入っている SDK はこれだけ |
| C++ AddressSanitizer | `Microsoft.VisualStudio.Component.VC.ASAN` | `test_windows.ps1 -Asan` |
| C++ の Windows App SDK の部品 | `Microsoft.VisualStudio.ComponentGroup.WindowsAppSDK.Cpp` | サンプルアプリ（WinUI 3） |
| MSIX のパッケージの道具 | `Microsoft.VisualStudio.ComponentGroup.MSIX.Packaging` | 同じ |

ほかにも ARM64、ATL/MFC、CMake、Vcpkg などが入っている。要らないものを外して通るかは確かめていない。

### 変える設定

| 設定 | 値 | 理由 |
|---|---|---|
| 開発者モード | オン | 署名していないサンプルアプリの AppX を登録する |
| PowerShell の実行ポリシー（CurrentUser） | `RemoteSigned` | `.ps1` を流す |
| 通知 | オン | 通知の UI テスト |

次は今の値で、これでなければ通らないかは確かめていない: 表示言語は日本語、画面は 1 枚で 1920×1080、拡大率は 100%、クリップボードの履歴はオン。

### リポジトリの用意

Developer PowerShell で 1 回だけ行う。`test_windows.ps1` は `packages.config` のパッケージを復元しない。

```powershell
git clone https://github.com/kimjh4941/native-toolkit
cd native-toolkit
msbuild windows\WindowsLibrary\WindowsLibrary.sln /t:Restore /p:RestorePackagesConfig=true
msbuild windows\WindowsLibraryExample\WindowsLibraryExample.sln /t:Restore /p:RestorePackagesConfig=true
```

コミットの名前とメールは、このリポジトリだけに設定する（`git config user.name`・`user.email`）。公開のリポジトリなので、個人や会社のメールを入れない。

### Windows の PC の終わりの確かめ

```powershell
python scripts\windows\check_c_abi_contract_windows.py
python scripts\windows\check_cpp_api_contract.py
python scripts\windows\check_manual_c_examples_windows.py --require-compile
powershell -File scripts\windows\test_windows.ps1 -Asan
powershell -File scripts\windows\test_windows.ps1
python scripts\common\test_record.py status
```

最後の全件は、約 10 分のあいだ画面とマウスを使い、クリップボードを書き換える。画面をロックしない。`status` の `windows` と `windows-asan` が `OK` になれば、用意は終わり。

## 6. 終わりの確かめ

[MAINTAINING.md](../MAINTAINING.md) の 1 章の `JAVA_HOME` と `DEVELOPER_DIR`（Xcode 26.6）を設定してから流す。

```bash
scripts/common/test_scripts.sh                         # スクリプトの自己テスト
python3 scripts/common/test_record.py status           # 足りない全件のテストと、流すコマンド
```

`status` に出たコマンドを 1 つずつ流し、すべて `OK` になれば、環境は元どおりになっている。
