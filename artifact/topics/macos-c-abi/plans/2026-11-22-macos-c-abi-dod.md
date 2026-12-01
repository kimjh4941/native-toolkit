# macOS の汎用 C ABI: DoD

- 記録日: 2026-11-22
- 企画: `2026-11-22-macos-c-abi-plan.md`、決定: `2026-11-22-macos-c-abi-decisions.md`
- 書き方: 済んだら `[x]` にし、確かめた日と記録（`results/` のファイルと章）を 1 行で添える。経過は書き足さない（作業の記録に書く）

## 企画と決定

- [x] この企画（plan・decisions・dod）のレビューで区分 A が 0 になっている（2026-11-22。Claude と Codex の 2 者で 3 回。`reviews/2026-11-22-macos-c-abi-plan-review-v1〜v3.md`）
- [x] D-1〜D-24 を決める（2026-11-22。D-21 のほかは推奨のとおり、D-21 は利用者の案（15 は VM の 15.8.3、26 はこの Mac））
- [x] 条件付きの決定（D-4・D-6・D-7・D-8・D-24）を、1a-前（決定の文書の 8.2）の結果で 0e の前に確定している（2026-11-23。推奨のとおり、D-8 は A'。作業の記録の 6.1）
- [x] 0e・0f の後に 1a-6 の測り（出し方 A のまま）を流し直し、Dialog の間のほかの完了と取り消しの振る舞いが 0e の前と変わっていない（2026-11-29。`7bcbd341`・`a2c52944`・`1a38052b` を 15・26 の VM で各 2 回。表示前の失敗だけが 0e で意図して変わった。`results/2026-11-29-macos-c-abi-1a6-remeasure-plan.md` 6 章、`results/2026-11-29-macos-c-abi-stage0f-working-notes.md` 10 章）
- [x] `agent-rules/device-testing.md` に macOS の節（D-23）があり、0a の前に書いた（2026-11-22）

## テストをそろえる（段階 0）

- [ ] 段階 0a のスパイクで、XCUITest と人の確認の分担を確定する（`common.md` の例外にした項目は理由を記録している）。D-21 の VM が使えるかも確かめた
- [ ] Clipboard / Dialog / Notification / Share のすべてにサンプルの UI テストがあり、通知のクリックからのコールドスタートを含む（段階 0c。UI テストの設計書の 95 件。コールドスタートは NC1〜NC3。26 で保留したテスト（`MAC_DEFERRED_TESTS`）は、26 の VM の U-30 の適格性の段の結果で解くか、理由つきで 26 の VM の基準の `excluded` に記録している。2026-11-28 の D-21 の見直しで、この Mac の保留から 26 の VM の保留に移した）
- [x] `scripts/test_mac.sh` があり、私物に触れるテストを区分で選び（宣言の正しさを照らし）、この Mac では UI テストを選ばない（選ぶ指定を拒む。単体テストは毎回の許可を求める）。今のコードの結果を D-21 の環境（2026-11-28 の見直しの後: 15 の VM と 26 の VM）で、VM ごとの基準として記録している（段階 0d。15 の VM の基準と 26 の VM の基準）（2026-11-29。15 の VM は `92b48486` の前の `ab0bb969` で 448/448、26 の VM は `92b48486` で 451/451（N24・NC3 は `macDeferred` で除いた）。`results/2026-11-23-macos-c-abi-stage0d-working-notes.md` の 33・34 章）
- [x] `UnityMacPluginTests` の 75 件を 0e の前に一度流し、結果を `results/` に保存している（D-22）（2026-11-29。26 の VM で `7bcbd341` の木から 75/75。`results/2026-11-29-macos-c-abi-unity-mac-plugin-tests-before-0e.md`）
- [x] `MacLibrary` とサンプルが Swift 6 の言語モードと strict concurrency complete で、警告が 0（段階 0e・0f。UI テストのターゲットは D-14 の例外）。公開 API の差分を `results/swiftinterface/` に記録している（2026-11-29。Xcode 26.6・26.3 でエラー・警告 0。`results/swiftinterface/` に 0e の前・後・0f の後。`results/2026-11-29-macos-c-abi-stage0e-working-notes.md`、`...-stage0f-working-notes.md`）
- [ ] 0e〜0g と 1b の前後で、サンプルの UI テストの結果が変わらない（変えたテストは理由を記録している）（0e〜0g の分は 2026-11-29 に確かめた: 15 の VM と 26 の VM の全件で 0d の基準との changed 0。`results/2026-11-29-macos-c-abi-stage0g-working-notes.md` 8 章。1b の前後は未）

