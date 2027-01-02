# Windows 端末の agent への依頼（段階 W: 1.16.0 に入れる Windows の作業）

- 日付: 2026-12-29
- 読む人: Windows 端末の agent。[前の依頼](2026-12-14-windows-agent-tasks.md)と[その続き](2026-12-19-windows-agent-tasks-e.md)を読んでいる前提で書く
- 始める時: 利用者の合図の後（2026-12-29 の時点では Windows の PC が手元に無く、いちばん最後に行う）。Mac の段階 6 が終わり、`feature/NTKIT-20` に入ってから
- 目的: Windows の残りの直しをすべて行い、`dist/1.16.0/windows` を 1 回だけ組む。1.16.0 で Windows のライブラリは 3.0.0 になる
- 決まり: 前の依頼の 4 章（尋ねること、行わないこと、書かないこと、ブランチの出し入れ）を続けて使う。下の表で「決定済み」と書いたものは、もう尋ねなくてよい。続きの依頼の 3 章（作業 4）は、この文書の W5 に置き換える

## 1. 順番

各段の終わりで push して区切り、結果を返す。次の段は、Mac の側が受け取ってから始める。

| 段 | 行うこと | 終わりの条件 |
|---|---|---|
| W1 | 何も変えずに全件を流す | 今の失敗の有無が分かり、後の失敗と見分けられる |
| W2 | Windows App SDK を 2 系の最新（2.7.2）に上げる（N46）。ほかの道具の版を調べて案を出す（I） | 2.7.2 で全件が合格する。**直せない問題が出たら、そこで止めて返す** |
| W3 | 製品のコードと検査の直し（N1・N4・N20・N11・N17） | 照合と全件が合格する |
| W4 | 通知の活性化の自動テスト、CI（I）、UI テストを流す場所の下調べ（P5） | 自動テストが通り、P5 の案がある |
| W5 | 配布の形（N10・N12）、全件と ASan、`dist/1.16.0/windows` | 照合が通り、テストの記録がある |

W2 を先に行うのは、版を上げると全件を流し直すことになるため。W3 の後に上げると、同じ確かめが 2 回要る。

## 2. W1: 今の状態を確かめる

1. `feature/NTKIT-20` から `feature/NTKIT-20-windows` を切り直す
2. 照合 2 本と、C の例（前の依頼と同じコマンド）、`test_windows.ps1` の全件
3. `build/test-records/windows.json` が書かれること。テストのランナーが最後に記録を書く仕組み（`scripts/common/test_record.py`、2026-12-27）は、Windows ではまだ動かしていない。書かれなければ直す
4. PC に入れたものを、版・入れ方・選んだ項目（Visual Studio のワークロードなど）・変えた設定とともに、入れた順に結果に書く（N49）。次に PC を作り直すときの手順になる。PC の名前、ユーザー名、`C:\Users\...` の道は書かない。Mac の側が [`test-environment.md`](../../../../agent-rules/test-environment.md) の 5 章に移す

## 3. W2: Windows App SDK 2.7.2 と道具の版

**決定済み（2026-12-29、利用者）: Windows App SDK を 2.0 に上げ、1.16.0 に入れる。** 1.7 は 2026-03-18 でサポートが切れ、脆弱性の直しが出ない。2.0 は 2027-04-29 まで（[公式の表](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/release-channels)）。

**上げる先は 2.7.2**（2027-01-02 に Mac の側が公式の表で確かめた。W1 の問いへの答え）。

- 公式の表の「2.0」は 2 系全体のこと。最新のパッチは 2.7.2（2026-12-08）で、2.0.1 から 2.7.2 まで、期限はどれも 2027-04-29。サポートを受けるには最新のパッチを使うことが条件なので、古い 2.0.1 や 2.1.3 を選ぶ理由が無い
- 1.8 は 2026-09-24 で切れている。2 系の次の版はまだ安定版が無い
- W2 を始めるときに、2 系のもっと新しい安定版が出ていれば、それにして結果に書く。決めた後は W5 まで動かさない。動かすのは、使っている所の脆弱性の直しが出たときだけ
- 下の 1〜4 の「2.0」は、ここで決めた版と読む

