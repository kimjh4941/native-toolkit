# 機能を足す前の整備 — 記録

- 2026-12-12 に README から移した（段階 3）。中身は変えていない。今の状態と順番は [README](../README.md)
- 決定・作業・見つけたことは、日付を付けてこのファイルの末尾に足す（README には書き足さない）

## 記録

- 2026-12-06: 棚卸しと順番を書いた。Windows のビルドとテストはこの Mac ではできない（`scripts/windows/test_windows.ps1`、windows-architecture 7.4）ので、H と I は Windows の機械が使えるときに行う
- 2026-12-06: 新しい項目 N1〜N23 を調べて書いた（上の節）。
- 2026-12-06: 段階 1 を行った。`manual-integrity` を完了にした（1.13.0・1.14.0・1.15.0 を `verify_manual.sh` で比べ、画像は 1.15.0 の `a3a5a1b9`・`c3be5aac`、アンカーは 1.12.0 で 0 になったと確かめた。規則とスクリプトに古い除外は残っていない）。`migration` の頭に今の状態の表を足し、状態を「一部対応」にした（Windows の C++ 標準は D-2 で C++20 に済んでいた。残りは Windows の Toolset・SDK の移行先と baseline の仕組みの要否）。`memory-sanitizers` の状態の語を「一部対応」に合わせた。`artifact/README.md` のトピック一覧を 1〜2 文の要約に縮め、経過を書き足さない決まりを足した
- 2026-12-12: develop を `ffd1227d` に進めた（Windows の入口の決定 `6140ab1d`、OS をまたぐ共通の C ABI を作らない決定 `df2002ce`、新しいトピック agent-interface）。I から入口の検討を外した
- 2026-12-12: scripts/ を OS ごとのフォルダー（`android/`・`ios/`・`mac/`・`windows/`・`common/`、それぞれに `baselines/` と `tests/`）に分けた（利用者の決定: OS ごと、パスは書き換える、古いものは消す）。ファイル名は変えない（2 つの OS の Python のモジュールの名前がぶつからないように。記録が名前だけで引けるように）。例外は macOS のビルドで、`build_xcode26_library_xcframework.sh` を `build_mac_library_xcframework.sh` にした。消したもの: `build_xcode16_library_xcframework.sh`、日付付きの古い基準 9 個（初めに 8 個と伝えたのは数え違い）。参照は 289 ファイルの 1,177 か所を機械で書き換えた（artifact/ を含む）。書き換えないもの: dist/・docs/・版のマニュアル・生成した Doxygen・基準の JSON（記録）、dist の照合がバイトで比べる公開 C ヘッダー（17 ファイル）、UI テストのランナーがハッシュを固定している ios/・mac/ のソース（21 ファイル。`LegacySampleApp.swift` が固定に掛かった）、Windows のビルドの入力 2 つ（`SOURCE-HASH.txt` に掛かる）。これらのコメントの古いパスは、その OS を次に直すときに合わせる
- 2026-12-12: 自己テストを 1 つのプロセスで流すと、`test_mac_ui_runner.py` が読み込みで差し替える `subprocess.Popen` が漏れ、544 件の失敗と 4 件のエラーになっていた（README の流し方のまま。移動の前から）。ファイルごとに別のプロセスで流す `scripts/common/test_scripts.sh` を足した。移動の前のファイルごとの結果は 1,477 件中 1 件の失敗で、それは古くなった自己テスト（`test_check_manual_c_examples_mac.py` が「最新のマニュアルに macOS の C ABI の節が無い」ことを前提にしていた）だったので、1.14.0 に固定して直した
- 2026-12-12: 本物の木に対する照合: 4 OS の `check_*_dist.py 1.15.0` は Android・iOS・macOS が通り、Windows は `source` の 1 項目が落ちる（ビルドの入力の `scripts/nuget` とビルドスクリプトを動かしたので、パスを含むハッシュが `dist/1.15.0/windows/SOURCE-HASH.txt` と合わない。Windows の機械で組み直すまで続く。扱いは利用者に尋ねる）。C ABI の照合 4 つ、C++ の API の照合、マニュアルの C の例の照合 4 つ、`check_sample_app_inputs.py`、`verify_manual.sh 1.15.0` は通った。`check_design_consistency.py` は移動の前後で出力が同じ
- 2026-12-12（利用者の決定。どちらも推奨のとおり）:
  - Windows の dist の照合の `source` の 1 項目は、次に Windows の機械で組み直すまでこのまま落ちる形で置く。出荷した 1.15.0 には影響しない（`dist/` は変えていない。タグ `1.15.0` の木では同じ照合が OK）。次の版で Windows を組み直さずに 1.15.0 の写しで出すなら、組み直すか照合器に例外を教える必要がある
  - macOS のランナー（`mac_ui_runner.py` の `summary --save-baseline`）は、置き換える前の基準を `baselines/` に日付の名前で残すのをやめ、その回の出力フォルダー（`--results` の隣。`mac/MacLibraryExample/build/test_mac/<回>/`、git は無視する）に写す形にした。コミットした基準は git の履歴に残る。自己テストも結果の側を別のフォルダーに分け、`baselines/` に写しが増えないことを確かめる形にした（`test_mac_ui_runner.py` 295 件、変異の 7 件が通った）。iOS のランナーには同じ作りは無い
