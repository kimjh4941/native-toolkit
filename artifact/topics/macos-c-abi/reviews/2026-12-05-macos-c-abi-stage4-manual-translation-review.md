# 段階 4 のマニュアル（日本語・韓国語の訳）のレビューの結果

- 日付: 2026-12-05
- 対象: `c3be5aac` で訳した `manual/1.15.0/{index,dialog,notification,share,clipboard}.{ja,ko}.md` の macOS の部分。原文は `a3a5a1b9` の英語版
- レビューした者（どれも読むだけ）: 3 本。言語ごとに読む人を分け（ja と ko は前例も違う）、技術的な意味のずれは別のモデルで見るため
  - Claude のサブエージェント（ja）: 意味のずれ・技術的な誤り・リンク・iOS の節との用語と文体・コードブロック
  - Claude のサブエージェント（ko）: 同じ観点
  - Codex（両方の言語。技術的な意味、アンカー、コメント以外のコードだけ）
- 判定: Codex A 0・B 0。Claude ja A 0・B 3・C 8。Claude ko A 0・B 4・C 10。A がないため、B をすべて直して閉じた（2 回目は行わない）

## 指摘と対応

| ID | 重さ | 問題 | 対応 |
|---|---|---|---|
| ja B1 | B | 「it may still be applied」を「後で適用される」と時を限った（3 か所） | 「それでも反映されている可能性がある」に直した |
| ja B2 | B | 起動時の応答の定義が、条件に合う応答を選ぶ意味に読めた | 「最初の応答。ただし…の場合に限る」に直した。iOS の節は「以前の delegate に転送された応答が起動時の応答になることはない」の文が続くため触らない |
| ja B3 | B | 「ラン ループ」の誤字 | 直した |
| ja C3〜C8 | C | entitlement の表記、「呼び出し側のもの」、「その登録」の指すもの、「この Mac のみ、です」、「ライブラリが閉じます」、コメントの「0:」 | 直した（C4 は iOS の節の同じ文も揃えた） |
| ja C1・C2 | C | 「Share 機能」を「共有機能」に / clipboard の見出しを iOS の訳語に | 直さない。「Share 機能」はページ名。見出しを変えるとアンカーが変わり、英語の API 名として残すのは不都合がない |
| ko B1 | B | `applicationDidFinishLaunching(_:)` の「이후에」がその中を含まないと読めた | 「안이나 그보다 나중에」に直した |
| ko B2 | B | 「이때」が nil の場合に掛かって読めた | 「뷰를 앵커로 지정하면」に直した |
| ko B3 | B | 引数を調べる順番が、時間の順に読めた | 「`callback` 인수를 검사한 다음, `request`를 검사하기 전에」に直した |
| ko B4 | B | notification のコメント 5 か所だけ「-해 주세요」 | 「-해 주십시오」に揃えた |
| ko C2・C4・C6・C8・C9・C10 | C | share のコメントの用語（윈도・오류・접수된・형태）、「실행 응답」、「바꾼 객체」、「보고 보고」、「그 밖의 결과」、表のセルの文 | 直した |
| ko C1・C3・C5・C7 | C | clipboard の依頼の語尾、accepted・foreground・remove の訳の揺れ | 直さない。丁寧さの段階は同じで、意味は変わらない |

- 確かめ: 直した後に `verify_manual.sh 1.15.0`（失敗 0・警告 0）と `check_manual_c_examples_mac.py 1.15.0 --require-examples --require-compile`（headers・coverage 104・symbols・parity・compile 17 例がすべて OK）
