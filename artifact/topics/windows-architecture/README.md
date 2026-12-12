# Windows ライブラリの構成再編と C++ API / C ABI 分離

- 記録日: 2026-09-19
- 分類: 横断課題（アーキテクチャ）。機能追加ではない
- 対象: `windows/WindowsLibrary`、`windows/UnityWindowsPlugin`（`windows/WindowsLibraryCApi` に置き換える）、`windows/WindowsLibraryTest`、`windows/WindowsLibraryExample`、`scripts/windows/build_windows_library_dll.ps1`、NuGet パッケージ `NativeToolkit`
- チケット: 未採番
- 関連: `artifact/topics/migration/README.md` の `windows-toolchain-migration`（重複あり。未決事項 D-1）

## 1. 何が問題か

### 1.1 Windows だけライブラリとプラグインの役割が逆になっている

| OS | ライブラリ本体 | Unity プラグイン |
|---|---|---|
| Android | `android_library`: Kotlin の API | `unity_android_plugin`: C ABI / JNI ブリッジ |
| iOS | `IosLibrary`: Swift の API | `UnityIosPlugin`: C ABI ブリッジ |
| macOS | `MacLibrary`: Swift の API | `UnityMacPlugin`: C ABI ブリッジ |
| **Windows** | **`WindowsLibrary`: C ABI（47 関数）** | **`UnityWindowsPlugin`: MFC の雛形だけで中身が無い** |

Windows だけ、ライブラリ本体がブリッジの役を担い、ブリッジ側が空になっている。

### 1.2 内部の C++ クラスが C ABI の形をしている

`WindowsClipboardManagerInternal.h` の `ClipboardManager` はクラスだが、シグネチャは C ABI と同じ形をしている。

```cpp
DWORD    PastePlainText(wchar_t* buffer, DWORD bufferSize, DWORD* pError);
uint32_t GetClipboardHistory(ClipboardRequestCallback cb, DWORD* pError);  // 結果は JSON 文字列
```

C++ の層が無いのではなく、C++ の層が C ABI の都合に合わせて作られている。

### 1.3 ソースが 1 つのフォルダに並んでいる

`windows/WindowsLibrary` 直下に 37 ファイルが並び、そのうち Clipboard だけで 18 ファイルある。他の 3 OS は `<Feature>/{Application,Data,Domain}` に分けている。

### 1.4 使っていない MFC と COM の雛形が残っている

| 項目 | 状態 |
|---|---|
| `UseOfMfc` | WindowsLibrary: Static ×2 / Dynamic ×2、UnityWindowsPlugin: Static ×4、WindowsLibraryTest: Dynamic ×2 |
| `CWinApp` | `WindowsLibrary.h` / `WindowsLibrary.cpp` の雛形 |
| MFC の実使用 | `WindowsDialogManager.cpp` の `CDialogEx m_dialogEx` だけ。生成されるだけで使われていない（`IDD_DIALOG` リソースも同様） |
| COM | `.idl` と、`.def` の `DllCanUnloadNow` / `DllGetClassObject` / `DllRegisterServer` / `DllUnregisterServer` |

Dialog は Win32 の common dialog、Clipboard は Win32 + WinRT、Notification は Windows App SDK で実装されており、MFC も COM も機能には使われていない。

### 1.5 関数の公開方法が 2 種類ある

公開している 47 関数（Dialog 6 / Notification 14 / Clipboard 27）のうち、39 関数は `.def` に書かれている。残りの 8 関数は `.def` に無く、`__declspec(dllexport)` だけで公開されている。

- Dialog の 6 関数すべて
- `initWinAppSdk`
- `openNotificationSettings`

### 1.6 NuGet パッケージに Clipboard のヘッダーが入っていない

`scripts/windows/build_windows_library_dll.ps1` の `Headers` に書かれているのは `common.h`、`WindowsDialogManager.h`、`WindowsNotificationManager.h` の 3 つだけで、`WindowsClipboardManager.h` が無い。そのため NuGet 経由では Clipboard を使えない。

### 1.7 構成によって C++ 標準が違う

`WindowsLibrary.vcxproj` の `LanguageStandard` は `stdcpp17` が 4 構成、`stdcpp20` が 1 構成。

## 2. なぜ今やるか

- **Windows の share が未実装**（他の 3 OS は実装済み）。今の構成のまま share を追加すると、追加した分も含めて後で書き直すことになる。share の前にやれば、share は最初から新しい構成で 1 回書けば済む
- 今の規模は、ライブラリ 8,349 行（Clipboard 4,665 / Notification 1,592 / Dialog 844）、公開関数 47 個、サンプル 3 画面で 2,545 行。機能が増えるほど、移す作業も増える
- C ABI を配っている NuGet パッケージを作り変える破壊的変更になる。利用者が少ない今がいちばん影響が小さい

## 3. 目標の構成

```
windows/
  WindowsLibrary/                           # WindowsLibrary.vcxproj: C++ API（公開・静的ライブラリ）
    include/NativeToolkit/                  # NuGet に入れる公開ヘッダー
      Clipboard.h  Notification.h  Dialog.h  Error.h  Types.h
    src/
      Clipboard/{Application,Data,Domain}/  # 他の 3 OS と同じ分け方
      Notification/{Application,Data,Domain}/
      Dialog/{Application,Data,Domain}/
      Common/
  WindowsLibraryCApi/                       # 汎用の C ABI（公開・DLL）
    include/NativeToolkitC/                 # C ABI の公開ヘッダー
      Clipboard.h  Notification.h  Dialog.h
    src/
      Clipboard/  Notification/  Dialog/    # C++ API を呼び出して型を変換するだけ
    WindowsLibraryCApi.def                  # 公開する関数をここに書く
  WindowsLibraryTest/                       # C++ API の単体テスト
  WindowsLibraryCApiTest/                   # C ABI の単体テスト
```

ここへ至る道筋は段階 3 と段階 5 に分かれる。段階 3 で `WindowsLibraryCore`（静的）と `WindowsLibrary`（今の C ABI の DLL）に分け、段階 5 で後者を `WindowsLibraryCApi` に改名して中身を新しい C ABI に置き換える（5 章）。

C++ API のフォルダは `WindowsLibrary/` のまま `WindowsLibraryCore/` に改名しない（C ABI の設計書の E-11）。フォルダはソリューション `WindowsLibrary.sln` とビルドの出力先も兼ねており、改名すると参照の付け替えが広がるのに、得られるのは名前の一致だけだからである。

