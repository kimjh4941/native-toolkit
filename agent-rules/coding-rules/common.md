# 共通実装方針

このファイルはプラットフォーム横断の実装方針を定義する。  
ここに書かれた原則は Android / iOS / macOS / Windows の全実装に適用する。  
プラットフォーム固有の詳細は各ルールファイルを参照すること。

---

## ライブラリ本体の依存の範囲

ネイティブライブラリ本体（OS ごとの公開 API と C ABI）は、特定のアプリの枠組み・実行環境に依存しない。どのエンジン・言語・枠組みからでも同じ本体を使えることが、このライブラリの前提である。

| 区分 | 例 | 本体からの依存 |
|---|---|---|
| OS と、OS の提供元の標準のライブラリ | Win32 / WinRT、C++/WinRT、Windows App SDK、WebView2、androidx、Foundation / UIKit / AppKit | してよい |
| アプリの枠組み・実行環境 | Unity、Godot、Unreal、Flutter、React Native、.NET（.NET Framework を含む） | してはならない |

- 枠組みごとの対応（Unity の C#、Godot・Unreal のプラグイン、.NET のラッパーなど）は、本体の外の薄いラッパーにする。ラッパーは C ABI か本体の公開 API を呼ぶだけで、機能のロジックを持たない（持つのは型の変換、スレッドの受け渡し、枠組みへの組み込みだけ）
- 本体の公開 API は、特定の枠組みの都合を前提にしない。例: Android で前面の Activity を `FragmentActivity` に限らない（Unity の `UnityPlayerActivity` や Flutter の `FlutterActivity` は `FragmentActivity` ではない）
- OS の提供元のライブラリでも、利用者がランタイムを配る必要があるもの（Windows App SDK、WebView2）は、マニュアルの動作環境に書く
- 1.x にあった Unity 専用の Bridge（`unity_android_plugin`・`UnityIosPlugin`・`UnityMacPlugin`。名前に Manager を含む `Unity*Manager` も Bridge の層で、下の Manager 層とは別もの）はこの原則より前からあったもので（Android の C ABI の受け口 `capi.jni` の `ClipboardBridge` などは名前が似ているが別もので、2.0.0 の C ABI の一部）、OS ごとのライブラリの 2.0.0（製品の 1.13.0〜1.15.0。Windows は 1.12.0 から C ABI）で OS ごとの C ABI に置き換えて消した。経緯は `artifact/topics/{android,ios,macos}-c-abi/`。この規則は 2.0.0 の形だけを書き、Bridge を前提にした記述はしない

---

## Clean Architecture

### 層の定義と依存方向

```
Domain → Application → Data
                  ↓
            Presentation
                  ↓
              Manager
                  ↓
               C ABI
```

- **Domain**: 純粋モデル・エラー型（プラットフォーム依存なし、標準ライブラリのみ）
  - 例外: プラットフォーム UI（`UIKit` / `AppKit` 等）や system service object・delegate・platform API object に依存しない、`Sendable` な値型（`Data` / `Date` / `URL` / `UUID` / `TimeInterval` 等の Swift `Foundation` 値型、Kotlin/Java・C++ の対応する標準値型）は Domain で許容する。任意の system `Error`（`NSError` 等）は正規化せず Domain へ保持してはならない。新たにこの種の型を Domain の公開 API へ追加する場合は、値型・`Sendable`・UI 非依存であることを設計レビューで確認する
- **Application**: UseCase と Port（Repository protocol）。UseCase は 1 操作 1 クラスで `callAsFunction` / `invoke` を持つ
- **Data**: Repository 実装。Domain モデル → プラットフォーム型の変換を担う
- **Presentation**: Permission helper / UI 連携（プラットフォーム API 依存はここまで）
- **Manager**: Delegate 所有、UseCase 集約、公開 API（ネイティブの呼び出し元と C ABI 向け）
- **C ABI**: ネイティブ API と、ほかの言語・枠組み（Unity の C# など）の境界。OS ごとに実装する（下の「C ABI の受け口」）

### 層とモジュールの対応（必須）

**Manager 層までは必ずネイティブライブラリ側のモジュールに置く。C ABI のモジュールに置いてよいのは C ABI の受け口（型の変換、寿命、スレッドの受け渡し、検査）だけ。**

| 層 | 配置モジュール | 例 |
|---|---|---|
| Domain / Application / Data / Presentation / **Manager** | **ネイティブライブラリ** | `android/android_library`, `ios/IosLibrary`, `mac/MacLibrary`, `windows/WindowsLibrary` |
| C ABI | ネイティブライブラリの C ABI のモジュール（汎用。Unity もこれを P/Invoke で呼ぶ） | `android/android_library_capi`, `ios/IosLibraryCApi`, `mac/MacLibraryCApi`, `windows/WindowsLibraryCApi` |

**Manager の置き場所（全 OS 共通）:** Manager は機能のフォルダー・パッケージの直下に置き、層のフォルダー（Domain / Application / Data / Presentation）と並べる。Manager は Presentation の上の別の層なので、層のフォルダーの中（`Presentation/` など）にも、`Manager/` のような専用のフォルダーにも入れない。

| OS | 例 |
|---|---|
| iOS | `ios/IosLibrary/IosLibrary/Notification/IosNotificationManager.swift` |
| macOS | `mac/MacLibrary/MacLibrary/Notification/MacNotificationManager.swift` |
| Windows | `windows/WindowsLibrary/src/Notification/WindowsNotificationManager.cpp` |
| Android | `android/android_library/src/main/java/com/jonghyunkim/nativetoolkit/notification/AndroidNotificationManager.kt`（パッケージ `com.jonghyunkim.nativetoolkit.notification`） |