1. 1.7 から 2.0 までの公式のリリースノートを読み、通知（`AppNotificationManager`・builder・badge）、bootstrap、展開に当たる変更を表にする。それぞれ、直すか・動きが変わるか・関係ないかを書く
2. 版の数が書いてある所を `git grep` で全部挙げてから上げる（`packages.config` 2 つ、`.vcxproj` の `Import`、`scripts/windows/nuget/`、`WindowsLibrary/build/`、ガイド、`windows.md`、`agent-rules/test-environment.md` の 5 章の表。表が `packages.config` と違うと `test_maintaining.py` が落ちる）
3. 利用者のアプリに要るものが変わるかを書く。とくに、bootstrap に渡す版と、入れておくランタイム（2.7.2 で組んだものが、2 系の古いランタイムだけの PC で動くか、断られるか）。変わるなら移行の手引きに入れるので、変更前と後のコードを付けて返す
4. ほかの道具（Toolset、Windows SDK の Build Tools、C++/WinRT、WebView2 の `packages.config` の行）は、**上げる前に案を返す**。下の表は Mac の側の案で、調べた事実で直してよい。決めるのは利用者

| 道具 | 今 | 案 | 理由 |
|---|---|---|---|
| Toolset | v143 | **変えない** | 静的ライブラリは、組んだ Toolset より古い Toolset のアプリからは使えない。v143 のままなら、Visual Studio 2022 とそれより新しいものの両方から使える見込み。新しい Toolset のアプリに組み込めることを、1 回確かめる |
| Windows SDK の Build Tools | ライブラリ 22621、サンプル 26100 | 2.0 が求める版にそろえる | 2 つが違う理由が記録に無い |
| C++/WinRT | 2.0.250303.1 | 2.0 が求める版。求めなければ変えない | 直しの理由が無い版上げは、確かめを増やすだけ |

## 4. W3: 製品のコードと検査

1 項目を 1 コミットにする。

| 項目 | 行うこと | 決まり |
|---|---|---|
| N1 | エラーの番号を共通の表に合わせる。**決定済み** | [N1 の設計](../designs/2026-12-29-n1-windows-error-numbers-design-v2.md)の 2 章の番号と 3 章の「直す所」のとおり。同じコミットで版を 3.0.0 に、`NATIVETOOLKIT_ABI_VERSION` を `"2"` にする |
| N4 | 普段のログを、環境変数 `NATIVE_TOOLKIT_LOG=debug` があるときだけ出す。エラーはいつも出す。**決定済み** | [段階 3 の設計](../designs/2026-12-28-stage3-product-code-design-v1.md)の 3.6。Alert の本文と通知の中身は、設定にかかわらず伏せる。`common.md` の「ログに出さない値」に合わせ、`windows.md` に書く。予約の警告（`WarnIfOutsideDeliveryWindow`）の条件の誤りも直す。番兵の値を通して、「ログの行がある」と「番兵の値が無い」の両方を見るテストを足す（Android の `LogSentinelTest` が手本） |
| N20 | 使われていないヘルパー（`DFLLog`・`ToWString`・`ConcatWStrings`）を消す | 消す前に `git grep` で確かめる。`windows.md` の記述も消す |
| N11 | すべてのプロジェクトを `/W4` と `/WX` にする | 出た警告は直す。許すものは、その場所だけで理由を書いて止める。生成されたコードと外の部品のヘッダーは外部の扱い（`/external:W0`）にしてよい。`scripts/common/tests/test_warning_settings.py` に Windows の全プロジェクトと全構成（props から受け継ぐ値も）を足し、設定が戻ると落ちるようにする。`common.md` 296 行を直す |
| N17 | Dialog の Win32 の部分（`WindowsDialogWin32.h`）を通るテストを足す。固定時間の待ちを、条件の待ちに替える | 今は対応の表とエラーの変換だけを見ている。画面が要るものは UI テストに足す |
| 構造体の大きさ | `ReadInputStruct` の `minSize` の既定が `sizeof(T)` なので、欄を足した日から古いアプリを断ってしまう。初めて出た大きさを、数字で表に書く | `common.md` 415 行。Android の `StructFirstSize.h` と同じ形。表に無い構造体は組めないようにする |

公開面の比較（`check_api.py windows`）は Mac でしか流せない。W3 の push の後、Mac の側が 4 つの OS の照合器と一緒に流して結果を返す。

動きが変わるものは、変更前と後を 1 行ずつ書いて返す。Mac の側が移行の手引き（`guide/windows/migrate-3-0.md`）とガイドを直す。

## 5. W4: 通知の自動テスト、CI、UI テストの場所