プロジェクトと成果物は 2026-09-23 に `WindowsLibraryCore` から **`WindowsLibrary` に戻した**（利用者の決定。段階 6 の結果 5 章）。段階 3 で `Core` を付けたのは、当時まだ 1.x の C ABI の `WindowsLibrary.vcxproj` が同じフォルダーにあったからで、その理由は段階 5 の T-12 で消えている。今はフォルダー・プロジェクト・`.lib`・`.props` がすべて `WindowsLibrary` で、C ABI 側が `WindowsLibraryCApi` である。

依存の向きは `WindowsLibraryCApi` → `WindowsLibrary`。機能の実装は `WindowsLibrary` にだけ置き、`WindowsLibraryCApi` は型の変換（`std::wstring` とバッファ、構造体とデータ受け渡し形式、`std::function` と関数ポインタ）だけを受け持つ。

- ネイティブの利用者（`WindowsLibraryExample` など C++ / WinRT のアプリ）は C++ API を使う。静的ライブラリなので、利用者のビルド構成（Debug / Release、`/MD` / `/MT`）に合わせた `.lib` を配る（D-3）
- C ABI の利用者（C#、Rust、Python など）は `WindowsLibraryCApi` を使う。Unity もその 1 つで、Unity 側の確認は別リポジトリ `unity-native-plugin` で行う

### 3.1 名前を Unity から変える理由

他の 3 OS のプラグイン（`unity_android_plugin` / `UnityIosPlugin` / `UnityMacPlugin`）も、コードは Unity に依存していない（`UnitySendMessage` などの Unity 固有 API の使用は 0 件）。それでも名前を残すのは、既に配布していて、変えると `unity-native-plugin` への破壊的変更になるからである。

（2026-11-22 の追記: その後、`unity_android_plugin` は Android 2.0.0（製品 1.13.0）で、`UnityIosPlugin` は iOS 2.0.0（製品 1.14.0）で削除し、それぞれ汎用の C ABI（`android_library_capi`、`IosLibraryCApi`）に置き換えた（`artifact/topics/android-c-abi/`、`artifact/topics/ios-c-abi/`）。名前を残しているのは `UnityMacPlugin` だけ。2026-12-06 の追記: `UnityMacPlugin` も macOS 2.0.0（製品 1.15.0）で削除し、`MacLibraryCApi` に置き換えた（`artifact/topics/macos-c-abi/`）。Unity の名前のプラグインは残っていない）

Windows だけ名前を変えるのは、次の 2 つが理由である。

- `UnityWindowsPlugin` は一度も配布していない（ビルドスクリプトで `Packable = $false`、`dist/` に成果物が無い）。名前を変えても外部に影響しない
- Windows の C ABI は Unity 専用ではなく、汎用の C ABI として設計する

| 項目 | 変更前 | 変更後 |
|---|---|---|
| プロジェクト | `UnityWindowsPlugin` | `WindowsLibraryCApi` |
| 配布物の接頭辞 | `unity-windows-native-toolkit` | `windows-native-toolkit-capi` |

`UnityWindowsPlugin` の中身は MFC の雛形だけなので、名前を変えるのではなく、`WindowsLibraryCApi` を新しく作って `UnityWindowsPlugin` を削除する。

ただし、**今の C ABI 自体は既に配布済みである**。`WindowsLibrary` の DLL は `dist/<リリース版>/windows/windows-native-toolkit-<DLL の版>.dll` として配っており（例: `dist/1.11.0/windows/windows-native-toolkit-1.2.0.dll`）、`unity-native-plugin` はこの DLL を `unity-windows-native-toolkit.dll` という名前で同梱し、今の C ABI を P/Invoke している。したがって D-6 〜 D-10 の C ABI の変更は `unity-native-plugin` にとって破壊的変更になる（D-4）。空だったのは `UnityWindowsPlugin` プロジェクトであって、Unity 向けの配布物ではない。

> `unity-native-plugin` 側の同梱の事実は、別リポジトリを 2026-09-19 に調べて分かったもので、このリポジトリのファイルだけでは確かめられない。

## 4. C++ API の方針

| 今の C ABI | C++ API |
|---|---|
| 出力引数 `DWORD* pError` | 自前の `Result<T>`（D-2）。`std::expected<T, Error>` と同じ使い方にし、C++23 が正式になったら置き換えられるようにする |
| `#define CLIPBOARD_ERROR_*` | `enum class ClipboardError : uint32_t` |
| `wchar_t* buffer, DWORD bufferSize` | `std::wstring` を返す |
| 履歴などを JSON 文字列で返す | `std::vector<ClipboardHistoryItem>` などの構造体 |
| 関数ポインタのコールバック | `std::function<void(...)>` |
| `init` / `uninit` / `canDestroy` を手で呼ぶ | RAII のオブジェクト |

```cpp
namespace NativeToolkit::Clipboard {

class Session {
public:
    static std::expected<Session, Error> Create(HWND owner);
    ~Session();

    std::expected<void, Error>         CopyPlainText(std::wstring_view text, WriteOptions = {});
    std::expected<std::wstring, Error> PastePlainText();
    std::future<std::expected<std::vector<HistoryItem>, Error>> GetHistory();

    void OnClipboardChanged(std::function<void()> handler);
};

}
```

> 上のコードは企画時の素描である。**確定した形は段階 3 の設計書**（`designs/2026-09-20-windows-architecture-cpp-api-design.md`）にあり、次の点が違う。`std::expected` ではなく自前の `Result<T, E>` を使う（D-2。差し替えは機械的には済まない）。`Session::Create` は `SessionOptions` を受け取り、配送用ウィンドウはライブラリが作るのでホストの `HWND` は受け取らない。履歴は `std::future` ではなくコールバックで返す（完了がオーナー UI スレッドに限られる契約を `std::future` では表せないため）。

C ABI でのデータの受け渡し形式は D-6 〜 D-10 で決める。どの形式にしても変換は C ABI 側が受け持ち、C++ API には持ち込まない。

## 5. 段階

1 段階 = 1 ブランチ = 1 PR。段階 0 で全機能の自動テストをそろえてから着手する。段階 1・2 は動作を変えないので、段階 3 以降のレビューを API の設計だけに絞れる。