- Manager が使う部品（system Delegate・Listener の所有クラス、イベントの持ち主など）は、Presentation などプラットフォーム API 依存が許される層に置く
- ネイティブライブラリ側に Manager がまだ無い機能でも、C ABI のモジュールへ流さず、ネイティブライブラリの機能の直下に置く
- 直していない既存の例外: macOS の Clipboard（`mac/MacLibrary/MacLibrary/Clipboard/Manager/MacClipboardManager.swift`）。機能の直下へ移す作業が残っている（2026-10-04 に置き場所を決めたときの記録）。新しいコードでこの形をまねしない

**機能の公開の入口（全 OS 共通）:** 機能ごとに公開の入口を 1 つ持ち、C ABI と枠組みごとのラッパーはその入口だけを呼ぶ。Domain〜Presentation の型や内部のクラスを直接呼ばない（2026-10-05 に決めた）。

| OS | 入口 | 形 |
|---|---|---|
| iOS / macOS | `Ios*Manager` / `Mac*Manager`（`shared`） | プロセスに 1 つ |
| Android | `Android*Manager`（`getInstance`） | プロセスに 1 つ |
| Windows | C++ API（`NativeToolkit::<機能>`）。`windows.md` の「基本構造」と「公開の入口の形と名前」のとおり | 利用者が作って閉じる所有オブジェクト（`Clipboard::Session`・`Notification::Manager`）か関数（`Dialog`）。その下に内部の singleton の `Windows*Manager` を置く |

- 入口の形は、その OS の資源の寿命に合わせる
- Windows の入口は C++ API のままにする（2026-12-08 に決めた。`artifact/topics/windows-architecture/README.md` の 5.3 の 3）。Windows の資源（クリップボードのオーナーウィンドウ、通知の登録）は利用者が寿命を決めるので、singleton の Manager にも、Manager の包みにもしない。名前もほかの OS とそろえない。同じ `Manager` の名前で「閉じなくてよい singleton」と「作ったスレッドで閉じる所有オブジェクト」を並べると、閉じる約束を誤解させるため
- **OS をまたぐ共通の C ABI は作らない**（2026-12-08 に決めた）。C ABI は OS ごとに持ち、版も OS ごとに上げる。4 OS で同じに使える共通 API は、binding（Unity など）の側に、OS ごとの API を呼び分けるだけの薄い窓口として作る。理由: binding はどのみちエンジンの流儀に合わせた包みが要り、ネイティブの共通層で省けるのは呼び分けだけである。共通 ABI は 4 OS の版を縛り、一番小さい共通の意味に引っぱられる。ネイティブを直接使う人は 1 つの OS しか対象にしないので得をしない
  - 考え直す条件: binding が 3 つ以上になったとき、または窓口が呼び分けだけで済まなくなったとき（ある OS に無い動きを真似る、エラーの変換が大きくなる）
  - 詳細と、共通の仕様（操作の一覧、意味の約束、エラーの対応、共通のテスト）の置き場所: `unity-native-plugin` の `artifact/topics/cross-platform-api/README.md`

判定の自己チェック:

- そのクラスは C ABI を使わない呼び出し元（ネイティブのアプリ、サンプルアプリ、他のネイティブコード）から利用する必要があるか？
- 「はい」なら C ABI のモジュールに置いてはならない。

### 依存のルール

- 上位層が下位層に依存する（逆は禁止）
- Domain は他の層に依存しない
- Manager は UseCase 経由で Data 層にアクセスし、直接 Repository を呼ばない
- プラットフォーム固有の型（例: iOS の `UIKit` / `UserNotifications`、Android の `android.*`）を Domain / Application 層に持ち込まない

### Port（Repository protocol）の型制約

Port（Application 層の Repository protocol）はドメイン型のみを使用する。

**禁止:**
- プラットフォーム固有の型をメソッドの引数・戻り値に使用すること
  - 例: `UNNotificationRequest`, `UNNotification`, `UNNotificationSettings`, `UNNotificationCategory` など

**許容（例外）:**
- プラットフォームが提供する薄いビットマスク型で、ドメイン的な対応物を作るコストが見合わない場合
  - 例: `UNAuthorizationOptions`（Port の note として理由を明記すること）

**Data 層の責務:**
- すべてのプラットフォーム型 ↔ ドメイン型の変換は RepositoryImpl に集約する
- UseCase・QueryUseCase はドメイン型のみを扱う

```swift
// 良い例: Port はドメイン型のみ
func getScheduled(completion: (Result<[ScheduledNotification], NotificationDomainError>) -> Void)

// 悪い例: Port にプラットフォーム型が漏れる
func getPendingRequests(completion: (Result<[UNNotificationRequest], NotificationDomainError>) -> Void)
```

### Manager → UseCase → Repository の呼び出し経路

Manager は **必ず UseCase 経由で** Data 層にアクセスする。UseCase が存在しない操作を Manager から Repository に直接呼び出すことは禁止。

**理由:** Manager が Repository を直接呼ぶと、入力検証・エラー変換・ビジネスロジックがテスト不能なまま Manager 内に混在する。

**対処:** 対応する UseCase を作成してから Manager に組み込む。

```swift
// 良い例: UseCase を経由する
badgeUseCases.setBadgeCount(count) { result in ... }

// 悪い例: Repository を直接呼ぶ
repository.setBadgeCount(count) { result in ... }
```

### Manager の公開 API 方式

Manager の公開 API は、**システム API / UseCase の同期性 × スレッドアフィニティ**で決める。同期的に完結する処理を、API 形式を揃える目的だけで非同期化しない。