**初めに、W3 で見つかった不具合を直す**（2027-01-02 に追加。1 つ 1 コミット。5 までは通知とダイアログの同じ所なので、下の自動テストより先に直す。根拠は[W3 のレビュー](../reviews/2027-01-02-stage-w3-implementation-review.md)と結果の 3.5）:

| # | 直すもの | 決まり |
|---|---|---|
| 1 | `ShowMultiFolderDialog` が、成功したときとバッファーが足りないときに `pFileOpen` を解放しない | どの道でも、`CoUninitialize` より前に解放する。早い `return` で漏れない形（`ComPtr` など）にする |
| 2 | MSIX のアプリで、通知のハンドラーが `winrt::hresult_error` 以外の例外を投げると、ログ無しで抜ける | パッケージ化しないアプリに合わせ、受け止めてログに残す。例外の文は出さない |
| 3 | 通知の失敗で、OS が返した `HRESULT` を捨て、`systemCode` と `ntk_last_system_code()` が 0 になる | `HResultFailure` を返すとき、`HRESULT` があればその値を入れる。無いときは 0 のまま。ヘッダーの説明（「see ntk_last_system_code()」）のとおりにする。クリップボードは、ヘッダーが値を約束していないので変えない |
| 4 | ログの関数が、メモリが取れないと例外を投げる。`noexcept` の関数の中ではアプリが終わる | 4 つの関数（`DLog`・`DFLog`・`ELog`・`EFLog`）から例外を出さない。書けなかった行は捨てる |
| 5 | debug のログに、アイコンのパス（`[Init]` の `iconUri`）とショートカットのパス（`[EnsureShortcut]`）が出る。後の方は必ず Windows のユーザー名を含む | 有無だけを出す。`LocalServer32` に書く道など、ほかにパスを出す行も無いかを見て、`windows.md` の表と `test_debug_log.py` に足す |
| 6 | 履歴の要求の UI テスト 2 件（`GetHistoryThenCancel_CompletesExactlyOnce`、`PageReentry_...`）が、2 回目の完了と、遅れて届く完了を見つけられない | サンプルが捨てた完了も、ログか表示で数えられるようにし、前の要求そのものの完了を待つ。2 回目を届ける変異で落ちることを見る |

その後に、次を行う。

1. パッケージ化しないアプリの通知を押したとき、アプリが起きて中身が届くこと（活性化）を自動テストにする（[windows-architecture](../../windows-architecture/README.md) の「次にすること」の 1）。物理のクリックが避けられなければ、作る前に案を返す
2. CI: ライブラリの組み立て、単体テスト、C ABI のテストを、GitHub の Windows の runner で流すワークフローを書く。`.github/workflows/` のほかのワークフローと同じく、action はコミットの SHA で固定し、権限は読むだけにする。**push すると公開のリポジトリで動くので、push の前にワークフローを利用者に見せて許可を得る**
   - 始まる条件: `pull_request` と、`feature/NTKIT-20-windows` への push。どちらも Windows に関わるパスだけ
   - `workflow_dispatch` は、ワークフローが `main` に入るまで使えない。1.16.0 のリリースまでは `main` に入れないので、それを当てにしない
3. P5（UI テストを流す場所）の下調べ: 試すためのジョブを足して push し、UI テストを 1 回流す。結果を取ったら、そのジョブは消す。クリップボード・ダイアログ・通知ごとに、合格・失敗・流せない件数を表にする
4. 新しい Toolset での確かめ（W2 から移した。2027-01-02、利用者が決定）: v143 で組んだ `NativeToolkit` の nupkg を、Visual Studio 2022 より新しい Toolset の C++ のアプリに入れ、組めて動くことを見る。手元の PC には Visual Studio 2022 しか無いので、GitHub の runner で行う
   - どの runner の image に新しい Toolset があるかを GitHub の公式の一覧で調べ、image の名前と MSVC の版を結果に書く
   - `NativeToolkit.CApi` を C のアプリに入れて組む確かめも、同じジョブで行う。W2 で、依存のパッケージのせいで C のアプリだけが組めなくなることがあった
   - Mac の側の推奨は、1 回で終わらせず、2 の CI に残すこと。理由: 新しい Toolset も依存のパッケージの版も、これから何度も変わる。ほかの確かめと同じく、push の前にワークフローを利用者に見せる