- 2026-12-12（利用者の決定）: 項目 K（マニュアルの Web 化と仕様の 3 つの層）と L（artifact の流れ込みを止め、完了したら畳む）を足した。L の流れ込みを止める部分は段階 2 で B と一緒に行う。K の順番は、版・言語・源の置き場所と公開先を決めてから入れる。L の畳む部分は K の仕様のページができてから（同じ日に見直し: 最終版を残す形にしたので K を待たない。下の L の直しの記録）。判断の基準は長期の運用（機能・OS・版が増えても保てるか、手で保たなくても腐らないか）
- 2026-12-12（利用者と確かめた）: L の初めの案（1 文書 1 ファイルで上書き、作業メモ・コードの写しをコミットしない）は記録が失われるので直した。コミットの間の改訂、squash のマージで消える途中のコミット、照合器が artifact の設計書の付録と swiftinterface を読んでいること、spike のコードがほかに無いことによる。直した形は上の L の行
- 2026-12-12（利用者の許可で `gh api` を使って変更）: GitHub のリポジトリの設定で squash と rebase のマージを止め、merge commit だけにした（L の前提、N6 の一部）。`develop` の保護、secret scanning などの N6 の残りはまだ
- 2026-12-12（段階 2 の書き換え、レビューの前）: `common.md` に「エラー処理」と「C ABI の受け口」「機能を足すときに C ABI で要るもの」を置き、Bridge と `(Bool, String?)` を前提にした記述を 1.15.0（OS ごとのライブラリ 2.0.0）の形にした。新しい callback は型付きの結果（Swift の `Result<T, DomainError>` など）を渡す（利用者の決定）。`ios.md`・`mac.md`・`index.md` と、design-feature・implement-feature（結果の雛形を含む）・review-document・review-implementation-feature・design-sample-app・implement-sample-app・review-implementation-sample-app のワークフローを合わせた。L の運用は `artifact/README.md` の「文書の残し方と畳み方」と `index.md` に書いた
  - 見つけて直した 1b の漏れ: `build_windows_library_dll.ps1` が移す前の `scripts\check_windows_dist.py` を呼んでいた（リリース用の組み立てでソースのハッシュの記録が落ちるところだった。Windows の機械では未確認）。macOS の変異の 1 件が移す前の `scripts/` を指していた。ほかは説明の文字
  - 残り: `scripts/common/check_design_consistency.py` に 1.x の設計書向けの検査（`Bridge endpoint` の件数、`BridgeError` の 13xx の帯）が残る。新しい設計書では SKIP になるだけで害は無いが、C ABI の形の検査は無い。K で照合器の正本を移すときに合わせて直す
- 2026-12-12（段階 2 のレビュー）: サブエージェント（事実の照合）と Codex（食い違い・記録の運用）の 2 本。A 5 件・B 15 件ほどをすべて直し、A が残らないので閉じた。新しく N24（iOS・macOS の Clipboard の C ABI の受け口を型付きの callback へ）を立てた。1 つの OS だけに機能を足すときのエラー番号の表の扱いは未決で、K で決める。記録の運用は、K を待たずに畳める形に見直した（前の記録に書き足した）
- 2026-12-12（段階 3）: 大きい README（ios-c-abi 164 KB、android-c-abi 108 KB、windows-architecture 51 KB、migration 36 KB、この README 25 KB）を状態とリンクだけにし、章は番号と中身を変えずに `plans/`・`results/` へ移した。移した中身が元と同じことは機械で照らした。Android と iOS の C ABI の照合器は README の 6 章を読んでいたので、読む先を企画のファイルに変えた（自己テスト 9 ファイル、実際のリポジトリで 3 つの照合器とも FAIL 0）。`artifact/README.md` に「README に書くもの」、リリースのチェックに README の大きさ（20 KB 以下）を足した。`topic-document-size` は完了。前からあった `manual-integrity` の切れたリンクも直した

- 2026-12-12（段階 3 のレビュー）: 別のエージェントが、元の README の行がすべて残っていること（4 トピックとも、頭に足した部分を除き元の連続した範囲と一致）、「章の行き先」の表が正しいこと、3 つの照合器の出力が分ける前の状態と一字一句同じこと、相対リンク 102 本が辿れることを確かめた。A は 0。B 1 件（項目のファイルの N16 が README の行番号を指していた）と C 2 件（相対リンクを書き換えたことの注記、表の見出しの名前）を直した
- 2026-12-12（利用者の決定）: 順番に 4b（完了した 3 つの C ABI の課題を畳む）と 5（K、マニュアルの Web 化）を入れ、F・G 以降を 1 つずつ後ろにした。K は F・E・J より先（どれも K の形に合わせるため）、D と畳む作業の後（D は K の材料になり、畳むと仕様のページを書く元の最終版を読み違えないため）
- 2026-12-12（段階 4、D）: iOS（19）・macOS（30）の終わりの記録の 3 章と android-c-abi の小さな残り（2）の 51 件を、閉じる 21・移す 20・利用者の決定 10 に分けた。決定の 10 件は 5 つの質問にまとめ、利用者が 5 つとも推奨のとおりに決めた。新しい項目 N25〜N29 を立て、K に画像の扱いを書き足した。表と決定は [段階 4 の仕分け](2026-12-12-stage4-triage.md)。終わりの記録は書き換えない