## Swift の API（段階 1）

- [ ] 段階 1a のスパイクで決定の文書の 8.2 を確かめる。本物の Unity の macOS の release ビルドで、雛形を呼び、起動の中で delegate を入れ、通知のクリックからのコールドスタートを受けている
- [ ] UI テスト・C ABI（2 部）・Swift の API の設計書を書き、別のモデルのレビューを通す（UI テストの設計書は 2026-11-23 に決定。レビュー v1〜v5、v5 で区分 A が 0。**Swift の API の設計書（`designs/2026-11-30-macos-c-abi-swift-api-design.md`）と C ABI の第 1 部（`designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`）は 2026-11-30 に決定**（Claude と Codex のレビュー v1・v2。v1 の致命的な 5 件を直し、v2 で致命的 0 になって閉じた。`reviews/2026-11-30-macos-c-abi-design-review-v1.md`・`-v2.md`。SW-1〜SW-26 と MP1-1〜MP1-22 は推奨のとおりで、測ってから確定する条件付きのものがある）。C ABI の第 2 部はまだ）
- [ ] 1.2 のロジックがすべて `MacLibrary` にあり、ブリッジのテストのうち移すロジックに当たるものを書き直して通している（段階 1b）
- [ ] Dialog のヘルプで完了が 2 回来ない。Dialog のテストがある
- [ ] ログに秘密の値が出ない（`mac.md` に規則があり、テストで確かめる）
- [ ] 通知の delegate が前の delegate に転送し、ホストの通知が壊れない。起動の終わりまでに入れる関数でコールドスタートのクリックが届く（段階 1b のテストと 1a / 2c の Unity）
- [ ] bundle の無いプロセスで通知の関数が落ちずにエラーを返す
- [ ] 1.x（1.14.0 のサンプル）から 2.0.0 への更新のテストで、予約した通知・category・表示中の通知が壊れない（起動したコピーの道を記録している）
- [ ] 同じ main の回に続けて出した 2 つ目の表示（Dialog・ファイルのパネル・Share）にも、完了がちょうど 1 回来る（iOS の SH-13 に当たる）。Dialog が開いている間のほかの機能の完了と取り消しが、D-8 で決めた契約のとおりに届く（1b の後に Swift の経路で、2b の後に C の入口で）
- [ ] Xcode 26.6 で組んだ dist の `MacLibrary` の swiftinterface を、利用者の下限の Xcode 26.3 で読める（`import MacLibrary` で組める）
- [x] 理由の申告が要る API を使っていない（1b の終わりの棚卸し。使っていたら D-18 を決め直す）（2026-11-29。ソース・組んだ binary の記号・クラスの参照・文字列のどれにも 0 件。D-18 は決め直し不要。`designs/2026-11-30-macos-c-abi-swift-api-design.md` 8.8、`results/2026-11-30-macos-c-abi-stage1b-working-notes.md` §8）

## C ABI（段階 2）

