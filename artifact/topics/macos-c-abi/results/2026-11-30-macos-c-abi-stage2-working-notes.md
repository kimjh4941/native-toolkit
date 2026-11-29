# macOS の C ABI 段階 2 の作業の記録

- 設計: `designs/2026-11-29-macos-c-abi-c-abi-design-part2.md`（以下「第 2 部」。2026-11-30 に決定、`b6143ab0`）
- 段取り: 第 2 部 13 章

## 1. TB-0 `MacLibrary` の変更（第 2 部 7 章。2026-11-30）

この Mac ではビルドと静的な確かめだけを行った（単体テストと UI テストは流していない）。VM の全件・ログの監査の Swift の試験・`treeHash` のレビューは、VM の係が空いてから親が手配する。

### 1.1 変えたもの

| 所 | 中身 | 第 2 部 |
|---|---|---|
| `MacNotificationManager` | `cancelScheduled(identifier:completion:)`・`cancelAllScheduled(completion:)`・`removeDelivered(identifier:completion:)`・`removeAllDelivered(completion:)`（今の 4 つの口に既定 `nil` の完了を足した。同じ名前の口を 2 つ並べると完了なしの呼び出しが曖昧になるため）。完了はシステムの同期の削除の呼び出しが戻った後に main で 1 回。bundle が無ければ何もせず `unavailableInProcess`。完了なしは今と同じ | MP2-10 |
| 同上 | `nonisolated public static var isDelegateInstalled`。`NotificationInstallState.process`（新、internal。単調な `Atomic`）を読み、`shared` を作らない。`shared` の installer だけがこの状態を使い、テストの installer は自分の状態を持つ | MP2-22 |
| `NotificationDelegateInstaller` | 入ったかの印を `NotificationInstallState` に移し、初期化で受ける（既定は新しい状態） | MP2-22 |
| `NotificationTrigger` | `public var isValid`（iOS と同じ規則: 時間の間隔で 0 以下・NaN、繰り返しで 60 秒未満だけ `false`。calendar はいつも `true`） | MP2-21 |
| `NotificationRepositoryImpl` | trigger を作る前に `isValid` を確かめ、偽なら `invalidTrigger`（通知センターを取る前）。Manager・deprecated の use case・repository のどの道でも断る。今成功している呼び出しは変わらない（偽の入力は前はシステムの例外で止まった） | MP2-21 |
| `MacShareManager` | `shareViaService(content:serviceName:presenter:completion:)` と `async throws(ShareError)` 版。ピッカーと同じ列と受付の規則（受け付けて完了していない Share があれば `alreadyInProgress`）、空の項目は `noValidItems`。前の名指しの 2 つの口（`shareViaService(content:serviceName:) async throws` と 1.x の完了の形 `share(content:serviceName:completion:)`）は deprecated（後者は親の答えで足した。メッセージは新しい完了の形を名指し）。列への積み方をピッカーと共通の `enqueue` にまとめた | MP2-20 |
| `ShareRepositoryImpl` | `performService(content:serviceName:presenter:serviceStarting:)`: ピッカーと同じ表示元の確かめ（`ShareAnchorResolver`。`.applicationModal` は `noPresenter`、`.foreground` で後ろなら `notForeground`）、項目の変換、サービスを始める直前に `serviceStarting`（ここで列の枠を返す） | MP2-20 |
| サンプル `ShareSampleView` | 名指しのサービスの 2 つのボタンを新しい口（`presenter: .keyOrMainWindow`）に移した（deprecated の警告を出さないため）。結果の文言は今と同じ | MP2-20 |
| Swift の設計書 | 3.3 の移行の表に 4 行、10.2 に MP2-16 の (4) の例外、20.4 に 1 行、付録 A に足した宣言 | 第 2 部 7 章 |
| 第 1 部 | 8 章「第 2 部に送るもの」を第 2 部の MP2-n に結んだ | 第 2 部 7 章 |