P5 の Mac の側の推奨は、**まず GitHub の runner で試し、流せた機能だけを runner に移し、残りは今のまま手元の PC で流す**。Windows 11 Pro と Hyper-V の VM は、手元に残った分が負担になったときに考える。理由: 試すのに費用が要らず、流せる機能が分かれば、VM に費用を払うかを事実で決められる。決めるのは利用者。

## 6. W5: 配布の形と、配布物

| 項目 | 行うこと |
|---|---|
| N10 | 2 つの nupkg と `dist/<版>/windows/` に `LICENSE` と `THIRD-PARTY-NOTICES.txt` を入れる。nuspec に `<license type="expression">Apache-2.0</license>`。`THIRD-PARTY-NOTICES.txt` に Windows の章を足す: **バイナリの中に入るもの**だけを書く（C++/WinRT、Windows App SDK の部品など）。何が入るかはリンカーの出力で確かめ、推測で書かない |
| N12 | PDB を残す。DLL と、静的ライブラリの Release・Debug の 3 つについて、`/Zi` と `/Z7` のどちらにするかを決める。PDB と DLL の中に、組んだ PC のホームのフォルダーの道を残さない（DLL は `/PDBALTPATH:%_PDB%`）。`scripts/common/release_assets.py` に Windows のシンボルの zip を足し、DLL と PDB の GUID と Age が合うことを見る |
| 照合 | `check_windows_dist.py` に、ライセンスと、道が残っていないことの検査を足す。iOS・macOS・Android の照合器の `licence`・`paths` が手本。`SOURCES`（配布物が今のソースから作られたかを見る入力の一覧）に、今抜けている `windows/WindowsLibrary/build` と、`LICENSE`・`THIRD-PARTY-NOTICES.txt` を足し、どれを変えても不一致になることを自己テストで見る |
| 静的ライブラリの中身 | `check_windows_dist.py` に、静的ライブラリ（Release・Debug）の中の `.obj` の一覧の検査を足す（2027-01-02、W2 で見つかったこと）。Windows App SDK の全部入りのパッケージが `WindowsMLAutoInitializer.obj` を足しても、テストと照合のどれも見つけなかった。許す名前は、手で書いた一覧ではなく `WindowsLibrary.vcxproj` のソースから作る（ソースを足すたびに直さずに済む）。`.lib` は Python で読み、`lib.exe` を呼ばない（Mac でも流せるように）。知らない `.obj` を 1 つ足した写しと、1 つ抜いた写しの両方で落ちることを自己テストで見る |

設計は [段階 5 の設計](../designs/2026-12-29-stage5-distribution-design-v2.md)の H4〜H6 と 4 章。

その後、次の順に行う:

1. Mac の側が直したガイドを取り込み、`python scripts/windows/check_manual_c_examples_windows.py --require-compile` を流す
2. ふつうの構成と ASan の構成で全件を流す。基準（`test_windows.baseline.json`）を取り直す案を、増えた件数・減った件数と理由を付けて返し、許可を得てから取り直してコミットする
3. `scripts/windows/build_windows_library_dll.ps1 -Configuration release -LibraryVersion 3.0.0 -ReleaseVersion 1.16.0 -Package` で `dist/1.16.0/windows` を組む（始める前に利用者の許可を得る）。`python scripts/windows/check_windows_dist.py` が通ること
4. **ここから先は `windows/` と `scripts/windows/` を変えない。** ふつうの構成と ASan の構成で全件を流し、`build/test-records/` に 2 つの記録を取る。基準の更新もソースの変更に数えるので、2 より後に取った記録だけが使える
5. Mac に渡すもの: 2 つの記録と、`build/symbols/1.16.0/windows/` の PDB（どちらもコミットしない。渡し方は利用者に尋ねる）。Mac の側は、記録が有効なこと（`python3 scripts/common/test_record.py status`）と、PDB と DLL が合うことを確かめて返す
6. 4 の後で Windows のソースが変わったら、3 からやり直す

## 7. 結果の書き場所と、返すもの

- 結果: 新しいファイル `artifact/topics/sdk-maintenance/results/<日付>-stage-w-windows.md`。段ごとに節を足す
- 項目の表、作業の記録、README、ガイド、移行の手引きは Mac の側が直す
- 段ごとに返すもの: 流したコマンドの合否・件数・時間、Windows・Visual Studio・MSVC の版、直したものと理由、コミットの番号、動きが変わったもの、尋ねたいこと（推奨と理由を 1 つずつ付ける）