| 段階 | 内容 | 動作の変更 | ブランチ | PR |
|---|---|---|---|---|
| 0a | スパイク: FlaUI でトーストとバッジを扱えるかを確かめ、computer use で補う項目を確定する（7.2）。**完了** | 無し | `feature/NTKIT-16` | - |
| 0b | `DialogPage.xaml` と `NotificationPage.xaml` に AutomationId を付ける（見た目も動作も変えない。例外として、Notification 画面に 5 秒後に予約するボタンを 1 つ足す）。**完了** | 無し | `feature/NTKIT-16` | - |
| 0c | Dialog と Notification の UI テストを追加する。FlaUI で扱えない項目は computer use の確認手順書にする。**完了** | 無し | `feature/NTKIT-16` | - |
| 0d | `scripts/windows/test_windows.ps1` を作る。**今のコードで全件通ることを確かめ、結果を記録する**。**完了** | 無し | `feature/NTKIT-16` | - |
| 1 | `WindowsLibrary` と `WindowsLibraryTest` から MFC / COM の雛形を消し、C++ 標準をそろえる。**完了**（C++20） | 無し | `feature/NTKIT-16` | - |
| 2 | ディレクトリを `src/<Feature>/{Application,Data,Domain}` に分ける。**完了**（ファイルの移動だけ。層が混ざったファイルは機能の直下に置き、段階 3 で分ける） | 無し | `feature/NTKIT-16` | - |
| 3 | C++ API を `include/NativeToolkit/` に作り、中身を C++ の形に書き直す。**成果物を `WindowsLibraryCore`（静的ライブラリ）と `WindowsLibrary`（C ABI の DLL）に分け**、C ABI をコアの上に載せ替える。C ABI の 52 関数とその動作は変えない。**完了**（`results/2026-09-21-windows-architecture-stage3-bridge-result.md`） | ライブラリに C++ API が増える。配布物の構成が変わる | `feature/NTKIT-16` | - |
| 4 | サンプルを C++ API に移行し、`WindowsLibraryCore` を参照するようにする。移行前と同じ UI テストが通ることを確かめる。**完了**（C ABI にしかない動作を確かめていた UI テスト 4 件は C++ API の動作に置き換えた。`results/2026-09-21-windows-architecture-stage4-result.md`） | 無し（サンプルが使う API だけが変わる） | `feature/NTKIT-16` | - |
| 5 | 段階 3 で分けた DLL を `WindowsLibraryCApi` に改名し、中身を新しい C ABI（D-6 〜 D-10）に置き換える。`UnityWindowsPlugin` を削除する。**完了**（`results/2026-09-23-windows-architecture-stage5-result.md`。CU-01 は合格） | C ABI が変わる（2.0.0。D-4） | `feature/NTKIT-16` | - |
| 6 | NuGet、マニュアル、Doxygen を新しい API に合わせる。**完了**（ドキュメントサイトの公開はリリース時。`results/2026-09-23-windows-architecture-stage6-result.md`） | - | `feature/NTKIT-16` | - |
| 7 | CI を作る（ユニットテストだけ。UI テストと computer use はローカルで実行する） | - | - | - |

サンプルの移行（段階 4）は、C ABI の置き換え（段階 5）より前に行う。逆にすると、段階 5 が終わった時点でサンプルがビルドできなくなる（C ABI のヘッダーを include しているため）。

**成果物の分割を段階 3 で行う理由**（2026-09-20 に段階 3 の設計とレビューで判明）: 今の `WindowsLibrary` は全構成が DLL で、C++ のメソッドは export されず `.def` にも無い。分割を段階 5 まで先送りすると、段階 4 でサンプルが C++ API にリンクできない。また `extern "C"` の関数が実装と同じ翻訳単位にあるため、静的ライブラリへそのまま入れると、参照されない関数（`.def` に無い Dialog の 6 個と `initWinAppSdk`）が DLL から消える。詳細は `designs/2026-09-20-windows-architecture-cpp-api-design.md` の 7.6。

### 5.1 設計書

この README は企画書の役割を持つ。実装に着手できる粒度の設計書は、公開 API を決める段階とテストの段階だけに書く。

| 段階 | 設計書 | 理由 |
|---|---|---|
| 0（テスト） | 書く（**作成済み**: `designs/2026-09-19-windows-architecture-ui-test-design.md`） | Dialog と Notification にどんな UI テストを書き、何を確かめるか。段階 0a の結果に基づく FlaUI と computer use の分担 |
| 1 MFC / COM の除去 | 書かない | 機械的な作業。この README の表と実装結果で足りる |
| 2 ディレクトリの再編 | 書かない | 同上 |
| 3 C++ API | 書く（**作成済み**: `designs/2026-09-20-windows-architecture-cpp-api-design.md`。別モデル 2 者のレビューを 2 ラウンド実施し、`reviews/` に記録） | 公開 API は長く残る約束になる |
| 4 サンプルの移行 | 書かない | 段階 3 の設計書に従って書き換えるだけ |
| 5 C ABI | 書く | 公開 API。D-6 〜 D-10 の決定を反映する |
| 6 ドキュメント / 7 CI | 書かない | この README の表で足りる |

各設計書に書くこと:

| 設計書 | 書くこと |
|---|---|
| UI テスト | 機能ごとのテストケースの一覧と、確かめる内容。FlaUI で扱う項目と computer use で扱う項目の分担。computer use の確認手順書の一覧 |
| C++ API | 47 関数それぞれの置き換え先。エラーの型、所有権、スレッドの約束。**既存の約束が新しい C++ API のどこで守られるかの対応表**。利用者の前提（ビルド・リンク・実行・呼び出し方） |
| C ABI | 公開する関数の一覧。D-6 〜 D-10 の決定の反映。メモリの確保と解放の決まり。**今の 52 関数と新しい関数の対応表**（下記）。**関数名の規則**、**3 つの受け渡し方式の使い分け**、**機能ごとのスレッドの前提**（下記） |

C ABI の設計書には、冒頭に次の 3 つを置く。D-6 〜 D-10 はどれも C ライブラリの定番の作法（ハンドルは SQLite / libgit2、バッファとサイズ問い合わせは Win32、`void* user_data` は libcurl / libuv、戻り値でのエラーは libgit2）に沿っているが、そのままでは利用者が迷う点が残るためである。

