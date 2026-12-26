# Windows 端末の agent への依頼（段階 7 の E を取り込む）

- 日付: 2026-12-19
- 読む人: Windows 端末で項目 H（AddressSanitizer）を進めている agent。[前の依頼](2026-12-14-windows-agent-tasks.md)を読んでいる前提で、そこに足すことだけを書く
- 依頼: 作業 3（H の中で E を取り込み、組み立てとテストで確かめる）と、作業 4（利用者の合図の後で、1.16.0 の Windows の配布物を組む）。この順に行う
- **作業 4 は保留（2026-12-27、利用者の決定）**: 作業 3 は済んだ。Windows の直しは最後にまとめて行い、配布物はその後に 1 回だけ組む。版も変わる見込み。そのときに新しい依頼文を出すので、この文書の 3 章は始めない（[残りの計画](2026-12-27-remaining-maintenance-plan.md)）
- 決まり: 前の依頼の 4 章（止まって尋ねること、行わないこと、書かないこと、ブランチの出し入れ）がそのまま当てはまる

## 1. 何が変わったか

Mac の側で、`feature/NTKIT-20` に段階 7（E）が入った（`d771c219`〜`fb82254a`。設計は [E の設計 v2](../designs/2026-12-19-stage7-e-design-v2.md)、結果は [E の結果](../results/2026-12-19-stage7-e-result.md)）。Windows に関わるのは次のとおり。

| 変わったもの | 中身 |
|---|---|
| 公開ヘッダー（`windows/WindowsLibrary/include/NativeToolkit/*.h`、`windows/WindowsLibraryCApi/include/NativeToolkitC/*.h`） | コメントだけ（宣言すべてに説明、N33・N34 の直し、設計の番号を消した）。Mac で、1.15.0 のタグとコメントを除いて比べ、残る差分が版の行だけであることを確かめた |
| 版 | ライブラリは 2.0.1（`NativeToolkitC/Common.h` の `NTK_VERSION_PATCH 1`・`NTK_VERSION 0x020001`、`BuildStamp.h` の `NATIVETOOLKIT_VERSION_PATCH 1`、2 つの Doxyfile）。製品の版は 1.16.0。`.rc` と nuspec の版は変えていない（組み立てのスクリプトと `nuget pack -Version` が書き直す） |
| 照合 | `check_c_abi_contract_windows.py` と `check_cpp_api_contract.py` に「design numbers」の検査が増えた（公開ヘッダーに `OP-13` のような設計の番号があれば FAIL。`UTF-8` は除く）。自己テストも増えた |
| 動き | 変えていない。Windows の予約の警告のログ（`WarnIfOutsideDeliveryWindow`）は条件が誤っているが、1.16.0 では触らない（N4 で直す） |

## 2. 作業 3: E を取り込んで確かめる

1. H の作業ブランチに `git merge origin/feature/NTKIT-20` で取り込む（rebase・squash・force push はしない）。ぶつかったら、どちらを採るかを利用者に尋ねる
2. 照合 2 本: `python scripts/windows/check_c_abi_contract_windows.py` と `python scripts/windows/check_cpp_api_contract.py`。FAIL 0 が合格
3. 照合の自己テスト: `scripts/common/test_scripts.sh windows`（または同じ 2 本の `windows/tests/test_check_*.py`）
4. ガイドの C の例が組めること: `python scripts/windows/check_manual_c_examples_windows.py --require-compile`（Mac には MSBuild が無く、組めるかを見ていない）
5. ふつうの構成と ASan の構成で組み、全件のテストを流す（前の依頼の 1 章の「テストが PC に触れること」のとおり、流す前に利用者に知らせて許可を得る）。基準（`test_windows.baseline.json`）は取り直さない
6. 版が 2.0.1 になったことで止まる所があれば、直さずに知らせる（Mac では、版を 2.0.0 に固定していたテストとランナーがいくつか止まった。Windows のテストは版をヘッダーのマクロから読んでいるはずだが、確かめていない）

合格: 1〜5 がすべて通る。H の合格の条件は前の依頼の 3 章のまま。

## 3. 作業 4: 1.16.0 の Windows の配布物（保留。始めない）

H と E が両方 `feature/NTKIT-20` に入ったら（H の PR のマージは Mac の側で、利用者の許可を得て行う）、利用者が合図する。それまでは行わない。

1. 合図の後の `feature/NTKIT-20` から、新しい作業ブランチを切る
2. `scripts/windows/build_windows_library_dll.ps1 -Configuration release -LibraryVersion 2.0.1 -ReleaseVersion 1.16.0 -Package` で `dist/1.16.0/windows` を組む（`dist/` を変えるので、始める前に利用者の許可を得る）。前の依頼の 5 章で後に回した、このスクリプトの 1.16.0 での確かめもここで行う
3. `python scripts/windows/check_windows_dist.py` が通ること（`source` が今のソースと合うこと）
4. この後で Windows のソースが変わったら、配布物を組み直す

## 4. 結果の書き場所と、返すもの

| 作業 | 書き場所 |
|---|---|
| 3 | H の結果（`artifact/topics/memory-sanitizers/results/<日付>-windows-asan-result.md`）に「E の取り込み」の節を足す |
| 4 | 新しいファイル `artifact/topics/sdk-maintenance/results/<日付>-windows-dist-1.16.0.md` |

利用者には、前の依頼の 6 章と同じ形で返す（流したコマンドごとの合否・件数・時間、Windows と Visual Studio・MSVC の版、直したものと理由、コミットの番号、尋ねたいことと推奨）。sdk-maintenance の README と項目の表は Mac の側だけが直す。
