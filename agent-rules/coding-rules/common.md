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
- 1.x の Unity Bridge（下の「Unity Bridge パターン（1.x）と C ABI の受け口」）はこの原則より前からあったもので、OS ごとの C ABI に置き換えて外した（全 OS で置き換え済み。Android は 2.0.0 で `unity_android_plugin` を（`artifact/topics/android-c-abi/`）、iOS は 2.0.0 で `UnityIosPlugin` を（`artifact/topics/ios-c-abi/`）、macOS は 2.0.0 で `UnityMacPlugin` を消した（`artifact/topics/macos-c-abi/`））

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
- **C ABI**: ネイティブ API と、ほかの言語・枠組み（Unity の C# など）の境界。プラットフォームごとに実装する（1.x の Unity Bridge の後継。Unity Bridge は 2.0.0 で全 OS から消した）

### 層とモジュールの対応（必須）

**Manager 層までは必ずネイティブライブラリ側のモジュールに置く。C ABI のモジュールに置いてよいのは C ABI の受け口（型の変換、寿命、スレッドの受け渡し、検査）だけ。**

| 層 | 配置モジュール | 例 |
|---|---|---|
| Domain / Application / Data / Presentation / **Manager** | **ネイティブライブラリ** | `android/android_library`, `ios/IosLibrary`, `mac/MacLibrary`, `windows/WindowsLibrary` |
| C ABI | ネイティブライブラリの C ABI のモジュール（汎用。Unity もこれを P/Invoke で呼ぶ） | `android/android_library_capi`, `ios/IosLibraryCApi`, `mac/MacLibraryCApi`, `windows/WindowsLibraryCApi` |

**「Manager 層」と 1.x の `Unity*Manager` クラスを混同しないこと。**
1.x の `UnityMacShareManager` など（2.0.0 で消した）は名前に Manager を含むが **Unity Bridge 層**だった。Manager 層の実体はネイティブライブラリ側の `IosShareManager` / `IosNotificationManager` のようなクラスを指す。

**Manager の置き場所（全 OS 共通）:** Manager は機能のフォルダー・パッケージの直下に置き、層のフォルダー（Domain / Application / Data / Presentation）と並べる。Manager は Presentation の上の別の層なので、層のフォルダーの中（`Presentation/` など）にも、`Manager/` のような専用のフォルダーにも入れない。

| OS | 例 |
|---|---|
| iOS | `ios/IosLibrary/IosLibrary/Notification/IosNotificationManager.swift` |
| macOS | `mac/MacLibrary/MacLibrary/Notification/MacNotificationManager.swift` |
| Windows | `windows/WindowsLibrary/src/Notification/WindowsNotificationManager.cpp` |
| Android | `android/android_library/src/main/java/com/jonghyunkim/nativetoolkit/notification/AndroidNotificationManager.kt`（パッケージ `com.jonghyunkim.nativetoolkit.notification`） |

- Manager が使う部品（system Delegate・Listener の所有クラス、イベントの持ち主など）は、Presentation などプラットフォーム API 依存が許される層に置く
- ネイティブライブラリ側に Manager がまだ無い機能でも、Unity プラグインへ流さず、ネイティブライブラリの機能の直下に置く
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

- そのクラスは Unity を使わないネイティブ呼び出し元（native サンプルアプリ、他のネイティブコード）から利用する必要があるか？
- 「はい」なら Unity プラグインに置いてはならない。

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
| 非同期 | プラットフォーム標準の非同期 API。ただし C ABI Bridge のようにプラットフォーム標準の非同期戻り値を直接表現しない境界では、スレッドアフィニティ要件がない場合に限り、ワーカースレッドで待機して同期形式にしてよい（待機方法・タイムアウトは `windows.md` を参照） | UI で開始し、UI をブロックせずプラットフォーム標準の非同期 API で待機 |

- **callback 版**: `(isSuccess/completed, ..., errorMessage: String?) -> Void` の形。C ABI の受け口（1.x では Unity Bridge）で非同期完了または UI スレッドへの配送完了を通知する場合に使う。
- **ネイティブ版**: Bridge を介さないネイティブ呼び出し元向け。同期処理は通常の関数と型付きエラー、非同期処理は Swift の `async throws`、Kotlin の `suspend fun` + 例外など、処理の性質に合う形式で公開する。

**方針:**
- 既存の callback API は互換性のため維持する（既存 API を壊さない）。
- 新規 Bridge API は、同期処理かつ呼び出しスレッド制約がない場合は同期形式でよい。スレッドアフィニティ要件がある非同期処理、または任意スレッドから UI へ配送する処理は callback 形式にする。スレッドアフィニティ要件がない非同期処理は上表の例外に従い、ワーカースレッドで待機して同期形式にしてもよい。
- ネイティブ版は UseCase の同期 / 非同期を維持して公開する薄いラッパーとし、Manager 内でロジックを重複させない。
- ネイティブ版はエラーを型付き（Domain Error）のまま伝播させ、callback 版のような文字列化（`errorMessage: String?`）を強制しない。
- サンプルアプリなど純粋ネイティブの呼び出し元は、ネイティブ版を優先して使う。

