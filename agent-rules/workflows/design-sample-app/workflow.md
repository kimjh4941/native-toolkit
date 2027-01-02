引数: $ARGUMENTS

## 対応 OS バージョン

- Android 12 以降
- iOS 18 以降
- Windows 11 以降
- macOS 15 以降

以下の手順を実行してください。

1. `$ARGUMENTS` を解析する（最小限）
   - `lang=ja` または指定なしは出力言語を日本語として扱う
   - `lang=en` が明示的にあれば英語

2. インタラクティブ入力で対象を確定する（必須）
   - ダイアログで「対象機能の設計書ファイルを指定してください」と促す
   - 設計書ファイルの入力がない場合は次を候補として提示する
     - `artifact/*/<feature>/designs/` 配下の `*-design*.md`
   - ダイアログで「対象機能の実装結果ファイルを指定してください」と促す
   - 実装結果ファイルの入力がない場合は次を候補として提示する
     - `artifact/*/<feature>/results/` 配下の `*-implementation-feature-result*.md`
   - ダイアログで「対象OSを選択してください」と促す（ラジオボタン: Android / iOS / macOS / Windows）
   - ダイアログで「対象サンプルアプリ（例: IosLibraryExample）を指定してください」と促す

3. 前提情報を抽出する（必須）
   - 設計書/実装結果から次を抽出する:
     - in-scope 機能
     - 公開 API と入力制約
     - エラー契約（ネイティブ API の型付きエラー）
     - テスト観点（正常系/異常系/境界値）
   - 不足がある場合は「不足前提」として明記し、勝手に要件追加しない

4. 既存サンプルコードを確認し、深掘りする（必須）
   - 実装前に次の既存サンプルコードを必ず確認する:
     - `android/AndroidLibraryExample/app/src/main/java/com/jonghyunkim/android/nativetoolkit/example/`
     - `ios/IosLibraryExample/IosLibraryExample/`
     - `mac/MacLibraryExample/MacLibraryExample/`
     - `windows/WindowsLibraryExample/`
   - **UI 構成は、対象OSと対になる OS のサンプルを主参照とする（相互参照ペア）:**
     - Android ⇔ iOS（モバイル）
     - Windows ⇔ macOS（デスクトップ）
   - 主参照ペアの画面構成・導線（メインメニュー -> サンプル画面）・カテゴリ別ボタン群・結果表示パターンを踏襲しつつ、対象OS自身の既存サンプル（あれば）の UI 規約・命名を優先する。
   - 次の観点で深掘りし、差分方針を先に確定する:
     - 画面構成（どの画面/コンポーネントで機能を見せるか）
     - 状態管理（入力値・実行中・結果表示の管理方法）
     - 既存UIパターン（ボタン配置、結果表示、エラー表示）
     - 呼び出し境界（ライブラリ呼び出しの入口と戻り値の扱い）
   - 深掘り結果として、次を短く整理してから計画作成に進む:
     - 再利用する既存コンポーネント
     - 追加するコンポーネント
     - 変更するファイルと変更理由

5. 共通実装パターンを固定する（必須）
   - 対象OSと対になる OS（Android ⇔ iOS / Windows ⇔ macOS）のサンプルで共通して維持するパターンを優先する:
     - メインメニュー -> サンプル画面の導線（Main Menu から機能別画面へ遷移）
     - サンプル画面先頭にタイトルと結果表示領域を置く
     - 操作は機能カテゴリ単位でボタン群を整理する（Permission / Show / Update / Schedule / Query など）
     - 実行結果は成功/失敗が一目で分かる文言で更新する（例: ✅ / ❌）
     - 実行前チェック（特に通知権限）を helper 化して重複を避ける
     - コールバック結果でUI状態を更新する際はメインスレッドで反映する
     - 公開API呼び出し前後のログを残し、再現手順を追えるようにする
   - Android 固有で確認するポイント:
     - Router/Screen 構成（`MainRouter`, `MainMenuScreen`, 各 Sample Screen）
     - BroadcastReceiver 連携（action/delete intent）と画面アクティブ時の挙動
     - 通知チャネル作成、PendingIntent 構築、サンプルごとの command builder 分離
   - iOS 固有で確認するポイント:
     - NavigationStack + NavigationLink での画面遷移
     - sectionView での機能グルーピングと一貫したボタンスタイル
     - `requirePermission` と `updateResult` の共通化
     - App 起動時セットアップ（iOS 2.0.0 の形）: 起動の終わりまでに（`application(_:didFinishLaunchingWithOptions:)` から、main で）`IosNotificationManager.installDelegate()` で delegate を入れ、`IosNotificationManager.shared.responses`・`settingsRequests` などのイベントを `addListener` で受ける（サンプルでは `SampleAppDelegate` と `NotificationEventRouting.swift`）
     - `setup()` と `onActionReceived` / `onTextInputActionReceived` の受け手は 2.0.0 で非推奨。新しいサンプルの設計では使わず、互換の確かめ（サンプルの `legacyReceivers` の起動モード）でだけ扱う
   - macOS 固有で確認するポイント（Windows の主参照）:
     - `NavigationStack` + メニューカード（`menuCard`）でのメインメニュー -> サンプル画面遷移
     - `sectionView` 相当の機能カテゴリ別グルーピングと `updateResult`（✅/❌）の共通化
   - Windows 固有で確認するポイント（macOS の主参照）:
     - WinUI 3 / C++/WinRT。`Frame` + `Page` でのメインメニュー（メニューカード）-> サンプル画面遷移と Back 導線
     - `ResultTextBlock` + `SetResultText`（✅/❌）の踏襲、`DLog`/`DFLog`（`windows/WindowsLibraryExample/SampleLog.h`）でのログ統一
     - C++ API（`NativeToolkit/<機能>.h`）の呼び出しと、コールバックの `DispatcherQueue` による UI スレッド反映（サンプルは C ABI を使わない。`common.md`「サンプルアプリの依存方向」）