| 書くこと | 理由 |
|---|---|
| 関数名の規則（`ntk_<機能>_<動詞>` の形。D-6 の例に合わせる） | 今は例示だけで規則が決まっていない |
| 3 つの受け渡し方式の使い分け（バッファ + サイズ問い合わせ / 不透明ハンドル / `cbSize` 付き構造体） | 種類ごとに最適なものを選んだ結果、**利用者は 3 つの作法を覚えることになる**。どれをいつ使うかを明示する |
| 機能ごとのスレッドの前提 | Clipboard はオーナーが STA でメッセージポンプを回し、履歴はフォアグラウンドを要求する。**コンソールのスクリプトから履歴を使うような形は成立しない**。汎用の C ABI と謳う以上、この制約は目立つ場所に要る |

**段階 5 で `agent-rules/coding-rules/windows.md` を直す。** 今の `windows.md` は C ABI（`extern "C"` + JSON + `DWORD* pError`）と公開の singleton を前提に書かれており、段階 3 の間は C ABI が DLL ブリッジとして残るため正しいまま据え置いた。直す節と変更案は C++ API の設計書 5.2 にある（Bridge の置き場所、公開面の singleton、JSON を渡す原則）。**段階 5 の C ABI 設計書と同じ PR で反映する。**

C ABI の設計書には、**今の 52 関数と新しい関数の対応表**を含める。`unity-native-plugin` は別リポジトリなので、対応表がないと向こうでの P/Invoke の書き換えが手探りになる。段階 5 で変わるのは D-6 〜 D-10 のすべて（JSON の廃止、UTF-8 化、固定幅の型、`void* user_data` の追加、戻り値でのエラー返し）であり、**P/Invoke 層は実質すべて書き直しになる**。対応表はこちらが出し、書き換え自体は `unity-native-plugin` 側の作業とする。

C++ API の設計書にある「既存の約束の対応表」は、次の設計書から作る。C++ API に書き直しても、ここに書かれた約束（たとえば Clipboard の「コールバックは必ずオーナーの UI スレッドで、受け付けた要求 1 件につき 1 回だけ呼ぶ」）は守り続ける必要がある。対応表が無いと、書き直したときに約束が抜けても気づけない。

| 機能 | 約束が書かれている設計書 |
|---|---|
| Clipboard | `artifact/windows/clipboard/designs/2026-07-28-windows-clipboard-design-v2.md`（1,518 行） |
| Notification | `artifact/windows/notification/designs/2026-05-30-windows-notification-design-v3.md`（922 行） |
| Dialog | **無い**。約束はコードから読み取って書き起こす |

UI テストの設計書は、既存のサンプルアプリの設計書にある手動確認の観点を出発点にする（Clipboard: `2026-07-31-windows-clipboard-sample-app-design-v5.md`、Notification: `2026-05-31-windows-notification-sample-app-design-v2.md`）。Dialog にはサンプルアプリの設計書も無い。

#### 書く時期

全部を先に書かず、各段階の直前に書く。スパイクの結果や未決事項の決定が、設計書の中身を左右するため。

1. 段階 0a のスパイクを行う
2. UI テストの設計書を書き、段階 0b 〜 0d を進める
3. D-1 〜 D-3 を決め、C++ API の設計書を書き、段階 1 〜 4 を進める
4. D-4 〜 D-10 を決め、C ABI の設計書を書き、段階 5 以降を進める

#### 置き場所

```
artifact/topics/windows-architecture/
  README.md                                                  # 企画書の役割（この文書）
  designs/
    YYYY-MM-DD-windows-architecture-ui-test-design.md        # 段階 0
    YYYY-MM-DD-windows-architecture-cpp-api-design.md        # 段階 3
    YYYY-MM-DD-windows-architecture-c-abi-input-inventory.md # 今の C ABI が受け付ける入力の一覧
    YYYY-MM-DD-windows-architecture-c-abi-design.md          # 段階 5
  reviews/                                                   # 設計書のレビュー結果
  results/                                                   # 段階ごとの実装結果と、段階 6 の後に見つかったこと
    probes/                                                  # 確かめるのに使った素の Win32 の試験プログラム
```

`c-abi-input-inventory.md` は、今の C ABI が受け付ける入力（JSON のキー、`MB_*` / `OFN_*` の組み合わせ、バッファの規約）を実装から導出した一覧である。サンプルアプリが使っていない入力は UI テストでは守れないため、段階 3 と段階 5 で「動作を変えていない」ことを確かめる基準として使う。

公開 API の 2 本（C++ API と C ABI）は、後から変えると利用者全員に影響する。これまでの機能開発と同じく、別のモデルにレビューしてもらってから着手する。

### 5.2 段階 6 の後に見つかったこと（2026-09-26 〜 09-30）

段階 6 の後、`unity-native-plugin` からの報告と、リリース前の確認で次の 4 つが見つかった。どれも `feature/NTKIT-16` で対処済みで、2.0.0（dist 1.12.0）にだけ入る。出荷済みの 1.x には入れない。

| 日付 | 内容 | 対処 | 記録 |
|---|---|---|---|
| 2026-09-26 | クリップボードの履歴の復元が、`excludeFromHistory` で書いた内容を置き換えないのに成功を返す | 説明だけ（検出はしない） | `results/2026-09-26-windows-clipboard-history-restore-finding.md` |
| 2026-09-27 | パッケージ化しないアプリに、通知の活性化が一度も届いていなかった（`CustomActivator` を書いていなかった） | 修正 | `results/2026-09-27-windows-unpackaged-activation-finding.md` |
| 2026-09-30 | コールドスタートの通知の活性化が 2 回（空の 1 回と本物）届いていた | 修正（コマンドラインから読む経路を削除） | `results/2026-09-30-windows-cold-start-activation-finding.md` |
| 2026-09-30 | クリップボードの close の説明が実際と違った（`BUSY` はメッセージを処理しないと解けない。`WrongThread` 以外は再試行してよい） | 説明とマニュアルの修正 | `results/2026-09-30-windows-clipboard-close-busy-finding.md` |

パッケージ化しないアプリの通知は、このリポジトリのサンプル（MSIX）と UI テストでは通らない経路なので、2 つの活性化の不具合は素の Win32 の試験プログラムで確かめた。そのソースは `results/probes/` に置いた。

`dist/1.12.0/windows` が今のソースから作られたかは、`scripts/windows/check_windows_dist.py` で確かめられる（リリースの手順に組み込み済み）。

### 5.3 残っている作業（2026-10-03 時点）

**1.12.0 はリリース済み**（2026-10-03、Mac で実施）。