| 処理の性質 | スレッドアフィニティ要件なし | UI / Main thread 要件あり |
|---|---|---|
| 同期 | 同期 API | 呼び出し元を UI に限定するなら同期 API。任意スレッド対応なら UI へ配送し、callback 等で完了通知 |
| 非同期 | プラットフォーム標準の非同期 API。ただし C ABI のようにプラットフォーム標準の非同期戻り値を直接表現しない境界では、スレッドアフィニティ要件がない場合に限り、ワーカースレッドで待機して同期形式にしてよい（待機方法・タイムアウトは `windows.md` を参照） | UI で開始し、UI をブロックせずプラットフォーム標準の非同期 API で待機 |

- **callback 版**: 完了を callback で知らせる形。C の関数は completion で結果を返すので、C ABI の受け口が使う。callback には型付きの結果を渡す（Swift は `Result<T, DomainError>`、Kotlin は sealed の結果型か `Result<T>`、C++ は `Result<T>`）。成否の真偽値と文字列だけを渡す形（1.x の `(Bool, ..., String?) -> Void`）は新しく作らない
- **ネイティブ版**: C ABI を通らない呼び出し元向け。同期処理は通常の関数と型付きエラー、非同期処理は Swift の `async throws`、Kotlin の `suspend fun` + 例外など、処理の性質に合う形式で公開する。

**方針:**
- 既存の API は互換性のため維持する（既存 API を壊さない）。1.x から残る `(Bool, ..., String?)` の callback は、代わりの口があるものに非推奨の印を付けて残す。新しい呼び出し元（C ABI の受け口を含む）からは使わない。消すのは「版と非推奨」の決まりに従う
- C ABI が使う新しい口は、同期処理かつ呼び出しスレッド制約がない場合は同期形式でよい。スレッドアフィニティ要件がある非同期処理、または任意スレッドから UI へ配送する処理は callback 形式にする。スレッドアフィニティ要件がない非同期処理は上表の例外に従い、ワーカースレッドで待機して同期形式にしてもよい。
- ネイティブ版は UseCase の同期 / 非同期を維持して公開する薄いラッパーとし、Manager 内でロジックを重複させない。
- callback 版もネイティブ版も、エラーを型付き（Domain Error）のまま渡し、文字列にしない。エラー番号への変換は C ABI の受け口で行う（下の「エラー処理」）。
- サンプルアプリなど純粋ネイティブの呼び出し元は、ネイティブ版を優先して使う。

```swift
// iOS の例（macOS は anchor を取り、`async throws(ShareError)`）
// C ABI の受け口が使う（非同期完了または UI 配送が必要）
public func share(
    content: ShareContent,
    presenter: PresenterSelection,
    completion: @escaping @MainActor @Sendable (Result<ShareResult, ShareError>) -> Void
)

// ネイティブ呼び出し元向け（非同期 UseCase をそのまま公開）
@discardableResult
public func share(content: ShareContent, presenter: PresenterSelection = .firstActiveScene) async throws -> ShareResult

// ネイティブ呼び出し元向け（同期 UseCase をそのまま公開）
public func readText() throws -> String
```

### システム API に合わせた同期・非同期設計

Repository / UseCase / private helper の実行方式は、内部で呼び出すシステム API の実行方式に合わせる。

- 同期システム API は同期関数として扱い、不必要に `async` / callback で包まない
- callback / future / promise / `async` 形式のシステム API は、完了待ちを表現できる非同期関数として扱う
- listener / notification / stream 型 API は、開始・停止は同期操作、イベント配信は非同期イベントとして区別する
- 非同期 API では、完了スレッドまたは actor、exactly-once、キャンセル手段、タイムアウト、リソース所有権を明記する
- 重い同期処理を background executor へ移す場合は、「システム API は同期だが、呼び出し側には非同期処理として公開する」という設計判断と理由を明記する
- 将来の拡張だけを理由に、Repository / UseCase / private helper を一律 `async` にしない

Manager の公開 API 方式は、この内部実行方式とは分けて考える。各 OS ルールが callback 版とネイティブ非同期版の併設を要求する場合、同期 UseCase に対しても Manager は薄い `async` ラッパーを提供してよい。Manager の公開規約を理由に、下位層まで不必要に非同期化してはならない。

**例外（同期 control / factory API）**: 待機や結果の非同期到着を伴わず、呼び出しと同時に完結する control 操作（監視の開始・停止・キャンセル、真偽値の即時判定など）や factory 操作（UI コンポーネントの生成など）は、callback 版・ネイティブ非同期版を設けず同期形式のまま公開してよい。この例外は「即時完了する」操作に限り、待機・結果の非同期到着を伴う操作には適用しない（その場合は callback + ネイティブ非同期版の併設が必須）。

research / design では、全サブ機能について次を表で追跡する。

| 段階 | 必須内容 |
|---|---|
| Research | システム API、同期 / callback / async / stream の分類、完了方式、完了スレッド、キャンセル手段 |
| Design | System API → Repository → UseCase → Manager callback → Manager native → C ABI の受け口の各実行方式、actor / thread、変換理由 |

実装・レビューでは、この表とコードのシグネチャ、actor isolation、キャンセル・完了契約が一致していることを確認する。

### Delegate・Callback の所有権

- システム Delegate / Listener（例: iOS の `UNUserNotificationCenterDelegate`、Android の `ClipboardManager.OnPrimaryClipChangedListener`）は Manager 層の 1 クラスのみが所有する
- RepositoryImpl に Delegate を実装しない（SRP 違反）
- **C ABI の受け口にも Delegate を実装しない。所有クラスは必ずネイティブライブラリ側のモジュールに置く**（C ABI のモジュールに置くと native サンプルアプリなど別用途から利用できなくなるため）
- C ABI の受け口は自分で Delegate を登録せず、ネイティブライブラリ側の所有クラスへ委譲する
- Manager クラスが初期化メソッドで Delegate 登録を行う