```swift
// Bridge 向け（非同期完了または UI 配送が必要）
public func share(content: ShareContent, completion: ((Bool, Bool, String?, String?) -> Void)? = nil)

// ネイティブ呼び出し元向け（非同期 UseCase をそのまま公開）
@discardableResult
public func share(content: ShareContent) async throws -> ShareResult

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
| Design | System API → Repository → UseCase → Manager callback → Manager native → Bridge の各実行方式、actor / thread、変換理由 |

実装・レビューでは、この表とコードのシグネチャ、actor isolation、キャンセル・完了契約が一致していることを確認する。

### Delegate・Callback の所有権

- システム Delegate / Listener（例: iOS の `UNUserNotificationCenterDelegate`、Android の `ClipboardManager.OnPrimaryClipChangedListener`）は Manager 層の 1 クラスのみが所有する
- RepositoryImpl に Delegate を実装しない（SRP 違反）
- **C ABI の受け口にも Delegate を実装しない。所有クラスは必ずネイティブライブラリ側のモジュールに置く**（C ABI のモジュールに置くと native サンプルアプリなど別用途から利用できなくなるため。1.x の Unity Bridge も同じ）
- C ABI の受け口は自分で Delegate を登録せず、ネイティブライブラリ側の所有クラスへ委譲する
- Manager クラスが初期化メソッドで Delegate 登録を行う

**過去に発生した違反例（再発防止）:**

Android の Clipboard 変更監視で、system listener を所有する `ClipboardChangeMonitor` を `unity_android_plugin`（Unity Bridge 専用モジュール。2.0.0 で削除）に配置した。その結果、native サンプルアプリから監視機能を一切利用できず、サンプル側が Unity プラグインへ依存する設計になりかけた。`android_library` の `presentation/` へ移動し、Unity Bridge は委譲のみ行う形に修正した。

Delegate / Listener の配置を決めるときは、**「Unity を使わない呼び出し元がこの機能を使えるか」を必ず確認する。**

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

### テストの確認タイミング

- コードを修正・追加した後は、**必ず既存のテストコードを確認する**
  - 修正内容によって既存テストが壊れていないか確認する
  - 新機能・新フィールドに対してテストが不足していれば追加する
- テスト確認後、対象スキームのテストを実行してすべて passed であることを確認する

---

- エラー型は Domain 層に定義する
- Repository 実装がシステムエラーをドメインエラーに変換する
- Manager 層がドメインエラーを Bridge 向けの形式（例: `(isSuccess: Bool, errorMessage: String?)`）に変換する

```
システムエラー → RepositoryImpl → DomainError → Manager → (Bool, String?) → Bridge
```

---

## Unity Bridge パターン（1.x）と C ABI の受け口

1.x の Unity Bridge は 2.0.0 で全 OS から消した。Unity は OS ごとの汎用の C ABI を P/Invoke で呼ぶ。Bridge の責務分離の原則は C ABI の受け口に引き継ぐ。

### 共通原則

- C ABI の受け口は薄く保つ（ビジネスロジックを持たない）
- Manager の public API を呼び出すだけにする
- 受け口の実装詳細は OS ごとに異なってよいが、責務分離の原則は共通とする

### macOS（2.0.0 から Bridge は無い）

- Unity 向けの Bridge（`UnityMacPlugin`）は 2.0.0 で消した。Unity は汎用の C ABI（`MacLibraryCApi`）を P/Invoke で呼ぶ
- C ABI の受け口は Bridge と同じく薄く保ち、Manager を呼ぶだけにする（`mac.md` の「C ABI の置き方」）

### iOS（2.0.0 から Bridge は無い）

- Unity 向けの Bridge（`UnityIosPlugin`）は 2.0.0 で消した。Unity は汎用の C ABI（`IosLibraryCApi`）を P/Invoke で呼ぶ
- C ABI の受け口は Bridge と同じく薄く保ち、Manager を呼ぶだけにする（`ios.md` の「C ABI の置き方」）

### Android（2.0.0 から Bridge は無い）

- Unity 向けの Bridge（`unity_android_plugin`）は 2.0.0 で消した。Unity は汎用の C ABI（`android_library_capi`）を P/Invoke で呼ぶ
- C ABI の受け口（`capi.jni`）は Bridge と同じく薄く保ち、Manager を呼ぶだけにする（`android.md` のモジュール配置）

### 全 OS の C ABI（実装指針）

- Windows の C ABI（`WindowsLibraryCApi`）も含め、受け口は薄く保つ（Manager 呼び出し専用）
- OS 標準の相互運用方式（例: C API、P/Invoke）を用いる
- 例外・エラーは DomainError 相当へ正規化してから C ABI の戻り値形式へ変換する

---

## サンプルアプリの依存方向

ネイティブサンプルアプリ（`AndroidLibraryExample` / `IosLibraryExample` / `MacLibraryExample` / `WindowsLibraryExample`）は、**ネイティブライブラリのみに依存する。Unity プラグインへ依存してはならない。**

| サンプルアプリ | 依存してよい | 依存禁止 |
|---|---|---|
| `android/AndroidLibraryExample` | `android_library` | `android_library_capi`（Android の Unity プラグインは 2.0.0 で削除） |
| `ios/IosLibraryExample` | `IosLibrary` | `IosLibraryCApi`（iOS の Unity プラグインは 2.0.0 で削除） |
| `mac/MacLibraryExample` | `MacLibrary` | `MacLibraryCApi`（macOS の Unity プラグインは 2.0.0 で削除） |
| `windows/WindowsLibraryExample` | `WindowsLibrary` | Unity プラグイン |

**理由:** サンプルアプリはネイティブライブラリの利用例であり、その動作確認範囲がライブラリ利用者の利用可能範囲と一致していなければならない。Unity プラグイン経由でしか確認できない機能があるということは、ネイティブ利用者にその機能が提供できていないことを意味する。

**サンプルアプリから利用できない機能を見つけた場合の対処:**

1. サンプル側で Unity プラグインに依存させて回避しない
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