- タグ `1.12.0`（main の `dd327122`）。`feature/NTKIT-16` は PR #28 で develop に、develop は PR #29 で main にマージした
- `docs/1.12.0/` を公開し、`docs/latest/` は 1.12.0 になった（`29ecc14c`）。GitHub Release `1.12.0` も公開した（添付ファイルは無い。1.11.0 と同じく、成果物は `dist/` から配る）
- 出荷した `windows-native-toolkit-capi-2.0.0.dll` の MD5 は `41ac440bf583e7e209c98a034904e008` で、`unity-native-plugin` の Player テストを通した DLL と同じ（`results/2026-09-30-windows-cold-start-activation-finding.md` 6.1）。NuGet の `windows-native-toolkit-capi-2.0.0.nupkg` の MD5 は `f61b7aa714f7951fd486322b2552c9bf`
- `unity-native-plugin`（`unity-native-plugin-57`）に、タグと両方の MD5 を伝え、同梱している古い DLL を差し替えるよう頼んだ（2026-10-03）。流し直しは要らない
- `verify_manual.sh 1.12.0` の停止項目（macOS の通知の画像 30 枚の参照切れ）は、1.11.0 から引き継いだまま出荷した。`artifact/topics/manual-integrity/README.md` の課題として残る

残りは次の 4 つで、1 と 2 は上から順に行う。3 は時期を決めていない。4 は小さな作業で、次の Windows の作業か、1.13.0 のリリースのときに行う（2026-10-10 に記録）。（2026-12-08 の追記: 3 は決めて閉じた。残りは 1・2・4 の 3 つ）

1. パッケージ化しないアプリの通知の活性化を、自動テストにする。`results/probes/activationprobe` を土台に、warm（起動中）とコールドスタートの両方を FlaUI で押す。今は手で押して確かめるしかない
2. 段階 7（CI）。中身はスパイクから始まる: クリップボードと通知の単体テストが GitHub の Windows のランナー（ウィンドウステーション、Windows App SDK のランタイム、Server SKU）で通るか。CI には、ローカルのスクリプトでは不要な `nuget restore` を足す（`packages.config` を使い、`packages/` は Git の管理外のため）
3. 公開の入口を Manager にするかの検討（2026-10-05 に記録。android-c-abi の段階 1b の後）。**決定（2026-12-08、利用者の判断）: 案 A（今のまま）。** 入口は利用者が作って閉じる所有オブジェクトのままにし、singleton にも Manager の包みにもしない。名前は表すもので付け（プロセス全体のサービスは `Manager`、スレッドやウィンドウに縛られた接続は `Session`、状態の無い機能は関数）、ほかの OS とはそろえない。`Clipboard::Session` は改名しない。ルールは `agent-rules/coding-rules/windows.md`「公開の入口の形と名前」と `common.md`「機能の公開の入口」に書いた。
   - 決めた理由（長く運用する前提で比べた）: (1) ほかの OS の Manager は閉じなくてよい singleton で、Windows の入口は作ったスレッドで閉じる。同じ名前にすると閉じる約束を誤解させる。(2) 名前をそろえても C ABI の形（macOS はリスナーの付け外し、Windows は所有するハンドル）はそろわない。(3) 案 C の改名は書き出し名が変わるので Windows 3.0.0 になり、利用者（`unity-native-plugin` など）に中身の改善の無い移行を強いる。「次に壊す版で改名する」と先送りにすると、例外と宿題が長く残る。(4) `Notification::Manager` と `Clipboard::Session` の違いは、別のものに正確な名前が付いているだけで、名前の付け方としては一貫している。(5) C++ では `Manager` は曖昧な名前として好まれにくく、`Session` のほうが中身を表す
   - 見直す条件: OS をまたいで「入口は Manager」とそろえて見せたいという、利用者（Unity 側の文書や C# のラッパーなど）からの具体的な要望が出たとき
   - 以下は決める前の検討の記録（2026-10-05）: どの OS も機能ごとに公開の入口を 1 つ持ち、C ABI はその入口を呼ぶ（`agent-rules/coding-rules/common.md`「機能の公開の入口」）。iOS・macOS・Android の入口は機能ごとの Manager だが、Windows の入口は C++ API の `Clipboard::Session`・`Notification::Manager`・`Dialog` の関数で、形がそろっていない。**今のままにするか、Manager に変えるかを決める。** 案と、決めること:
     - 案 A: 今のまま（C++ API が入口）。1.12.0 でリリース済みの形を変えない
     - 案 B: C++ API の上に機能ごとの Manager の包みを足し、入口にする。今の口を消さずに足すので互換性は壊れない。ただし次の 3 つを決める必要がある
       - 誰が、どのスレッドで閉じるか: `Session` は作ったスレッドで `Close()` の成功が要る（デストラクタは放棄。C++ API の設計 S-4）。プロセスに 1 つの Manager が中で持つなら、閉じる時機とスレッドを決める口が要る
       - イベントを何人に渡すか: 今の `Session` は作るときに受け手を 1 つだけ受け取る。Manager にするなら複数の受け手へ配る仕組み（Android の `EventHub` に当たるもの）が要る
       - C ABI がどちらを呼ぶか: C++ API のままなら入口が機能ごとに 2 つになる。Manager を呼ぶなら、ハンドル（`ntk_clipboard_session` など）の意味が「所有するもの」から変わる
     - 案 C: C++ API の名前ごと変える。互換性が壊れるので、Windows の C++ API と C ABI を大きく変える版でだけ選べる。変えるなら、Clipboard の `Session` を、今の `Notification::Manager` と同じ「利用者が作って閉じる所有の `Manager`」にする形（名前と形をそろえる）が C++ の作法に合う
     - C++ の作法から見た比べ（2026-10-05）: 今の C++ のライブラリは、資源を持つものを所有するオブジェクト（RAII）に、状態の無い操作を関数にするのが普通で、今の C++ API はこの形。プロセスに 1 つの Manager（シングルトン）は、片付けの時機と順番（DLL の終わりにできることが限られる）、テストでの差し替え、見えない依存、スレッドの約束（作ったスレッドで閉じる）の点で好まれない。所有するオブジェクトの上にシングルトンを被せる案 B は、この作法と逆向きになる。一方、Windows のプラットフォームの API（`AppNotificationManager::Default()`、`ToastNotificationManager`、静的な `Clipboard`）では Manager の名前は見慣れたもので、名前だけなら利用者は戸惑わない
     - 決めるときの材料: C++ の利用者からの困りごと、`Session` の「閉じる」約束を `Manager` の名前で誤解させないか（所有の `Manager` にするなら誤解は小さい）、ほかの OS とそろえる利点の大きさ