**過去に発生した違反例（再発防止）:**

Android の Clipboard 変更監視で、system listener を所有する `ClipboardChangeMonitor` を `unity_android_plugin`（Unity Bridge 専用モジュール。2.0.0 で削除）に配置した。その結果、native サンプルアプリから監視機能を一切利用できず、サンプル側が Unity プラグインへ依存する設計になりかけた。`android_library` の `presentation/` へ移動し、Unity Bridge は委譲のみ行う形に修正した。

Delegate / Listener の配置を決めるときは、**「C ABI を使わない呼び出し元がこの機能を使えるか」を必ず確認する。**

---

## テスト（TDD）

### 基本方針

- 新機能は UseCase 単位でテストを書く
- テストは実装と同時に書く（後からまとめて書かない）
- Mock は実際の Port（protocol）を実装し、UseCase に DI する

### Mock 設計パターン

```swift
// shouldFail フラグで成功・失敗を切り替え
final class MockNotificationRepository: NotificationRepository {
    var shouldFail = false

    // per-method call counter
    var showCallCount = 0

    // stubbed 戻り値は外部から注入
    var stubbedScheduled: [NotificationContent] = []
}
```

- `shouldFail: Bool` フラグで happy path / failure path を切り替える
- per-method call counter（`xxxCallCount`）で呼び出し回数を検証する
- stubbed 戻り値は `stubbedXxx` プロパティで外部から注入できるようにする

### テストフレームワーク（例）

| プラットフォーム    | フレームワーク                      | 備考                   |
| ------------------- | ----------------------------------- | ---------------------- |
| iOS 18+ / macOS 15+ | Swift Testing (`@Test` / `#expect`) | XCTest は使わない（例外: XCUITest の UI テスト、C の関数を呼ぶ `ios/IosLibraryCApiTests` と `mac/MacLibraryCApiTests`・`mac/MacLibraryCApiHostlessTests`） |
| Android             | JUnit 4 / 5 + MockK                 | プロジェクト設定に従う |
| Windows             | xUnit / MSTest / NUnit              | プロジェクト設定に従う |

### UI 自動テスト

単体テストとは別枠で扱う。サンプルアプリを実際に操作して、計画ファイルの手動確認観点のうち**アプリ内で完結するもの**を自動化する。

| プラットフォーム | フレームワーク | テストコードの言語 |
| --- | --- | --- |
| iOS 18+ / macOS 15+ | XCUITest | Swift（製品コードと同じ） |
| Android | Espresso / UIAutomator | Kotlin（製品コードと同じ） |
| Windows | FlaUI + MSTest（詳細は `windows.md`） | C#（製品コードは C++） |

**原則: テストコードの言語が製品コードと異なる場合、その言語をテストプロジェクト内に限定し、製品コードへ持ち込まない。**

iOS / macOS / Android は製品コードと同じ言語の一次サポート UI テストフレームワークがあるため、そのまま従う。Windows は同等のものが C++ 側に存在しないため C# を使うが、適用範囲はテストプロジェクト内に閉じる。

自動化しないもの（理由を明記して手動確認観点として残す）:

- 他アプリ内部の UI 検証
- OS のシェル UI・システム設定
- 権限ダイアログの初回同意
- 実機依存の外部サービス連携・別デバイス連携

### 検査の書き方（必須）

**「実装が壊れているのに検査が通る」形を作らないこと。** レビューで最も繰り返し出る指摘であり、
macOS clipboard（NTKIT-15）では 4 ラウンド連続で出た。原因はいずれも**検査が自分で対象を
決めていた**ことである。次の 4 つを守る。

| 規則 | 破ったときに起きること |
|---|---|
| **実装の集合を主題にする検査は、両辺をソースから導出する。** 「全 OP が呼ばれている」「全ボタンが報告する」のような検査に適用する。**純粋関数に個別の入出力を与える単体テストは対象外**。そこでは期待値を手で書くのが正しい | 実装を変えると検査も一緒に変えることになり、ずれが検出できない |
| **空回り防止は、主題そのものの単位で持つ。** 「全体で N 件以上」ではなく「対象のファイル群で N 件以上」 | 無関係な対象が床を満たし、主題を全部消しても通る |
| **2 つの集合を対応づける（`zip` する）検査は、定義側・ヘルパー側を明示的に除き、件数の一致を検査する。** 「N 件以上」で済ませない | ずれた対応のまま静かに無意味になる（ずれた先はたいてい空で通る） |
| **部分一致には錨を打つ。** 識別子は境界ごと、ラベルは区切り文字ごと照合する | 名前に包含関係がある対（`snapshot` ⊂ `snapshotFiltered`）が互いに成立してしまう |

| **走査で書いた検査は、主題を推移的に閉じる。** 主題を返す computed property やヘルパーは主題そのものとして扱う。閉じられないなら、**走査ではなく構造で不可能にする**（値を 1 か所で捕捉して渡す、生成を 1 関数に集約する） | 間接参照を 1 つ足すだけで検査が黙る。**「何を探すか」だけ直して「どこを探すか」を直さないと、同じ形が別の検査で再発する** |

**そして、検査を足したら壊して確認する。** 通ることの確認では足りない。**壊す対象は実装とは
限らない。** 判定規則そのものが対象なら、規則を純関数に切り出して直接壊す。「実装を壊す形で
mutant を作れない」は、変異検査を省く理由にならない。

**変異は「前回の指摘の再導入」だけにしない。** 指摘された形を戻すだけでは、指摘されていない
形の穴は見つからない。**契約は保ったまま実装の形だけを変える**変異（間接参照を 1 つ挟む、
名前を変える、順序を入れ替える）を作る。

### コンパイラと lint の警告

