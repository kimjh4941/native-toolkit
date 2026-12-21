# 段階 7（E）の実装のレビュー

- 記録日: 2026-12-19
- 対象: E の文書の直し（設計 v2 の 6 章「文の正しさ」）。書いたコメントとガイドの文を、実装と公式の文書に照らす
- レビュアー: Codex（モデルは Codex の申告で GPT-6、設定は gpt-6.1-sol。読むだけ）。OS ごとに 1 本、合わせて 3 本。事実をソースに照らす観点だけなので、サブエージェントは立てなかった
- 回数: どの OS も 1 回。直した文は、指摘が挙げた実装の箇所を読んで書いた。直した後に A が残らず、残りは致命的でない（私物・秘密・基準を壊さない）ので、2 回目は行わない（`agent-rules` のレビューを閉じる決まり）
- 反映したコミット: Android `d771c219`、iOS・macOS `b5b4981b`、ガイド `f74a52b9`、Windows `e6f0f851`

## Android（C ABI のヘッダー 6 本、`android.md`、XML のコメント）

| 指摘 | 区分 | 扱い |
|---|---|---|
| `Android.h` の `JNI_FAILURE` は Kotlin の初期化の失敗も含む | A | 直した（「JNI の呼び出しが失敗したか、Kotlin の側を初期化できなかった」） |
| `ntk_android_init` の Activity は、初期化の前にだけ受け取る | A | 直した。ガイドの同じ文も直した |
| Clipboard: 初期化の前に確かめるのは、NULL・不正な UTF-8・誤った options だけ | A | 直した。ガイドのエラーの節も直した |
| `coerced_text` は Android の `coerceToText` ではない | A | 直した（「text か、無ければ URI を文字列で」） |
| Share: 前の actions が無効になるのは、検査を通ったときだけ | A | 直した |
| Notification: NULL で戻るのは省ける項目だけ。必須の引数は `INVALID_PARAMETER` | A | 直した。ガイドも直した |
| `complete_progress` でバーは最大になるが、不確定のバーはそのまま | A | 直した |
| timeout の 0 は「すぐ消す」ではなく「時間切れなし」 | A | 直した |
| `add_data` のデータは操作のイベントに付く（表示のイベントには付かない） | A | 直した |
| UNKNOWN の詳しいことは `ntk` のタグとは限らない | A | 直した（「logcat に詳しいことが出る」）。ガイドも直した |
| `copy_uri` は `content://` か `file://` で始まる形 | B | 直した |
| 読み出しの関数のポインタの寿命が消えた | B | 直した（Clipboard に寿命の段落を戻した） |
| 読み出しに NULL を渡したときの値 | B | 直した（`Common.h` の段落、`result_button` は `POSITIVE`、interaction の種類は `BODY_TAP`） |
| Share の `NONE` は、戻り値と completion で意味が違う | B | 直した |
| 予約の options は `struct_size` も要る | B | 直した |
| 進捗の戻り値の注意は update と complete にも当たる | B | 直した |
| callback から例外を出してはいけない（プロセスが終わる） | B | 6 本の規則の段落に足した |
| `android/.idea/deploymentTargetSelector.xml` の変更 | B | 利用者の手元の変更なので、コミットに入れない |
| `Notification.h` の名前の無い列挙 6 つに説明が無い | 追加の確かめ | 「The values of X.」を足した |

## iOS・macOS（DocC、macOS の C ヘッダー、ガイド）

| 指摘 | 区分 | 扱い |
|---|---|---|
| macOS の `allowed_types`（2 か所）と `excluded_service_titles` の NULL は、数が 0 のときだけ | A | 直した |
| `MacNotificationManager` の category の completion は、識別子が誤っていれば書く前に来る | B | 直した（書いて読み直した後、または入口の検査で断ったときはすぐ） |
| macOS の移行の手引き: bundle id を保っても、予約・表示中の通知にはコード署名の条件も要る | B | 直した（3 言語） |
| iOS の通知のガイドは、category の登録が completion の後で済むと約束している | B | ガイドを実装に合わせて直した（3 言語。completion は書いて読み直した後に来るが、失敗を知らせず、登録を約束しない） |

## Windows（C ABI と C++ API のヘッダー）

| 指摘 | 区分 | 扱い |
|---|---|---|
| `Error.h`「投げない」は誤り（`std::bad_alloc` が出うる） | A | 文書を直した。実装を直すことは E の外（結果の記録に書いた） |
| `Result` の「空の状態が無い」は、T・E の複写・移動が投げないときだけ | A | 直した |
| C の通知: クリップボードの持ち主も、STA として初期化済みなら manager を作れる | A | 直した（C++ の段落と同じに） |
| Dialog の CLOSE・HELP は `MessageBoxW` が返さない | A | 直した |
| `get_preferred_format` は「一番豊かな形式」ではない | A | 直した（選ぶ順と、HTML・登録した形式は選ばないこと） |
| 予約の Expiration は、OS ではなくこの実装が使わない | A | 直した（「Expiration と進捗のデータは使わない」） |
| 予約の進捗は全部捨てるわけではない | A | 同上 |
| 5 分の警告のログの条件が、ヘッダーの文（Microsoft の決まり）と合わない | A | ヘッダーは正しい。ログは Q4 のとおり 1.16.0 では触らず、N4 に書き足した |
| sequence number の 0 は常に表示される | A | 直した |
| 「存在するファイル」は既定のとき | A | 直した（`fileMustExist` を false にしない限り） |
| C の予約に Expiration の注意が無い | B | 直した |
| `plain_text` が NULL か空なら、テキストの代わりを書かない | B | 直した |
| C++ の `Clipboard.h` に内部の記録の参照が残る | C | 消した |
| 削除したメンバー・デストラクター・列挙の値ごとに説明が無い | C | 足さない。Doxygen の抜けに数えられず（抜けは 0）、利用者に足す中身も無い |

## 閉じた判断

3 本とも A はすべて直したか（Windows の警告のログは利用者が決めた Q4 のとおり N4 へ）、扱いを決めた。残りは C の 1 件（列挙の値ごとの説明）で、公開の文の誤りではない。文の正しさは、このほかに `verify_manual.sh`（0 件）、公開面の照合 5 本、API リファレンスの組み立て（抜け 0）で確かめた。