6. 実装制約を固定する（必須）
   - `agent-rules/coding-rules/common.md` を読み込み、共通方針を適用する
   - 対象OSのルール（`agent-rules/coding-rules/<os>.md`）を適用する
   - 既存サンプルのUI/構成/命名規約を優先し、不要な構造変更を行わない
   - **依存方向を確認する（必須）**: ネイティブサンプルアプリはネイティブライブラリのみに依存し、C ABI のモジュールへ依存させない（`common.md`「サンプルアプリの依存方向」）
     - 対象機能の中に、C ABI 経由でしか呼べない API がないか確認する
     - 見つかった場合、サンプル側で回避（C ABI のモジュールへの依存の追加 / プラットフォーム API の直接呼び出し）をしてはならない
     - それは機能側の設計不備なので、計画を進める前にユーザーへ報告し、機能設計書の修正（ネイティブライブラリ側への配置し直し）を提案する

7. 実装計画をファイルに作成する（必須）

   ステップ2〜6の調査結果をもとに、以下の内容を含む実装計画ファイルを作成する。

   - **画面要件**
     - 機能一覧
     - 操作導線（入力 → 実行 → 結果表示）
     - エラー表示（型付きエラーの種類と説明）
     - ログ表示（必要時）
   - **変更ファイル一覧**
     - 新規作成 / 既存変更 / 非変更を分類して列挙する
   - **実装方針**
     - 再利用する既存コンポーネントと追加するコンポーネント
     - 共通実装パターンのどこを維持しどこを拡張するか
   - **実装詳細**（implement-sample-app ステップ3で行う内容）
     - 機能ごとに追加する UI 要素（ボタン・結果表示）を列挙する
     - **入力欄は既定として置かない**（`common.md`「サンプルアプリの入力欄」）。値は固定の代表値・内部保持・代表値ごとのボタン分割で供給する。
       機能の性質上どうしても必要な場合のみ置いてよく、そのときは次の 2 点を本節に明記する:
       1. なぜ固定の代表値や内部保持では足りないのか
       2. UI テストでどう値を入力するか（テスト Adapter の拡張が必要かどうか）
     - 各 API の呼び出し方針とコールバック処理方法
     - 入力バリデーション方針
   - **手動確認観点**
     - **各項目に「自動化できない理由」を必ず書く。** 理由の無い項目は自動化する対象である。
       「実施可」のような実施可能性の記載は理由ではない
     - 認める理由は次のものに限る。**これ以外は自動化できるとみなす**

       | 理由 | 例 |
       |---|---|
       | 他アプリの内部が必要 | 別アプリでコピーした内容を読む、別アプリへ貼り付ける |
       | 環境が複数必要 | OS バージョン 2 つ、実機 2 台、Handoff / Universal Clipboard |
       | 状態を誘発できない | 進行中の読み込みの取り消し、通信の遅延、初回の権限ダイアログ |
       | 観察のみで判定しない | プライバシー表示の有無など、合否を定義していないもの |

     - **アプリ内で完結する操作は、原則として自動化する。** ボタンを押して結果表示を読むだけで
       判定できる項目を手動欄に置かない

   保存先: `artifact/<os>/<feature>/designs/`
   ファイル名: `YYYY-MM-DD-<os>-<feature>-sample-app-design-vN.md`
   同名が存在する場合は `vN` をインクリメントし、既存ファイルを上書きしない。

8. 実装計画をユーザーに確認する（必須）

   ユーザーに次を確認する: 「この実装計画で進めますか？」
   - 選択肢:
     - 承認する: 計画を確定、次のレビュー workflow（review-document）へ進む
     - 修正する: 指摘内容を反映して計画ファイルを更新 → ステップ7へ戻る
     - キャンセル: 計画ファイルは保持したまま終了

9. 出力ルール

- 設計書・実装結果由来の内容と、計画作成時の追加判断を明確に分離する
- 既存サンプルコードの深掘り結果（再利用/追加/変更方針）を必ず含める
- Android/iOS 共通実装パターンに対して、どこを維持しどこを拡張するかを明記する
- 変更対象ファイルは可能な限り具体パスで示す
- 不確実な事項は断定せず、要検証として明記する
- 文章は簡潔に、箇条書き中心で書く
- 絵文字は使用しない