- Android・iOS・macOS のライブラリ（本体と C ABI）は、警告が 1 つでもあると組めない（Xcode のターゲットの `SWIFT_TREAT_WARNINGS_AS_ERRORS`・`GCC_TREAT_WARNINGS_AS_ERRORS`、Gradle の `allWarningsAsErrors`、CMake の `-Werror`）。Android の lint は `scripts/android/test_android.sh` が流し、指摘があれば止まる。設定が消えていないことは `scripts/common/tests/test_warning_settings.py` が見る。モジュールを足したら、同じ設定とこのテストの表に足す
- 警告は直す。直せないときは、その場所だけを、理由のコメントと一緒に許す（Kotlin は `@Suppress`・`@SuppressLint`）。ファイル全体や設定で種類ごと許さない
  - 例外は、lint の「新しい版がある」の 3 種類（`AndroidGradlePluginVersion`・`GradleDependency`・`NewerVersionAvailable`）。コードを変えなくても日がたつと出るため、設定で外している。版の更新は年に 1 回まとめて見る
- 新しい Xcode・Kotlin・AGP に上げて警告が増えたら、上げる作業の中で直す
- Windows は、テストとサンプルアプリも含めたすべてのプロジェクトが、警告が 1 つでもあると組めない。C++ のプロジェクトは `windows/Warnings.props`（`/W4`・`/WX`）を取り込み、プロジェクトの側で上書きしない。外のヘッダーは `<>` で取り込むと外部の扱い（`/external:W0`）になるので、自分のヘッダーは `""` で取り込む。許すときは `#pragma warning(suppress : 番号)` を、理由と一緒にその行に書く。C# は `TreatWarningsAsErrors`
- detekt・SwiftLint・clang-tidy などは入れない（2026-12-28 に決めた。道具と規則の更新が OS ごとに増え、主な誤りはコンパイラと lint で見つかるため）

### 待ちと、でたらめな入力

- **起きることは、条件で待つ。**固定の時間を待たない。上限は、混んだ機械でも足りる長さにする（通るときは延びない）。条件が見えないときは、目印（ログの 1 行、後から登録した受け手など）を自分で置いて、それを待つ
- 固定の待ちを使ってよいのは、**OS が何もしないことを見るとき**だけ。コードにその理由を書く。相手が偽物（fake）なら、遅れた答えをテストから届けて、その後の回数を見る
- C ABI の入力（UTF-8、`struct_size`、配列）と、保存したファイル・JSON を読むコードは、種を固定した乱数で崩した入力でも試す（`BrokenInput` で始まる名前のテスト）。答え合わせは、OS の変換か、規則をテストの中に書き直したものと比べる。呼ぶ側の約束（終端、宣言した大きさの確保）は破らない

### カバレッジ

- `test_ios.sh`・`test_android.sh`・`test_mac.sh` の `--coverage` で、1 度も通らない関数の一覧が出る。**任意の検査**で、合格の線は無く、テストの記録も残らない。機能を足した後に、公開の入口とエラーの道の漏れを探すために使う

### テストの確認タイミング

- コードを修正・追加した後は、**必ず既存のテストコードを確認する**
  - 修正内容によって既存テストが壊れていないか確認する
  - 新機能・新フィールドに対してテストが不足していれば追加する
- テスト確認後、対象スキームのテストを実行してすべて passed であることを確認する

---

## エラー処理

- エラー型は Domain 層に定義する
- Repository 実装がシステムエラーをドメインエラーに変換する
- Manager はドメインエラーを型付きのまま公開する（Swift の `throws`・`Result<T, DomainError>`、Kotlin の例外・sealed の結果型・`Result<T>`、C++ の `Result<T>`）。文字列に変えない
- C ABI の受け口が、ドメインエラーを機能ごとのエラー番号（`NTK_<機能>_ERROR_*`）に変える。OS に無いエラーは返さないだけで、番号は変えない
  - 番号は 4 つの OS とも共通の表 `scripts/common/c_abi_error_numbers.json` に従い、照合器（`check_c_abi_contract_<os>.py`。macOS は `scripts/mac/` で iOS の照合器の仕組みを使う）が照らす。`Android.h` にだけある値は表に入れない
  - Windows では、C ABI、C++ の enum（`NativeToolkit/Error.h`）、内部の定数（`ClipboardCodes.h`・`NotificationCodes.h`）を同じ番号にする。受け口が `static_cast` で渡すので、1 つだけ変えると番号を取り違える

```
システムエラー → RepositoryImpl → DomainError → Manager（型付き）→ C ABI の受け口 → NTK_<機能>_ERROR_*
                                                    └→ ネイティブの呼び出し元（型付きのまま）
```

---

## ログに出さない値

どの OS でも、ライブラリのログには次の値を出さない。長さ・有無・件数・種類だけを出す。書き方と、OS だけの値は、各ルールファイルの「秘密の値を伏せる」に書く。

| 機能 | 出さない値 |
|---|---|
| Clipboard | 本文（テキスト、HTML、URI、画像の中身） |
| Dialog | 入力した値（テキスト、ユーザー名、パスワード） |
| 通知 | 文言（タイトル、本文、スタイルやボタンの文言）、返信、`data`（userInfo）の値。キーは出してよい |
| Share | テキスト、URL、件名、題、ファイルの名前とパス |

- 出してよい値: 関数名、長さ、件数、識別子（通知・チャンネル・category・アクションの id）、種類、列挙、真偽値、エラーの種類
- エラーの文が値を含むとき（読めなかった中身を写す例外など）は、エラーの種類だけを出す。利用者のコード（callback、listener、ContentProvider など）が投げた例外の文も同じ
- 新しい機能を足すときは、利用者の入力や中身を持つ値をこの表に足す

---

## C ABI の受け口