4. API リファレンス（Doxygen）を C++ の API と C ABI に分ける。今は `windows/WindowsLibrary/Doxyfile` が両方のヘッダー（`include` と `../WindowsLibraryCApi/include`）を 1 つのリファレンスにしている。分ける理由:
   - 配る単位と合わせる: C++ の API と C ABI は別の NuGet パッケージで、利用者はどちらかを取る（段階 6 の F-2）
   - C の見せ方: 今の設定は C++ 向け（`OPTIMIZE_OUTPUT_FOR_C = NO`）なので、C ABI の構造体が「クラス」の一覧に並ぶ。C ABI だけなら `YES` にできる
   - 名前の重なり: どちらにも `Clipboard.h`、`Dialog.h` などがあり、検索と一覧で混ざる
   - OS をまたいでそろえる: Android は C ABI だけを Doxygen にした（`android/android_library_capi/Doxyfile`。Kotlin の API は Dokka。`android-c-abi` の段階 4）。今後の iOS / macOS の C ABI も同じ形にする（2026-11-22 の追記: iOS も C ABI だけを Doxygen にした。`ios/IosLibraryCApi/Doxyfile`、Swift の API は DocC。`ios-c-abi` の段階 4。`publish_docs.sh` は `docs/<版>/ios/IosLibraryCApi/` に写す。2026-12-06 の追記: macOS も C ABI だけを Doxygen にした。`mac/MacLibraryCApi/Doxyfile`、Swift の API は DocC。`docs/<版>/mac/MacLibraryCApi/` に写す。Windows を分ける作業はまだ残る）
   - 中身: Doxyfile を `WindowsLibrary`（C++ の API）と `WindowsLibraryCApi`（C ABI、`OPTIMIZE_OUTPUT_FOR_C = YES`）の 2 つにし、生成物と `publish_docs.sh` の写し先（`docs/<版>/windows/` の下）も分ける。C ABI の側は `CALL_GRAPH` と `CALLER_GRAPH` を `NO` にする（ヘッダーに宣言しか無いので、関数が自分を指すだけの図になる。Android の Doxyfile で確かめた）。インクルードの図は残す
   - 生成の環境: この Mac に `doxygen`（1.18.0）と Graphviz（16.1.0）を入れた（2026-10-10、Homebrew）。Windows の機械が無くても作れる
   - LaTeX の出力を止める（`GENERATE_LATEX = NO`）。`windows/WindowsLibrary/docs/latex`（160 ファイル、2.1 MB）をリポジトリから消し、6 章の表の「（html / latex）」も直す。LaTeX は PDF の手引き書を作る途中の材料だが、PDF は作っておらず、`publish_docs.sh` も HTML しか公開しない。利用者は HTML のリファレンス（`docs/<版>/` で手元でも読める）とヘッダーのコメントで足りる（利用者の判断。2026-10-10）。PDF が要る場面が出たら、リリースのときに作って添える形にし、途中の材料はリポジトリに入れない

## 6. 段階ごとに壊れる場所

| 場所 | 内容 | 影響する段階 |
|---|---|---|
| `WindowsLibraryTest.vcxproj` | `..\WindowsLibrary\*.cpp` を 8 ファイル直接指定している。`AdditionalIncludeDirectories` にも `..\WindowsLibrary` がある | 2 |
| `WindowsLibraryTest.vcxproj` | `UseOfMfc: Dynamic` | 1 |
| `WindowsLibrary.vcxproj.filters` | フォルダ定義をすべて書き直す | 2 |
| `WindowsLibraryExample` | 3 画面が `WindowsClipboardManager.h` などを直接 include している | 4 |
| `scripts/windows/build_windows_library_dll.ps1` | `Project` / `Def` / `Rc` / `Headers` のパス | 2・3・5 |
| `windows/WindowsLibrary/docs/` | リポジトリに入っている Doxygen の生成物（html / latex） | 2・3・6 |
| `UnityWindowsPlugin` という名前の参照 | `README.md` / `README.ja.md` / `README.ko.md`、`agent-rules/coding-rules/windows.md`、`scripts/windows/build_windows_library_dll.ps1`、`scripts/common/check_design_consistency.py`、`WindowsLibraryExample.sln`（リポジトリ内で 15 ファイル・91 か所） | 5 |

## 7. 検証方法

手動テストは行わない。各段階の終わりに、次の 3 つをすべて実行し、段階 0d で記録した結果と変わらないことを確かめる。

| 層 | 手段 | 守るもの | 実行 |
|---|---|---|---|
| ユニットテスト | `WindowsLibraryTest`（CppUnitTest） | ライブラリ内部の動作 | `scripts/windows/test_windows.ps1` |
| UI テスト | `WindowsLibraryExampleUITest`（MSTest + FlaUI） | サンプルアプリから見た動作 | `scripts/windows/test_windows.ps1` |
| 画面の確認 | computer use | FlaUI で扱えない項目だけ | Claude のデスクトップアプリから確認手順書を実行する |

### 7.1 UI テストを回帰テストの基準にする理由

`WindowsLibraryTest` は内部クラス（`ClipboardCore`、`ClipboardHistoryCoordinator`、`NotificationManager` など）の `.cpp` を直接コンパイルしてテストしている。段階 3 では内部クラスそのものを書き直すので、ユニットテストも一緒に書き直すことになる。書き直したテストが通っても、それは以前と同じ動作をする証明にはならない。

UI テストはサンプルアプリをボタン操作と表示で外から確かめるので、ライブラリの中身や、サンプルが呼ぶ API（C ABI か C++ API か）が変わっても同じテストをそのまま使える。**段階の前後で同じ UI テストが通ることを、動作が変わっていない根拠にする。**

段階 0 を始める前のテストの状態:

| 機能 | ユニットテスト | UI テスト | サンプル画面の AutomationId |
|---|---|---|---|
| Clipboard | 88 件 | 31 件 | 52 個 |
| Notification | 21 件 | 0 件 | 0 個 |
| Dialog | 0 件 | 0 件 | 0 個 |
| メニュー・起動 | - | 2 件 | 3 個 |

### 7.2 FlaUI と computer use の使い分け

基本は FlaUI で自動化する。**FlaUI で扱えないとスパイク（段階 0a）で確認できた項目だけ**を computer use で確かめる。

