# agent 向けの入口（CLI・MCP・文書）

- 記録日: 2026-12-08（2026-12-10 に OS の公式の道具と、スキルを配る案を追記）
- 分類: アーキテクチャ（利用者としての agent）
- 状態: 企画中（方向の案を話した段階。決定はまだ無い）
- 関連: `agent-rules/coding-rules/common.md`「機能の公開の入口」（OS をまたぐ共通の C ABI は作らない）、`unity-native-plugin` の `artifact/topics/cross-platform-api/README.md`

## 何を考えるか

AI の agent（Claude Code など）が native-toolkit の利用者になる。agent が使いやすい入口として、CLI・MCP・文書をどう持つかを決める。

agent が native-toolkit を使う場面は 2 つある。

| 場面 | agent がすること | 今あるもの |
|---|---|---|
| 組み込むとき（開発時） | 人に頼まれて、アプリ（Unity、C++、Swift など）に native-toolkit を組み込み、正しく呼ぶコードを書く | マニュアル（`manual/<版>/` に機能ごとの英語の Markdown がある）、ヘッダーのコメント、Doxygen |
| 動かすとき（実行時） | agent 自身が、通知を出す、ダイアログで人の判断をもらう、クリップボードを使う | 無い。C ABI はあるが、agent がシェルから呼べる口が無い |

## 方向の案（2026-12-08 の議論）

**CLI と、agent が読みやすい文書を本体にし、MCP は補助にする。**

### 組み込むとき: 文書と、確かめる道具

組み込みで agent がつまずくのは、版ごとの正しい API、OS ごとの約束（どのスレッドで閉じるか、コールバックは何回来るか）、書いたコードが本当に合っているかの確かめである。MCP は文書の検索ぐらいにしか役立たないので、文書そのものを読みやすくするほうが確実である。

- 版を固定した agent 向けの入口の文書（`llms.txt` の形）。どの OS のどのファイルを読めばよいかを示す
- 確かめる CLI（例: `ntk doctor`）。組み込んだ dist の版、同梱物、書き出し関数の数を確かめる。今ある `scripts/windows/check_windows_dist.py` や `scripts/check_c_abi_contract.py` の考え方を、利用者の側で使える形にする

### 動かすとき: デスクトップ向けの CLI

- agent はシェルを使えることが多く、CLI ならどの agent からも同じように呼べる。`--help` を読めば使い方が分かる
- 対象はデスクトップの Windows と macOS。iOS と Android では CLI も MCP のサーバーも動かせない
- agent 向けの作法を最初から守る
  - 出力は JSON
  - 終了コードを固定する
  - エラーには種類と直し方を含める
  - 既定では人に何も聞かない。人の判断を待つのは `--wait` を付けたときだけ
  - どの版かを報告できる
- 最初の範囲は、通知（ボタンを押した結果を返す）と確認のダイアログ。agent にとって一番価値があるのは「長い作業が終わったことを知らせ、人の判断をもらう」使い方のため
- 既にある道具（macOS の `osascript`・`pbcopy`、Windows の `clip`・PowerShell）との違いは、2 OS で同じコマンドと同じ JSON、通知のボタンや入力欄の結果を受け取れること、クリップボードの HTML・画像・履歴を扱えること。ここが弱いと作る理由も弱くなる

### MCP: シェルの無い agent のために、CLI の上に薄く載せる

- Claude Desktop のように、チャットの画面からシェルを使えない環境では、MCP が唯一の入口になる
- MCP の強みは 2 つ。プロセスが動き続けるので通知のボタンを押した結果やクリップボードの変化を受け取れること、ツールの型から使い方が分かること
- 中身は CLI と同じにし、MCP だけにある機能は作らない

### 安全性: agent が利用者なので、最初に決める

- クリップボードの読み取りは、明示的に許可したときだけにする。機密情報が外へ出る道になるため
- ダイアログと通知には、どの agent からの呼び出しかを表示する。人を誤った操作に誘導できるため

## 共通 API の決定とのつながり

CLI と MCP は、Unity に続く binding になる。Godot も入れば 3 つになり、`common.md` に書いた「考え直す条件」（binding が 3 つ以上）に当たる。

ただし CLI は 2 OS の C ABI を呼び分けるだけなので、「共通の仕様は書く、共通の C ABI は作らない」という今の方針のままで作れる見込みである。そのときは、共通の仕様（操作の一覧、意味の約束、エラーの対応、共通のテスト）を `unity-native-plugin` の `cross-platform-api` から native-toolkit の `artifact/` に移し、Unity と CLI の両方が同じ仕様を見る形にする。

## OS の公式の agent 向けの道具（2026-12-10 に調べた）

各 OS は、agent がアプリを開発するための公式の道具を出している。native-toolkit の入口の形を決める材料と、native-toolkit 自身の開発で使うかの判断のために記録する。Web で確かめた時点の情報で、版が進むと変わる。

| OS | 道具 | 状態 | 形 |
|---|---|---|---|
| Android | Android CLI | 2026-04-16 にプレビュー、Google I/O 2026 で 1.0（stable） | 1 つにまとめた CLI に、スキル（Android Skills）と知識ベースを付けたもの |
| iOS / macOS | Xcode の MCP（`xcrun mcpbridge`） | Xcode 26.3 から。Xcode 27（WWDC26、2026 年 6 月）で広がった | 起動している Xcode が出す MCP サーバー。Xcode 27 からは、agent を中に組み込む側（Agent Client Protocol）も兼ねる |
| Windows | winapp CLI（Windows App Development CLI） | 2026-01-22 にパブリックプレビュー。2026 年 11 月の時点でも実験的（v0.8 系）で、GA ではない | CLI に、agent 用のプラグインとスキル（`microsoft/win-dev-skills`）を付けたもの |