Unity などの枠組みと、ほかの言語は、OS ごとの汎用の C ABI を呼ぶ（Unity は P/Invoke）。

- 受け口は薄く保つ。機能の公開の入口（上の「機能の公開の入口」）を呼ぶだけで、機能のロジックを持たない。受け持つのは型の変換、寿命（ハンドルと release）、スレッドの受け渡し、検査、エラー番号への変換だけ
- 置き方は OS ごとのルールに従う: `android.md` のモジュール配置（`capi.jni`）、`ios.md`・`mac.md` の「C ABI の置き方」（`@c @implementation`）、`windows.md` の「C ABI の配置」（`.def`）
- C ABI は OS ごとに持ち、版も OS ごとに上げる（OS をまたぐ共通の C ABI は作らない。上の「機能の公開の入口」）

### 名前の付け方

新しい宣言に当てる。今ある名前は、下の形と違っていても変えない（名前を変えると破壊的変更になり、利用者が得るものが無い）。

- 形は `ntk_<機能>_<動詞>[_<対象>][_async]`（例: `ntk_clipboard_copy_text`）。機能の名前はヘッダーの名前と同じ。機能に属さないものは `ntk_` の後にそのまま続ける（`ntk_string_free`）
- その OS だけの考え方に関わるもの（Activity、ウィンドウなど）で、どの機能にも属さないものは `ntk_<os>_`（`ntk_android_init`）。機能の関数の名前に OS の名前は入れない
- 完了を callback で 1 回知らせる関数は `_async` で終える。完了を取らない関数には付けない。受け手の登録は `ntk_<機能>_add_<出来事>_listener`（登録の成否も callback で知らせるなら `_async` を付ける）、解除は `ntk_<機能>_listener_remove`
- ハンドルそのものを操作する・読む関数は `ntk_<機能>_<ハンドル>_<すること>`（`ntk_notification_content_set_body`）。機能の操作がハンドルを入口として受けるだけなら、名前に入れない（Windows の `ntk_clipboard_copy_text` の `session`）。どちらもハンドルを最初の引数にする。作るのは `_create`、放すのは `_free`。使い終わりを知らせる必要があるものだけ、別に `_close` を持つ
- OS に聞くものは `get_`・`has_`・`is_` を付ける（`ntk_clipboard_get_snapshot_async`）。手元のハンドルから読むだけのものは `get_` を付けず、欄の名前にする（`ntk_dialog_result_text`）。並びは `_count` と `_at` の組にする
- 引数の順は、ハンドル、入力、`callback`、`user_data`、`release`、出力。出力は `out_` で始め、最後に置く
- 型は、コールバックが `_fn`、エラーが `ntk_<機能>_error`、定数が `NTK_<機能>_`

**OS をまたぐとき:** 関数を足す前に、同じ名前がほかの OS のヘッダーに無いかを見る。

| ほかの OS に | 付ける名前 |
|---|---|
| 同じ意味の関数がある | 同じ名前にする。戻り値の型、定数の値、引数もそろえる。その OS に要るもの（Windows の `session` など）が違うときだけ、引数を変えてよい。違いと理由を設計書に書く |
| 同じ名前で、意味の違う関数がある | 別の名前にする（例: macOS の検出の取り消しは、iOS の `ntk_clipboard_cancel_load` と意味が違うので `ntk_clipboard_cancel_detection`） |

**機械の検査:** `python3 scripts/common/check_c_names.py` が、名前の頭、`_async`、引数の順、`_fn` と `_error`、ほかの OS にある同じ名前の戻り値・引数・定数の値を見る。公開の C ヘッダーを変えたら流す。引数を OS で変えたときは、理由をこのスクリプトの `OTHER_PARAMETERS` にも書く。callback が完了の知らせでない関数（1 件ごとに呼ぶなど）は `NOT_ASYNC` に書く。ほかの表は、決まりより前の名前だけで、足さない。同じ名前が同じ意味か、`get_`・`has_`・`is_` の付け方は見えないので、人が見る。

引数が違ってよいのは、C ABI を OS ごとに持ち、ヘッダーも OS ごとに読むため。同じ名前で引数が違う関数は既にある（例: `ntk_notification_content_create`）。C# などの binding は、関数の宣言を OS ごとに持つ。

### 機能を足すときに C ABI で要るもの

機能は C ABI まで含めて 1 つとして設計・実装する。ネイティブ API だけを足して C ABI を後回しにしない（C ABI の利用者に届かない機能になる）。

- 公開ヘッダー（`include/NativeToolkitC/<機能>.h`）の宣言と、宣言ごとの Doxygen のコメント（ASCII だけ。書き方は OS ごとのルール）
- 関数の約束はヘッダーの冒頭の規則に従う。completion を取る関数は、`NONE` が「受け付けた」の意味で（成功ではない）、受け付けたら callback はちょうど 1 回来る。`NONE` 以外は拒否で、callback は来ず、release（NULL でなければ）は呼び出しの中で済んでいる。結果の値は error が `NONE` のときだけ NULL でない
- エラー番号: 先に共通の表 `scripts/common/c_abi_error_numbers.json` に足す（その機能の最後の番号の次。`Android.h` の値は足さない。上の「エラー処理」）
- OS ごとの公開の仕組み:
  - Windows: `.def` に足す（`windows.md` の「C ABI の配置」）
  - Android: `capi.jni` の受け口、C の関数（`android_library_capi/src/main/cpp/src/<機能>/`）、`Common/Classes.cpp` の `ClassSpec` への登録、`CMakeLists.txt` の sources。Gradle のプロジェクト名は `:ntk`（`android/settings.gradle.kts`）
  - iOS・macOS: `@c @implementation` の入口、`module.modulemap` の `header`、Xcode のプロジェクトで公開ヘッダー（Public）にする。`.exp` は `_ntk_*` のワイルドカードなので足すものは無い