段階 0a の結果で、次のとおり確定した（詳細は `results/2026-09-19-windows-architecture-stage0a-spike-result.md`）。通知は、数秒で消えるバナーではなく、**通知センター（Win+N）から確かめる**のが基本になる。

| 項目 | 手段 | 確認すること |
|---|---|---|
| Dialog（`MessageBox`、ファイル・フォルダのダイアログ） | FlaUI | ダイアログを Win32 で見つけ、コントロール ID でボタンを押し、サンプルに表示された戻り値を確かめる。ダイアログを開くボタンはマウスクリックで押す（UI テストの設計書の 3.1、3.2） |
| Notification の API の戻り値とサンプルの表示 | FlaUI | 他の画面と同じ |
| 通知のタイトル・本文 | FlaUI | 通知センターで通知を見つけ、タイトルと本文を確かめる |
| 通知のボタン・入力欄・選択肢 → コールバック | FlaUI | 通知センターで通知を展開して操作し、サンプルに表示された `argsJson` を確かめる |
| 進捗 | FlaUI | 通知センターで進捗バーの値を確かめる |
| スケジュール通知 | FlaUI | 予約した時刻の後に、通知センターで確かめる |
| 有効期限 | FlaUI | `GetAllNotifications` で確かめる（通知センターは期限が過ぎても表示が残ることがある） |
| バナーの表示とボタン | FlaUI | 集中モード（応答不可）がオフのときだけ表示される。ボタンは表示アニメーションが終わってから押す |
| バッジ（数字） | FlaUI | タスクバーのアプリのボタンの子要素 `BadgeText` の値を確かめる |
| 画像の中身 | **computer use** | 画像の要素があることまでは FlaUI で分かるが、どの画像かは分からない |
| バッジのグリフの種類 | FlaUI | グリフはアイコン用フォントの文字として読め、alert は `U+EDAD`。当初は computer use としていたが、段階 0c で文字コードで確かめられると分かった（UI テストの設計書の U-7） |
| 音声 | **対象外** | UI Automation でも computer use でも確かめられない。音声の指定を正しく渡していることは、ライブラリのユニットテストで確かめる |

通知センターとバナーには他のアプリの通知も並ぶ。テストの記録もスクリーンショットも、サンプルアプリの通知だけに限る。

### 7.3 computer use を使うときの決まり

computer use は画面を AI が解釈して操作するので、FlaUI と違って結果が毎回同じになる保証が無い。次の決まりで、判定のぶれを抑える。

- **FlaUI で扱える項目には使わない**
- 確認する項目ごとに確認手順書を用意し、`windows/WindowsLibraryExampleUITest/ComputerUse/` に置く。手順書には、操作の手順、期待する結果、合格の条件を書く
- 判定があいまいな場合は失敗として扱う
- 確認した画面のスクリーンショットを、結果の証拠として残す
- このトピックの作業では、各段階の終わりに FlaUI の後で実行する（対象の項目が少ないので負担は小さい）
- computer use は Claude のデスクトップアプリから使う。VS Code のセッションからは使えない

### 7.4 実行環境

- UI テストと computer use は、画面を操作できる環境で、サンプルを MSIX で配置してから実行する。CI には入れない
- `scripts/windows/test_windows.ps1` の中身: `WindowsLibrary` と `WindowsLibraryTest` をビルドして `vstest.console.exe` で CppUnitTest を実行し（`agent-rules/workflows/implement-feature/workflow.md` の Windows の手順と同じ）、続けて `WindowsLibraryExampleUITest` を実行する

## 8. 未決事項

| ID | 決めること | 選択肢 | 推奨 |
|---|---|---|---|
| D-1 | `windows-toolchain-migration` との関係 | 統合する / 分ける | **決定（2026-09-20）: 統合**。段階 1 の C++ 標準の決定がそのまま移行作業になる。分けると、C++17 のまま API を設計して後でやり直すことになる。ツールセット・SDK の版・対応 OS は段階 3 の設計書で決める |
| D-2 | C++ 標準とエラーの返し方 | C++20 + 自前の `Result<T>` / C++23 + `std::expected` | **決定（2026-09-19）: C++20 + 自前の `Result<T>`**。今の MSVC（VS 17.14、14.44）では `std::expected` は `/std:c++23preview` でしか使えず、公開ヘッダーで使うと C++ API の利用者にもプレビューのオプションを強いる。`Result<T>` は `std::expected` と同じ使い方にする（段階 3 の設計書で決める） |
| D-3 | WindowsLibrary の配り方 | A: 静的ライブラリ + ヘッダー / B: DLL のまま、公開ヘッダーを C ABI の薄い C++ ラッパーにする | **決定（2026-09-20）: A**。C++ の型を DLL の境界で受け渡すと、別ヒープでの解放やイテレータのデバッグ水準の違いが**実行時に**壊れる。A ではこの不一致が `LNK2038` として**リンク時のエラーになる**（問題が消えるのではなく、検出が早くなる）。そのため構成ごとの `.lib` を配る必要があり、x64 の Debug / Release × `/MD` / `/MT` の 4 種を基本とする（`/MT` の可否は段階 3 のスパイクで確かめる）。配る `.lib` では `/GL` を使わない。DLL が要る利用者は C ABI を使う |
| D-4 | 破壊的変更の扱い | 2.0.0 で一度に切り替える / 1.x の間は C ABI も非推奨として残す | **決定（2026-09-20）: 2.0.0 で一度に切り替える**。D-6 〜 D-10 で C ABI は JSON・`wchar_t*`・`pError` をすべて捨てる全面刷新になるので、1.x に残すと実質 2 つの ABI を並行して保守し、両方に UI テストを維持することになる。今の DLL は `dist/1.11.0/` に残るので、既存の利用者はその版を使い続けられる。移行の手順はマニュアルに書く |
| D-5 | C ABI の公開方法 | `.def` だけにする / `__declspec(dllexport)` だけにする | `.def` だけにする。公開する関数が 1 か所で分かる |
| D-6 | C ABI でのデータの受け渡し形式 | 今の JSON 文字列のまま / C の構造体を公開する / 不透明なハンドルと取得関数 | **データの種類ごとに使い分ける**（下の表）。JSON はやめる |
| D-7 | C ABI の文字コード | UTF-16（`wchar_t*`。今の形） / UTF-8（`char*`） / 両方 | **UTF-8 を基本にする**。C# 向けに UTF-16 版を足すかは後で決める |
| D-8 | C ABI の公開ヘッダーで使う型 | Windows の型（`DWORD` / `BOOL` / `UINT` / `BYTE`。今の形） / `<stdint.h>` の固定幅の型 | **`<stdint.h>` の型だけを使い、`<windows.h>` を include しない** |
| D-9 | コールバックの文脈ポインタ | 今のまま / すべてのコールバックに `void* user_data` を付ける | **すべてに付ける** |
| D-10 | エラーの返し方 | 最後の引数 `DWORD* pError`（今の形） / 戻り値でエラーコードを返し、結果は出力引数で返す | **戻り値で返す**（libgit2 と同じ形） |