確かめた主な点と、確かめられなかった点:

- Android CLI: `android sdk`・`create`・`emulator`・`layout`（UI を JSON で返し、`--diff` で変わった部分だけを返す）・`screen capture --annotate`・`docs`・`skills`（`add` / `list` / `find`）。Compose のプレビューの描画と Journeys は 1.0 で対応。**Windows では `android emulator` が今は使えない**（公式文書）。`android init` は確かめられなかった
- Xcode の MCP: Settings > Intelligence で有効にし、`xcrun mcpbridge` を stdio で起動する。Xcode の起動が要る。`RenderPreview`（SwiftUI のプレビューを画像で取る）と `DocumentationSearch`（Apple の文書と WWDC の書き起こしを引く）を確かめた。公式の条件は macOS 26.2 以上で、Apple Silicon が必須かは公式には確かめられない。ツールの数は 26.3 で約 20、27 で約 53 という報告（二次情報）。ローカライズの編集とシミュレータの UI 操作は確かめられなかった
- winapp CLI: Electron・Rust・Tauri・Flutter・.NET・C++ に対応（`init`・`run`・`pack` で MSIX、署名）。API を調べる、WinUI のコントロールやサンプルを探す、Windows Sandbox で動かす、動いているアプリの UI を調べる、という機能は公式のプラグインの説明にある。`winapp ui`・`find-ui`・`find-api` というサブコマンド名と、画面の録画は確かめられなかった

native-toolkit への示唆: Android と Windows の公式は「CLI ＋ スキル」の形を選び、Apple は「動いている IDE の MCP」を選んだ。この topic の方向（CLI と文書を本体にし、MCP は補助）と合う。

### native-toolkit の開発で使うか（案、2026-12-10）

| 道具 | 推奨 | 理由 |
|---|---|---|
| Android CLI | 導入する | 1.0 で stable。`android docs` は research-feature のワークフローの「公式文書を最優先」と合う。`android layout` はサンプルアプリの確認で、スクリーンショットより確実。Windows ではエミュレーターの操作に使えない |
| Xcode の MCP | Mac の作業で導入する | Xcode に入っていて追加の費用が無い。`DocumentationSearch` が iOS と macOS の調査に効き、ビルドの診断を構造化された形で受け取れる。ツールが多く context を食うので、iOS と macOS の作業のときだけ有効にする |
| winapp CLI | 今は入れない。GA になったら見直す | 実験的でコマンドが変わりうるので、ワークフローや段階 7 の CI を依存させない。主な機能は今の MSBuild・Visual Studio・FlaUI の構成で足りている。例外: Windows Sandbox で動かす機能は、`windows-architecture` の 5.3 の 1（パッケージ化しないアプリの通知の活性化の自動テスト）で、まっさらな環境で AUMID の登録を確かめるのに使えるかもしれない。そのタスクに着手するときに試す |

試す手順の案: Android CLI と Xcode の MCP を入れ、research-feature とサンプルアプリの確認で 1 回使う。効いたら `agent-rules/workflows/` の該当するワークフローに使い方を書く。どの機械で試すかは決まっていない。

### native-toolkit もスキルを配る案

Android（Android Skills）も Windows（`win-dev-skills`）も、公式に agent 用のスキル（Agent Skills 形式の手順書）を配っている。native-toolkit でも「Unity・C++・Swift などのアプリに native-toolkit を組み込むスキル」を配れば、CLI を作るよりずっと安く、利用者の agent にすぐ効く。組み込むときの入口を `llms.txt` だけでなく、スキルにまで広げる。

## 進める順番（案）

1. agent 向けの入口の文書（`llms.txt`）と、組み込み用のスキル。小さく、すぐ効く（2026-12-10 にスキルを足した）
2. デスクトップ向けの CLI。最初は通知と確認のダイアログだけ
3. その上に MCP

組み込むときと動かすときでは、組み込むときから始めるのを勧めた。今の利用者（Unity などのアプリを作る人）がすでに agent に組み込みを頼んでいるはずで、効果がすぐ出るため。

## 決まっていないこと

- どちらの場面から始めるか（推奨は組み込むとき）
- 自分たちで使うためか、製品として出すためか。優先する OS と作り込みの深さが変わる
- CLI を何で書くか。1 つのコードで 2 OS の C ABI を呼ぶか（C・C++・Rust など）、OS ごとに作るか（Windows は C++ API、macOS は Swift API）
- CLI と MCP をどこで配るか（`dist/` に入れるか、パッケージマネージャーか）。版を native-toolkit の製品の版に合わせるか
- パッケージ化しない Windows アプリの通知には AUMID の登録が要る（`windows-architecture` の通知の活性化の修正 c9f4071b を参照）。CLI が自分で登録するか、初回に案内するか
- `llms.txt` を版ごとに置くか、最新だけにするか。マニュアルの 3 言語のうち英語だけでよいか
- 組み込み用のスキルを、どの形（Agent Skills の `SKILL.md`）で、どこから配るか（このリポジトリ、`dist/`、各 agent のプラグインの仕組み）。OS ごとに分けるか、1 つにするか
- Android CLI と Xcode の MCP を、どの機械で試すか