- [x] `MacLibraryCApi` が企画 6 章の振る舞いの集合をすべて公開している（2a の機械照合）（2026-11-30。`check_c_abi_contract_mac.py --require-compile --require-complete` で 104 of 104、10 章の BH 9・CM 4・EV 3・RG 3・PR 3 に OP がある。`81d8f9fb`。`results/2026-11-30-macos-c-abi-stage2-working-notes.md` の 2.2・10.3）
- [x] `check_mac_dist.py` の全項目（企画 7.3）が通る。公開シンボルが `ntk_*` だけで、capi が Swift のモジュール・interface・ヘッダーを配らず、版付きの構成の symlink があり、両方のアーキテクチャの minos が 15.0 で、署名が D-18 のとおり（照合と変異は済み: `dist/1.15.0` で 20 項目すべて OK（2026-12-01 にも取り直した）、自己テスト 67 件。`67e5be6c`・`8d16a089`・`6df46382`。作業の記録の 13.3・13.5・13.10・13.12。`b0a5ad76` の前に組んだ `dist/1.15.0/mac` は、2026-12-01 に `7f783ed9` の木で組み直し、20 項目すべて OK、`--library` も 104 の記号で FAIL 0、capi の `strings` に `b0a5ad76` の状態の名前がある（作業の記録の 13.14））
- [ ] sandbox の C のホストで、ファイルのパネルの結果のパスを後から読めること、そのファイルを非同期の Share に渡せることを、最後の dist で確かめている（決定の文書の 8.6 の契約）（smoke の `panel-share` は作った（`0c9b8d90`）。人か UI テストが要るので**リリースの前**に回した（2026-11-30、親の決め。作業の記録の 13.8 の 3・15.2））
- [ ] macOS 15.8.3 の VM と macOS 26 の VM（26 の最新。2026-11-28 の D-21 の見直し）でサンプルの単体テスト・UI テストが通り、この Mac で組んだ dist の smoke（と、流せるなら C ABI のテストの束）が動く。確かめていない範囲（15.0〜15.8.2）と、macOS 27 は対応予定であることを、マニュアルとリリースの記録に書いている（サンプルと `MacLibrary` は済み: 2026-12-01、`6474110c` の木で 26 は 665 件・15 は 662 件すべて通り、基準を取り直した（前の基準との changed 0、意図して消した 10 件は許しの表）。`b624eed0`。smoke は `dist/1.15.0` で両 VM・26.6 と 26.3 で組んだ物とも 19 項目すべて PASS。C ABI のテストは下の行。作業の記録の「2b の最後の全件と基準」の 2 回目。組み直した dist の smoke も、両 VM・26.6 と 26.3 で組んだ物とも 19 項目すべて PASS（「2b の最後の全件と基準」の 4 回目）。**未の理由**: マニュアルとリリースの記録は段階 4 とリリース）
- [x] `ntk_notification_install` が、main から呼ぶと戻る前に delegate を設定し終え、main 以外からは同期のエラーを返す（2026-12-01。`NotificationInstallTests`（8 件）と `HostlessProcessTests` の `WRONG_THREAD` が両 VM の `--capi` の 4 つの型で通った。変異 `05-no-wrong-thread` で両方が落ちる。`93d4f4cc`・`cd28703e`。作業の記録の 3・4、「2b の最後の全件と基準」の 2 回目）
- [x] smoke が dist の 2 つの xcframework だけで組めて、arm64 と Rosetta の x86_64 で動く。利用者の下限の Xcode 26.3 でも組める。Hardened Runtime と sandbox の組み合わせ（企画 7 章）で起動する（`dist/1.15.0` では済み: 2026-12-01、26.6 と 26.3 で 5 変種を組み（55 項目すべて PASS）、15 と 26 の VM で arm64・x86_64 の 19 項目すべて PASS（`hardened` は Library Validation で拒まれるのが期待どおり）。`0c9b8d90`・`30a6a18c`・`d2a2b41e`。作業の記録の 13.4・13.11・13.13、「2b の最後の全件と基準」の 2 回目。組み直した dist（13.14）でも `build` は 26.6・26.3 とも 55 項目 PASS、`run` は両 VM で 19 項目すべて PASS（4 回目）。同じ Team の正の例も 2026-12-01 に済み: 利用者の許可を得て開発用の証明書で写しを署名し直し（same Team: yes）、両 VM で `hardened-team` が arm64・x86_64 とも loads と steps PASS（作業の記録の 13.15）)
- [x] 照合のスクリプト（`check_c_abi_contract_mac.py`、`check_manual_c_examples_mac.py`、`check_mac_dist.py`）が通り、Windows・Android・iOS の照合も通る。照合の自己テストが、規則を 1 つずつ壊すと落ちる。`IosLibraryCApi/Common` と `MacLibraryCApi/Common` の写しの一致を照らしている（2026-12-01。`check_c_abi_contract_mac.py --require-compile --require-complete --library` は FAIL 0（受け口のログの監査 `logs` と D-11 の `objc` を含む。`a4564cf3`）、`check_manual_c_examples_mac.py` は例が無いので SKIP（段階 4 で例を書く）、iOS・Android・Windows の照合の出力は変わらない。変異: 照合の規則 36 か所、`check_mac_dist.py` の自己テスト 67 件。写しの照合は TB-2 から OK。`9997ff97`・`e0ff4ebb`・`48ed796a`。作業の記録の 2.2・2.3・4.2・13.5・13.10、`reviews/2026-11-30-macos-c-abi-stage2a-review.md`。`check_android_dist.py 1.15.0` の `manual` の 1 件の FAIL はマニュアルを作る段階 4 で解ける）
- [x] C ABI のテストが通常・ASan・TSan で通る（企画 7.4）。足したテストは、守る対象を壊すと落ちることを確かめている（2026-12-01。`30a6a18c` の木で、15 と 26 の VM の通常・ASan・TSan・Rosetta の x86_64 の 4 つの型とも 309 件すべて通った。sanitizer の報告、`NTK-LATE-CALLBACK`・`AFTER-RELEASE` は 0。変異 6 つ（release を 2 回、完了なし、エラーの番号、取り消しをライブラリに届けない、`WRONG_THREAD` なし、`NULL` の読み出し）で、どれも確実の欄の試験が落ちた。UI（12.2）は `19a412fe` で 26 が 29 件・15 が 28 件すべて通り、基準を取った（`7f783ed9`）。作業の記録の 11・14、「2b の最後の全件と基準」の 2 回目・3 回目）
- [ ] `unity-native-plugin` が、版の固定（次の dist の前）と、完全一致の探索・development ビルドの埋め込み・symlink を保つコピー（2b で dist を置く前）を入れ、2c で C ABI を呼ぶ形に移り、macOS のテストを通している（別リポジトリ）（前半の 4 つは向こうの `feature/UNT-15` の `cbdf82c`・`3a337d8` に入っている（読むだけで確かめた。向こうの既定のブランチには無い）。作業の記録の 13.6。利用者の決め（2026-12-01、見直し）: 4 つは向こうの `feature/UNT-15` の上で 2c と一緒に向こうの main に入る（向こうの利用者の決定）。順番は iOS の 1.14.0 と同じく、2c が済んで向こうから合図が来たら、こちらの main とタグ `1.15.0` を先に入れ、すぐに向こうが続く（向こうのリリースの照合は `VERSION.txt` の版のタグが要る）。その間に向こうの main が `dist/1.15.0` を拾うのは隣に並べて組む開発の場合だけで、mac はエラーを出して 1.3.0 のまま進む（向こうの説明）。**未の理由**: 2c は利用者の指示で行わない（依頼も知らせも送っていない）。作業の記録の 15.2）
- [ ] 最後の dist で、パッケージ → git の URL で入れた `PackageCache`（Package Manager は symlink を落とす）→ AssetDatabase → 書き出し（コピーの後に作り直す）→ 最後の `.app` で framework が symlink を持ち、署名し直されて `codesign --verify` が通る。backend（Mono / IL2CPP）・Unity の版・アーキテクチャごとの表で、コールバック・`release`・GC を挟んだ寿命・通知の起動を確かめている（2c。利用者の指示で行わない。作業の記録の 15.2）

## 片付けとドキュメント（段階 3・4）

- [ ] `UnityMacPlugin` がリポジトリに残っていない（プロジェクト、スクリプト、README、ルール、`dist/` の新しい版）
- [ ] マニュアルの macOS の節に C ABI と 2.0.0 の移行ガイド（署名し直しと Hardened Runtime の注意を含む）があり、3 言語で一致している
- [ ] C ABI の Doxygen が `docs/<リリース版>/mac` にある

## 確かめないと決めたもの

- Developer ID での署名と公証（Apple Developer Program の登録が要る。D-18）。署名し直しは開発用の証明書と ad-hoc で確かめる