D-6 〜 D-10 は、全言語から使える汎用の C ABI にするための条件である。どれも段階 5 で `WindowsLibraryCApi` を新しく作るときに最初から決めておけば手間はかからない。後から変えると、すべての利用者にとって破壊的変更になる。

#### D-6: データの種類ごとの受け渡し方

| データ | 方式 | 手本 |
|---|---|---|
| 単純な文字列・バイト列 | 呼び出し側がバッファを用意し、必要なサイズを問い合わせてから取得する（今のまま） | Win32 |
| 一覧・複合データ（履歴、形式の一覧など） | 不透明なハンドルと取得関数、解放関数 | SQLite、libgit2 |
| 入力オプション | サイズ欄（`cbSize`）付きの構造体 | Win32 |

```c
ntk_clipboard_history* h;
ntk_clipboard_get_history(&h, &err);

size_t n = ntk_clipboard_history_count(h);
for (size_t i = 0; i < n; ++i) {
    const char* text = ntk_clipboard_history_item_text(h, i);  // h が生きている間だけ有効
    bool pinned = ntk_clipboard_history_item_is_pinned(h, i);
}
ntk_clipboard_history_free(h);
```

選んだ理由:

- 全言語で使われている C ライブラリ（SQLite、libcurl、libgit2）はどれもハンドル方式で、ほぼ全ての言語にバインディングがある
- 構造体をそのまま公開すると、項目を足しただけで ABI が壊れる。ハンドル方式なら内部に項目を足しても利用者に影響しない
- JSON は使う側が言語ごとにデータの形を定義し直す必要があり、間違いに実行時まで気づけない
- ハンドル方式は関数の数が増えるが、C# は ClangSharp、Rust は bindgen、Python は cffi、Go は cgo でヘッダーからバインディングを自動生成できる

短所: データの項目 1 つにつき取得関数が 1 つ必要になり、公開関数は今の 47 個から大きく増える。

#### D-7 〜 D-10: 今の公開ヘッダーの状態

| ID | 今の状態 |
|---|---|
| D-7 | 文字列はすべて `wchar_t*`（UTF-16）。JSON も `wchar_t*` で渡しているが、JSON は仕様上 UTF-8 でやり取りするものなので、JSON を残す場合でもずれている。libgit2 と libcurl は UTF-8 だけを扱い、SQLite は UTF-8 と UTF-16 の両方の関数を用意している |
| D-8 | `<windows.h>` を include しているのは `WindowsClipboardManager.h` だけ。`WindowsDialogManager.h` と `WindowsNotificationManager.h` は include せずに `DWORD` などを使っているので、先に `<windows.h>` を読み込まないとコンパイルできない。バインディングの自動生成ツールでは `windows.h` 全体を読み込むことになる |
| D-9 | コールバックの型は 6 つあり、文脈ポインタを持つのは `ClipboardRenderCallback` だけ。`ClipboardChangedCallback`、`ClipboardHistoryChangedCallback`、`ClipboardFlagChangedCallback`、`ClipboardRequestCallback`、`NotificationInvokedCallback` には無く、Rust のクロージャや C# のインスタンスメソッドなどをグローバル変数なしで渡せない |
| D-10 | すべての関数が最後の引数 `DWORD* pError` でエラーを返している |

決定済み:

| 決定 | 内容 |
|---|---|
| `WindowsLibrary` は C++ API にする | ネイティブの利用者向け |
| C ABI は `WindowsLibraryCApi` に移す | Unity 専用ではなく汎用の C ABI とする。名前を変える理由は 3.1 |

## 9. DoD

- [ ] D-1 〜 D-10 を決める
- [ ] チケットを割り当てる
- [x] 段階 0a のスパイクで、FlaUI と computer use の分担を確定する（`results/2026-09-19-windows-architecture-stage0a-spike-result.md`）
- [x] UI テストと C++ API の設計書を書いた（C ABI の設計書は段階 5 の前に書く）
- [x] C++ API の設計書が別のモデルのレビューを通っている（`reviews/` に 2 ラウンド分を記録。C ABI の設計書は段階 5）
- [x] Clipboard / Notification / Dialog のすべてに UI テストがある（`results/2026-09-19-windows-architecture-stage0c-result.md`）
- [x] 段階 0d で、今のコードで全件通ることを確かめ、結果を記録する（`results/2026-09-19-windows-architecture-stage0d-result.md`、`scripts/windows/baselines/test_windows.baseline.json`）
- [ ] 段階 1 〜 6 を終え、段階ごとに 3 つの層（ユニットテスト、UI テスト、computer use）の結果が記録と変わらないことを確認する
- [x] `WindowsLibrary` に MFC / COM への依存が無い（`results/2026-09-19-windows-architecture-stage1-result.md`）
- [x] `WindowsLibrary` の公開ヘッダーに C ABI（`extern "C"`）が無い（段階 5 T-12）
- [x] 47 関数すべてを `WindowsLibraryCApi` から公開している（47 操作を含む 105 関数。機械照合）
- [x] `UnityWindowsPlugin` がリポジトリに残っていない（プロジェクト、ソリューション、スクリプト、README、ルール）
- [x] NuGet パッケージに全機能の公開ヘッダーが入っている（`NativeToolkit` に C++ API の 6 つ、`NativeToolkit.CApi` に C ABI の 4 つ。段階 6）
- [x] `WindowsLibraryExample` が C++ API だけを使っている（段階 4）
- [ ] 段階 7 の CI が develop で動いている

## 10. 関連

- `artifact/topics/migration/README.md` §2・§7（Windows で決めること: C++ 標準、PlatformToolset、`WindowsTargetPlatformVersion`、サポートする OS）
- `agent-rules/coding-rules/windows.md`
- `artifact/topics/bridge-testing/README.md`（ブリッジ層のテストの穴。段階 5 で `WindowsLibraryCApi` のテストを作るときに参照する）