- 照合器: `scripts/<os>/check_c_abi_contract_<os>.py` を通す（ここの `<os>` は `android`・`ios`・`mac`・`windows`。artifact の `macos` とは違う）。新しいヘッダーは、置けば読まれる（一覧への登録は要らない）
  - 照らすのは、ヘッダーと、それを実装・写すコード、C ABI のテスト。公開の関数は、C ABI のテストのどこかで必ず使う（名前が出てこない関数があると落ちる。十分に確かめているかは人が見る）
  - エラーの enum を足したら、写す元の enum との対応を足す（書き忘れると落ちる）: iOS は `check_c_abi_contract_ios.py`、macOS は `check_c_abi_contract_mac.py` の `ERRORS`、Windows は `check_c_abi_contract_windows.py` の `MIRRORS` と `check_cpp_api_contract.py` の `ERROR_SOURCES`・`INTERNAL_SOURCES`。Android は `capi.jni` の `<機能>Bridge.kt` の定数を名前で照らすので、対応は要らない
  - iOS・macOS では、写す元の Swift の enum の全部の case を、C ABI のテストの 1 つの関数か、そこで使う 1 つの表で名指しする（番号はそのテストが確かめる）
  - 1 つの OS にだけ機能を足すときは、その OS にだけヘッダーを置く。エラー番号の表は、ヘッダーのある OS にだけ、その機能のエラーを求める。どの OS も宣言していない名前は古いものとして落ちる
  - 照合器は設計書を読まない（`artifact/` の文書はその日の決定の記録で、今の正本ではない）。`scripts/` と `website/` のコードに `artifact/` の文書のパスを書かない（渡された設計書を読む `check_design_consistency.py` はこれに当たらない。`scripts/common/tests/test_no_artifact.py` が見張る）
  - 照合器を変えたら、その自己テスト（`scripts/<os>/tests/`）も直して通す（`scripts/common/test_scripts.sh <os>`）
- 公開のヘッダーを変えたら `python3 scripts/common/check_api.py --headers [os]` を流し、出た違いが意図どおりかを見る（前のリリースと比べる。組み立てはしないので数秒。Mac だけ）
- C ABI のテスト: Android は `android_library_capi_test`（GoogleTest）と `android_library_capi/src/test` を `scripts/android/test_android.sh` が流す。iOS は `scripts/ios/test_ios.sh --capi`（`IosLibraryCApiTests`）、macOS は `scripts/mac/test_mac.sh --where vm|vm26 --capi`、Windows は `WindowsLibraryCApiTest` を `scripts/windows/test_windows.ps1` が流す
- smoke（組んだ成果物を利用者と同じ形で使う確かめ）: Android・iOS・macOS は `scripts/<os>/run_<os>_capi_smoke.sh`（引数は各スクリプトの Usage。Android は adb の端末、macOS は VM が要るので `agent-rules/device-testing.md` に従う）。Windows は `WindowsLibraryCApiSmoke` を `scripts/windows/test_windows.ps1` が単体テストの後に流す
- 版: その OS のライブラリの版をどう上げるか（足すだけか、変える・消すか）を設計書に書き、版を反映する箇所（ビルドの `-v`、ヘッダーの版のマクロ、配布物の名前）を実装タスクに挙げる。OS ごとのライブラリの版（例: 2.0.0）と製品の版（例: 1.15.0、`dist/<製品の版>/`）は別の番号なので、どちらの話かを必ず書く。上げ方は下の「版と非推奨」に従う

---

## 版と非推奨

利用者への約束の正本は `website/src/content/docs/spec/versions.md`（サイトの「Versions and support」）。版を決めるとき、公開の API を変える・消すとき、最低の OS や道具の版を上げるときは、先に読む。約束を変えるのは、利用者の決定があるときだけ。

- ライブラリの版（OS ごと）は、最後に**リリースした**版から数えて 1 回だけ上げる。リリースとリリースの間に何度変えても、いちばん大きい変更に合わせる。中身が変わっていない OS は上げない
- 製品の版は、ライブラリに破壊的変更があっても minor を上げる。どの OS の何が破壊的かを、リリースノート（`**breaking:**`）と移行の手引き（`guide/<os>/migrate-<x>-<y>.md`）に書く
- 名前が同じでも、約束した動きを変えたら破壊的変更（例: 成功を返していた呼び出しがエラーを返す）。迷ったら利用者に尋ねる
- C の構造体に欄を足してよいのは、`struct_size` で始まるものの末尾だけ。前からの欄の位置を変えず、古い大きさも受け、足した欄が 0 なら前と同じ動きにする。`struct_size` の無い構造体（固定と書いたもの）は、major を上げずに変えない
  - 受ける最小の大きさは、その構造体が初めて出た版の大きさ。数字で表に書いてある（Android は `StructFirstSize.h`、iOS・macOS は `StructFirstSizeTable.swift`）。欄を足しても、この数字は変えない。新しい構造体は表に足す（足さないと組めない）。Windows は `sdk-maintenance` の段階 W でそろえる
- 非推奨の印には代わりに使うものを書く: Kotlin は `@Deprecated`、Swift は `@available(*, deprecated, message:)`、C++ は `[[deprecated("...")]]`、C はヘッダーの `@deprecated`
- 印を付けた API は、印を付けたリリースから 6 か月以上たち、間に 1 回以上リリースがあり、major を上げるときにだけ消す
- 宣言の変更は `python3 scripts/common/check_api.py [os]` が前のリリース（`api/<版>/`）と比べ、版の上げ方が足りるか、消した API に印があったかを見る。公開の API を変えたら流す。動きだけの変更、Swift の enum の生の値と定数の値は見えないので、人が見る
- 印で予告できない削除（間違って公開した型を隠すなど）は、理由を `api/<出す版>/removals.json` に書いたときだけ行える。書くかは利用者が決める
- 最低の OS や道具の版を上げるのは、テストする環境を保てない・道具が切った・機能に要る、のどれかのときだけ。1 つ前までのリリースノートで予告する
- 直しは最新の製品の版にだけ出す。古い版の枝は作らない