決めたこと: 1.x の完了の形 `share(content:serviceName:completion:)`（今のブリッジが使う形）も列に入らず前面を見ないので、親に尋ね、`async` の形と同じく deprecated にした（2026-11-30）。メッセージは `shareViaService(content:serviceName:presenter:completion:)` を名指しする。古い口をわざと確かめる `MacShareManagerTests` の 3 件と補助の関数は `@available(*, deprecated)` を付けて警告を抑えた。サンプルに古い口の呼び出しは無い。第 2 部 MP2-20・7 章、Swift の設計書 3.3・20.4・付録 A も合わせた。

### 1.2 足したテスト（流していない）

| 試験 | 中身 |
|---|---|
| `NotificationOperationTests.theRemovalsCompleteOnceOnMainAfterTheCall` | 4 つの削除の完了が main で 1 回ずつ、repository の呼び出しの後に、呼んだ順に来る |
| `NotificationOperationTests.theRemovalsWithoutAnAppBundleFailWithTheirCompletion` | bundle が無いと 4 つとも `unavailableInProcess` で、repository を呼ばない |
| `NotificationOperationTests.isValidIsFalseOnlyForTheTriggersTheSystemRaisesFor` | `isValid` の 11 の入力（0・負・NaN・無限大・0.5・59.9 と 60 の繰り返し・空と範囲外の calendar など） |
| `NotificationOperationTests.theRepositoryRefusesAnInvalidTriggerBeforeTheCenter` | NaN と繰り返しの 59.9 が `invalidTrigger` で、通知センターを 1 度も読まない |
| `NotificationDelegateInstallerTests.theInstalledFlagIsKeptInTheGivenState` | installer は渡した状態に印を付け、ほかの状態に触れない |
| `ShareRequestTests.aNamedServiceGoesThroughTheQueueAndCompletes` | 新しい名指しの口が列を通って結果を返す |
| `ShareRequestTests.aNamedServiceIsRefusedWhileAShareIsInProgress` | ピッカーが結果を待っている間の名指しは受付の時点で `alreadyInProgress`、ピッカーが終わった後は通る |
| `ShareRequestTests.aNamedServiceWithoutItemsFailsOnce` | 空の項目は `noValidItems` |

### 1.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、Xcode 26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `results/swiftinterface/MacLibrary-after-2-tb0.swiftinterface`、差は `2026-11-30-stage2-tb0.diff`（`isValid`、`isDelegateInstalled`、削除の 4 つの口の完了、名指しの 2 つの口、前の名指しの 2 つの口の deprecated）。26.3 と 26.6 で型検査が通った |
| ログの監査（Python の写し） | 101 ファイル、537 の値で違反 0 |
| 監査表 | `ShareRequestTests`・`NotificationOperationTests`・`NotificationDelegateInstallerTests` の理由を直し、`treeHash` を取り直した（`72431635…`。1.x の完了の形の deprecated の後）。`review` は null。仮のレビューで 40 の suite が選ばれ問題 0 |
| ランナー | `check-sources` は通る。自己テストの落ちは列挙の fixture の 2 件だけ |

### 1.4 VM で流すべきテスト

- 単体テスト（`MacLibraryTests`）の全件。特に 1.2 の 8 件と、変えた所に関わる `MacNotificationManagerTests`・`NotificationDelegateInstallerTests`（全件。installer の状態を移したため）・`NotificationDelegateRouterTests`・`ShareRequestTests`・`MacShareManagerTests`・`ShareStageTests`・`ModalPresentationQueueTests`・`LibraryLogAuditTests`
- `MacLibraryExampleTests`（ST-05 など、サンプルの公開の操作の照らし）
- UI テスト: Share の名指しのサービスの行（S11 など。サンプルが新しい口に移り、列と表示元の確かめを通るようになった）と Share の全件、通知の削除と取り消しの行（N 系。完了なしの呼び出しは今と同じ）
- 監査表の `treeHash`（`72431635…`）の別のモデルのレビュー