---

## 公開の宣言のコメント

公開の宣言のコメント（C・C++ のヘッダー、Swift の DocC、Kotlin の KDoc）は API リファレンスになり、タグの後は直せない。読み手は利用者なので、利用者が辿れないものを書かない。

- 設計の番号（`OP-13`・`NTF-63`・`CLP-05`・`N-7` など）や設計書・作業の記録の章を書かない。決まりは中身を文で書く（「`N-7` により」ではなく、何がどうなるかを書く）
- C ABI と C++ の公開ヘッダーは、照合器が番号の形（`\b[A-Z][A-Z0-9]{0,3}-\d+\b`）を見つけると止める（`scripts/common/c_abi_contract_common.py` の `check_design_numbers`。番号でない語は同じファイルの `NOT_DESIGN_NUMBERS` に足す。今は `UTF-8` だけ）
- DocC と KDoc は検査の外（Swift・Kotlin のソースのどこが公開かを見分けるのは重い）。書くときとレビューで守る
- 公開でないコメント（実装・テスト・スクリプト）には、設計の番号を書いてよい

---

## サンプルアプリの依存方向

ネイティブサンプルアプリ（`AndroidLibraryExample` / `IosLibraryExample` / `MacLibraryExample` / `WindowsLibraryExample`）は、**ネイティブライブラリのみに依存する。C ABI のモジュールへ依存してはならない。**

| サンプルアプリ | 依存してよい | 依存禁止 |
|---|---|---|
| `android/AndroidLibraryExample` | `android_library` | `android_library_capi`（Gradle では `project(":ntk")`） |
| `ios/IosLibraryExample` | `IosLibrary` | `IosLibraryCApi` |
| `mac/MacLibraryExample` | `MacLibrary` | `MacLibraryCApi` |
| `windows/WindowsLibraryExample` | `WindowsLibrary`（C++ API） | `WindowsLibraryCApi` |

**理由:** サンプルアプリはネイティブライブラリの利用例であり、その動作確認範囲がライブラリ利用者の利用可能範囲と一致していなければならない。C ABI 経由でしか確認できない機能があるということは、ネイティブ利用者にその機能が提供できていないことを意味する。

**サンプルアプリから利用できない機能を見つけた場合の対処:**

1. サンプル側で C ABI のモジュールに依存させて回避しない
2. サンプル側でプラットフォーム API を直接叩いて代替しない（ライブラリの検証にならない）
3. **ネイティブライブラリ側に配置し直す**（「層とモジュールの対応」参照）。これは機能側の設計不備であり、機能設計書へ差し戻して修正する

---

## サンプルアプリの入力欄

既定として入力欄（`TextBox` / `EditText` / `TextField` / `NSTextField` 等）を置かない。操作はボタンで表現し、値は次のいずれかで供給する。

| 値の性質 | 供給方法 | 例 |
|---|---|---|
| 固定の代表値 | コード内の定数として持つ | `kSampleText = L"Hello from native-toolkit"` |
| 実行時にしか決まらない値（生成ID、ハンドル） | アプリ内部の状態として保持する | `ClipboardPage::m_lastHistoryItemId` |
| 任意文字列が分岐条件になる場合 | 代表値ごとにボタンを分ける | `CopyPlainText` と `CopyPlainText (empty)` |

**理由:**

1. Windows / Android / iOS / macOS の 4 サンプルが例外なくこの形であり、1 画面だけ例外を作ると操作手順とテストの書き方が分岐する
2. 手動確認で操作者の打ち間違いがライブラリの欠陥と区別できない。GUID のような値では特に判別できない
3. 確認の網羅性を「全操作が実行されたか」で機械的に照合できる。入力欄は値空間が非有界でこの照合が成立しない

**根拠にしてはならないもの:** 「入力欄は自動化できないから」は誤りである。UI Automation は `ValuePattern`、XCUITest は `typeText` で入力欄を操作でき、Compose テストも同様である。正しくは「技術的には可能だが、テスト基盤の拡張が伴う」。実際、Windows の UI テスト Adapter (`IUiElement`) は `Invoke()` のみを公開しており、値入力の手段を持たない。

**例外:** 機能の性質上必要な場合は置いてよい。ただし計画書に次の 2 点を明記する。

1. なぜ固定の代表値や内部保持では足りないのか
2. UI テストでどう値を入力するか（テスト Adapter の拡張が必要かどうか）

理由の記載がない入力欄は `review-document` の指摘対象とする。

**機械検査:** `python3 scripts/common/check_sample_app_inputs.py` が 4 サンプルを検査する（Windows では `python3` が Microsoft Store のエイリアスに解決され、コードを実行せず終了することがある。その場合は `python` を使う）。この欠陥は 1 画面を読んでも異常が見えず、他の画面と並べて初めて分かるため、レビューの目視では検出できない。例外を通す場合は、該当ファイルに次のコメントを置いて計画書を指し示す。

```
sample-app-input-approved: artifact/<os>/<feature>/designs/<計画書ファイル名>
```

---

## Minimum OS Versions

設計・実装時は、以下の最小バージョン以上で動作確認が必須。

- **Android**: 12 以降
- **iOS**: 18 以降
- **Windows**: 11 以降
- **macOS**: 15 以降
