引数: $ARGUMENTS

マニュアルは Web のサイト（Astro Starlight）として組む。原稿は `website/src/content/docs/` に 1 つだけあり、版ごとのフォルダーは作らない。

- 英語が正本。日本語は `ja/`、韓国語は `ko/` の下に同じ道で置く（ガイドだけ。仕様のページは訳さない）
- ページは機能 × OS で 1 枚: `guide/<os>/<feature>.md`（`<os>` は `android`・`ios`・`macos`・`windows`）。OS ごとの導入は `guide/<os>/index.md`、移行は `guide/<os>/migrate-<x>-<y>.md`、概要は `index.md`、仕様は `spec/<feature>.md`（英語だけ。表は記録 `website/spec/<feature>.json` と C のヘッダーから作る。下の「仕様のページ」）
- 成果物の版は `website/release.json`（`release` と OS ごとの `lib`）が持ち、原稿には版の印を書く
- 正はサイト。GitHub の上では画像が出ず、見出しのアンカーも合わないことがある

以下の手順を実行してください。

1. `$ARGUMENTS` を解析する（最小限）
   - `lang=ja` または指定なしは出力言語を日本語として扱う
   - `lang=en` が明示的にあれば英語

2. インタラクティブ入力で対象を確定する（必須）
   - ダイアログで「対象機能名を入力してください（例: notification）」と促す。ページの名は `[a-z0-9-]` だけにする（ほかの字は組むのが止まる）
   - ダイアログで「対象の OS を選択してください（複数選択可）」と促す
   - ダイアログで「書く言語を選択してください」と促す（デフォルト: en / ja / ko 全て。訳を後にする場合の扱いはステップ 7）
   - ダイアログで「ソースファイルを指定してください（複数選択可）」と促す
     - `artifact/*/<feature>/results/` 配下の次のファイルを候補として提示する:
       - `*-implementation-result*.md`
       - `*-sample-app-result*.md`
     - 入力がない場合は `artifact/*/<feature>/designs/` 配下の `*-implementation*.md` も候補に含める
     - 同一ドキュメントの改訂版がある場合は最も大きいバージョンのみを候補にする
     - リリースで 1 つの OS の API が機能をまたいで変わる場合（例: 1.13.0 の Android 2.0.0、1.14.0 の iOS 2.0.0）は、トピックのフォルダ `artifact/topics/<topic>/designs/` と `artifact/topics/<topic>/results/` もソースの候補にする
       - 例: `artifact/topics/ios-c-abi/` の Swift の API の設計書（`*-swift-api-design.md`）、C ABI の設計書の第 1 部・第 2 部（`*-c-abi-design.md`・`*-c-abi-design-part2.md`）、段階の結果（`*-stage<n>-result.md`・`*-working-notes.md`）
       - トピックの `README.md` で、どの段階が済み、どの記録が今の状態かを先に確かめる
       - 後の記録（日付の新しい設計書・結果、決め直し）が前の記録より優先する。機能のフォルダの古い設計書・結果と食い違う場合も、トピックの後の記録に合わせる
     - 複数ファイルを選択した場合は全て読み込んで内容を統合する
   - `website/release.json` を読み、`dist/<release>/` の下に対象 OS の成果物があるかを確かめてユーザーに提示する
     - 書く成果物が `release.json` の版と違う（新しい SDK の版、ライブラリの版）場合は、続ける前にユーザーに伝える。4 つの OS の配布物が `dist/<新しい版>/` にそろっていれば、`python3 -I website/scripts/set_release.py <新しい版>` で進めてよい（release のワークフローのステップ 3 と同じ）。そろっていなければ、`release.json` は進めずに書く。原稿の数字は印なので、後で進めても書き直しは要らない

3. ソースファイルを読み込み、前提情報を抽出する（必須）
   - 指定されたファイルから次を抽出する:
     - 対象 OS とプラットフォーム
     - 公開 API 一覧（メソッド名・シグネチャ・用途）
     - パラメータ・戻り値・エラー契約
     - 実装済みのスコープ（in-scope 機能）
   - `dist/<release>/` 配下のファイルを確認し、OS ごとの実際のライブラリファイル名と版を把握する
     - 例: `dist/1.15.0/android/android-native-toolkit-2.0.0.aar` → `release` は 1.15.0、`lib.android` は 2.0.0
     - 原稿には数字を書かず、印で書く（ステップ 6 の「版の印」）。印を置き換えた名が `dist/<release>/` に実在することは検査が見る
     - Unity プラグインの成果物（例: 1.x の macOS の `unity-mac-native-toolkit-*.xcframework`。Unity プラグインは 2.0.0 で全 OS から消した）はマニュアルに記載しない。Android の記載対象は、Kotlin の API の AAR（`android-native-toolkit-*.aar`）と C ABI の AAR（`android-native-toolkit-capi-*.aar`。2.0.0 から。Unity 向けではなく汎用の C ABI）とする。iOS の記載対象は、Swift の API の XCFramework（`ios-native-toolkit-*.xcframework`）と C ABI の XCFramework（`ios-native-toolkit-capi-*.xcframework` と `include/NativeToolkitC/`。2.0.0 から。同じく汎用の C ABI）とする。macOS の記載対象は、Swift の API の XCFramework（`mac-native-toolkit-*.xcframework`）と C ABI の XCFramework（`mac-native-toolkit-capi-*.xcframework` と `include/NativeToolkitC/`。2.0.0 から。同じく汎用の C ABI）とする
     - Setup セクションに「Unity プラグイン（AAR）」の小見出しは設けない
     - 1.x の Unity プラグイン（`UnityMacShareManager` 等）に関するセクションはマニュアルに含めない

4. 結果ファイルと実装の矛盾を検証・修正する（必須）
   - ステップ3で読み込んだ結果ファイルに記載された内容を、実際のソースコードと照合する
   - 照合対象:
     - テストケース名の一致（テストファイルを直接読んで全関数名と比較）
     - テスト件数の一致
     - 変更ファイル一覧の実在確認
     - API名・シグネチャ・エラーコードの一致
   - 矛盾が見つかった場合:
     - 矛盾箇所と修正内容をユーザーに提示する
     - 結果ファイルの新しい版（`-vN`）を作って直してから次のステップへ進む（元の結果ファイルは上書きしない）
   - 矛盾がない場合はそのまま次のステップへ進む

5. 既存の原稿を参照してスタイルを固定する（必須）
   - 概要（`website/src/content/docs/index.md`）と、対象 OS の導入（`guide/<os>/index.md`）を読み込む
   - 同じ機能のほかの OS のページ、または同じ OS のほかの機能のページを読み込み、次の観点でスタイルを固定する:
     - front matter（title、sidebar）と、最初の見出しの前の導入の書き方
     - 見出しの段と並び、id の付け方
     - コード例の詳細度（クラス名・メソッド呼び出し・コールバック処理まで含む本番品質）
     - 画像の書き方と置き場所
     - C ABI の節（id `c-abi`）の構成
   - 対象機能のサンプルアプリ画面コードを特定して読み込む（必須）:
     - 読み込み対象の例（機能名に対応するファイルを検索する）:
       - iOS / macOS: `*Example/**/<Feature>SampleView.swift`（値を別のファイルに分けていれば `<Feature>SampleSupport.swift` も）
       - Android: `*Example/**/<Feature>SampleScreen.kt`
       - Windows: `*Example/**/<Feature>Page.xaml.cpp`
     - 画面に表示される操作セクションの順序を把握し、マニュアルのセクション構成をそれに合わせる
       （例: サンプルが Permission → Show → Update/Cancel → Schedule → Query → Badge → Category の順なら、マニュアルも同順にする）
     - APIコール時の実際のパラメータ値・ID文字列・定数・コールバック処理をそのまま抽出する
       （例: `id: "mac-sample-notification"` / `.success` が void の場合は void のまま使う）
     - 画像のファイル名はサンプル画面の操作名に対応させる
       （例: `Example_MacNotificationManager_RequestPermission.webp`）
     - サンプルアプリのコードと乖離したコード例は使用しない。乖離すると画面キャプチャとコードが一致しなくなる

6. 英語の原稿を書く（必須）
   - 書く所:
     - 新しい機能のページ: `website/src/content/docs/guide/<os>/<feature>.md`
     - 既にあるページを直す場合は、そのページの節を直す。既存ファイルを丸ごと書き直す場合はユーザーに確認し、承認なしで上書きしない
   - front matter（使える鍵は title、description、draft、sidebar の label と order、訳の translation.intro だけ。値は JSON で、文字列は二重引用符で囲む。ほかの鍵や引用符の無い文字列は検査が止める）:
     ```
     ---
     title: "Clipboard Feature (iOS)"
     sidebar:
       label: "Clipboard Feature"
       order: 10
     ---
     ```
     - title は「見出し（OS）」。サイドバーの名は OS を付けない
     - `order` は導入が 1、移行が 2、機能のページが 10 から（同じ OS のほかの機能のページと重ねない）
     - 公開しない下書きにするときだけ `draft: true`
     - 本文に H1（`# `）は書かない（title から作る）。言語の切り替えの行と手書きの目次も書かない（サイトが作る）
   - 見出しと id:
     - 見出しは `## ` から。各見出しの**すぐ前の行**（間に空行も置かない）に `<!-- id: <id> -->` を書く
     - id は小文字・数字・`-` だけで、ページの中で重ねない
     - **一度出した id は変えない**（見出しの文や順を変えても。外のリンクと訳の対応がこの id に付いている）
     - 箇条書きや引用の中に見出しを書かない
     - コードの塊は必ず閉じる
   - C ABI の節: どの機能のページにも id `c-abi` の節（`## C ABI`）を置き、C の例はその節とその下の節に ```` ```c ```` で書く。照合器はこの節だけを読み、ヘッダーと照らして組む
     - 照合器は 1 つの塊を 1 つの関数の中身として組む。コールバックなどの関数は `static` を付けて塊の頭に置く。型の定義（`typedef`、`struct`）や大域の変数は置かない
     - `#include` は照合器が使わない（OS ごとの前置きで組む）。読み手のために書くのはよい
     - C ABI を持たない機能のページは、`scripts/common/manual_c_examples_common.py` の `EXEMPT` に理由と一緒に足す（ユーザーに確かめる）
   - 版の印:
     - SDK の版は `{{release}}`、OS ごとのライブラリの版は `{{lib.android}}`・`{{lib.ios}}`・`{{lib.macos}}`・`{{lib.windows}}`（例: `dist/{{release}}/ios/ios-native-toolkit-{{lib.ios}}.xcframework`、`io.github.kimjh4941:android-native-toolkit:{{lib.android}}`）
     - 成果物の道・名・Maven の座標に数字の版を書くと、検査が止める
     - 「2.0.0 から」のような文の中の版は数字のまま書く（印にしない）
   - リンク:
     - ページへは原稿の道の相対リンクで書く（`../ios/clipboard.md#c-abi`、同じページは `#threads`）。`#` の後は行き先の id
     - 参照形式のリンク（`[x][ref]` と `[ref]: url`）は使わない（検査が止める）
   - 画像:
     - 画面の写し（8 ビットの RGB・RGBA の PNG。パレット・グレー・インターレースは RGB(A) で保存し直す）は、先に PNG の名を置く名（`Example_IosClipboardManager_Copy.png` など。WebP の名は PNG の名から作る）にしてから、`python3 -I scripts/common/convert_manual_images.py <os> <feature> <png>...` で可逆の WebP にして `website/public/images/<os>/<feature>/` に置く。スクリプトは WebP を戻した画素が PNG と同じことを確かめ、道具の版・寸法・SHA-256 を出す。その出力をコミットか PR の説明に貼る。`cwebp` と `dwebp` が要る（`brew install webp`）。16 ビットの PNG は止まるので 8 ビットで撮り直すか保存し直す（`--allow-16-bit` は上位 8 ビットを残す。使うときはユーザーに確かめる）
     - 原稿ではサイトの根から書く（大文字と小文字も道と合わせる）:
       ```html
       <p align="center">
           <img src="/images/<os>/<feature>/xxx.webp" alt="xxx" width="400" />
       </p>
       ```
     - `alt` 属性はファイル名（拡張子なし）とする
     - Markdown の `![alt](path)` 形式は使用しない
     - `<!-- スクリーンショット: ... -->` などの HTML コメントは挿入しない
     - ファイル名はサンプルアプリ画面の操作セクションに対応させる（ステップ5で抽出した名称を使用）
     - コードブロックの直後に配置する（見出しの直下ではなくコードの下）
     - 以下のセクションには画像を挿入しない:
       - ボタンを押してもUIに変化が現れない操作（例: Cancel 系）
       - エラー系セクション（コードとログで説明が完結するため）
       - イベント受信セクション（コードのみで完結するため）
     - 画面の写しがまだ無い場合は、置く画像の一覧をユーザーに示す。置くまで検査の images が止める
   - 約束は節に書く: 振る舞い（権限、制限、エラーの意味、スレッドと寿命、取り消し、確かめていない組み合わせ）は、使い方の手順と分けた節に書く。仕様のページがその節を指し、その節が約束になる
   - ほかの OS と比べる文は書かない（有無、番号の同じ・違う、「iOS と違って」など）。比べるのは仕様のページだけ。ガイドに書くと、ほかの OS を変えたときに古くなる

7. 訳を書く・直す（必須）
   - 新しいページの訳は `ja/guide/<os>/<feature>.md`・`ko/guide/<os>/<feature>.md` に、英語と同じ見出しの並びと id で書く
     - front matter: title と `sidebar.label` は訳す。`sidebar.order` は英語と同じ値にする（違えば検査が止める）。`translation.intro` を足す（下）
   - 訳の記録:
     - 訳の id のコメントには、英語の同じ節のハッシュを書く: `<!-- id: copy src: 3f2a9c1b -->`
     - front matter には、最初の見出しの前の本文（intro）のハッシュを書く: `translation:` の下に `  intro: "<8 桁>"`
     - 書くハッシュは `python3 scripts/common/translation_status.py --diff <訳のページ>`（例: `ja/guide/ios/clipboard.md`）が出す。手で作らない
     - 新しい訳は、まず `src` を付けずに `<!-- id: copy -->` で書く。`--diff` は `src` の書き忘れを ERROR として並べたうえで、節ごとに「write src <ハッシュ>」、intro に「write <ハッシュ>」を出すので、それを書く
   - 英語を直したとき:
     - 直した節ごとに、訳を今直すか、古いまま残すかを決める
     - 古いまま残すと検査は警告にし、サイトは古い節に「英語が更新されています」の注を出す
     - 直すときは、先に `--diff` で英語の変わった所と今の訳を見て、訳を直してから、`--diff` が出すハッシュを書く。**差分を見ずにハッシュだけ書き換えない**
     - `--diff` は、記録したハッシュを持つ英語をコミットの歴史から探す。英語の直しをまだコミットしていない場合や、見つからない場合は、差分でなく今の英語の全文を出す。そのときは `git diff` で英語の直しを見てから訳を直す
   - 合う訳（ハッシュが今の英語と同じ節と intro）は、英語と次が同じでなければ止まる（翻訳の自由は文と、コードの注釈だけ）:
     - 見出しの段
     - コメントを除いたコード
     - 画像
     - サイトの中へのリンクの行き先
     - 外のサイトへのリンクのホスト（同じサイトの自分の言語のページはよい）
     - 英語の行内コードの名前（`loadItem` など。訳が足すのはよい）
   - コードの注釈を訳せるのは、塊の言語（```` ```kotlin ```` など）が `scripts/common/docs_source.py` の `SLASH_LANGS`・`HASH_LANGS`・`XML_LANGS` にあるときだけ。言語を書かない塊、ほかの言語の塊は注釈も含めて英語と同じにする（そのまま比べるため）。塊には正しい言語を書く
   - 古い訳が見せるコードも照合器にかかる。直せないときは、その節の訳を英語に戻す: 訳のページのその節を、英語の節の見出しと本文の写しに置き換え、`src` を `--diff` が出す今のハッシュにする（合う節になり、読み手には英語が出る）
     - 節を消さない。消すと、サイトはその場所に英語を差し込まず（ページの頭の注に英語の節へのリンクを出すだけ）、訳の中でその id を指すリンクが切れる
     - 英語に戻したことを記録に書き、後で訳し直す
   - 日本語は必ず丁寧語（です・ます体）で記述する（必須）
     - 「〜する。」「〜できる。」のような常体（だ・である体）は使用しない
     - 既存の日本語の原稿の文体を基準に合わせる
     - 生成後、常体の文末（「〜する。」「〜できる。」「〜行う。」など）が残っていないか確認する
   - 韓国語は必ず丁寧体（합니다体・-ㅂ니다/습니다）で記述する（必須）
     - 「〜한다.」「〜된다.」のような한다体（plain form）は使用しない
     - 既存の韓国語の原稿の文体を基準に合わせる
     - 生成後、한다体の文末（「〜한다.」「〜된다.」「〜없다.」「〜있다.」など）が残っていないか確認する
   - 訳を後にする場合: 訳の無いページはサイトが英語を出して注を付ける（警告）。いつ訳すかを記録に書く

8. 概要と OS の導入を直す（必須）

   概要の英語（`index.md`）に対し、次を直す。訳（`ja/index.md`・`ko/index.md`）は、ステップ 7 で訳すと決めた言語なら同じに直し、後にするなら古いまま残す（検査は、古い訳の一覧がずれていても止めず、注記と警告にする）。

   - **(a) 「機能一覧」の該当 OS の節**（`<!-- id: feature-list -->` の下の OS の見出し）
     - 最上段の項目は、その機能のページへのリンクにする（例: `- [Clipboard features](guide/ios/clipboard.md)`）
       - 検査の overview features が、OS ごとのリンク先の集まりと `guide/<os>/` の機能のページの集まりが同じことを見る（止める項目）
     - 子の箇条書きはページの見出しから起こす（勝手に要約しない）
     - **他 OS に同機能の項目があるのに追加 OS だけ無いという状態を残さない**
     - 他 OS に無い機能・ある機能を書き分ける（例: iOS の非同期ロードは macOS に無い）
     - OS バージョン条件があれば併記する（例: 検出は macOS 15.4 以降）
   - **(b) OS の節の C ABI の段落**（機能の一覧の後の「… are also available from C …」）— 足した機能が C から使えるか、使えない機能の一覧（「ただし…は除く」）を直す。文章なので検査できない。目視で確認すること
   - **(c) 版の案内**（`<!-- id: version -->` の節）— 次に出す版の `### <版>` に、使う人から見て変わったことを書く。id は版の点を抜いた数（例: `### 1.16.0` は `<!-- id: 1160 -->`）。新しい版を上に置く。無ければ作る
     - 出荷していない先の版を書いてよい。検査の version notes は、`release.json` の `release` と同じ版の見出しが無いと止める（先の版は、その上に足して書く）
     - 訳にも同じ節を足す（後にするなら、サイトは英語の節を出す）
     - 変わったことが無い OS は書かない。移行が要るなら、移行のページへのリンクを付ける
   - 今後の予定を書いた所があれば、出荷するものを予定から外す（**出荷するものを「今後の予定」と書いたまま公開しない**）
   - 概要の訳を直したら、ステップ 7 の決まりで `src` を扱う
   - 導入の手順（依存、組み込み、権限）が変わる場合は `guide/<os>/index.md` も直す
     - Android の依存の一覧は `<!-- ntk-android-dependencies -->` の目印の直前のコードの塊に書く（`check_android_dist.py` が Module Metadata と照らす）
   - API が互換を崩す版では、移行のページ（`guide/<os>/migrate-<x>-<y>.md`）を書く
   - サイドバーは `guide/<os>/` のページから作られるので、設定の変更は要らない

   - 仕様のページを直す: 下の「仕様のページ」のとおり。機能・OS・操作・C の関数・約束の節のどれかが変わったら要る（忘れると検査 10 が止める）

9. `README.md` / `README.ja.md` / `README.ko.md` を確かめる（必須）
   - マニュアルと API リファレンスへは、サイト（`/latest/`）へのリンクだけを書く。配布物の名やコマンドに版の数字を書かない（`<version>`、`<library version>` と書く）。検査の entry documents が止める
   - モジュール記載の整合性確認（必須・毎回実行する）
     - 冒頭の概要行（`- Android: ...` など）と「Modules (overview)」セクションの各 OS（Android / iOS / macOS / Windows）の Core・Variants・API 例・ヘッダ参照が、実際のソースコード（Manager / UseCase クラス名、公開ヘッダファイル）と一致しているか確認する
     - 対象機能の OS だけでなく、他 OS の記載も含めて全て確認する（機能追加時に他 OS の記載更新が漏れているケースがあるため）
     - 矛盾・記載漏れ（例: 新しい Manager / UseCase クラスが追加されているのに README に反映されていない）を見つけたら、3ファイルとも修正する

10. 検査する（必須）
    - `agent-rules/workflows/verify-manual/workflow.md` のステップ 2〜4 を実行する:
      - `./scripts/common/verify_manual.sh`
      - C の例の 4 つの照合器
      - `website/` の `npm run check`（Mac）
    - 停止項目は直してから次へ進む。警告は、直すか残すかをユーザーに示す（訳の古さはステップ 7 の判断のとおり）
    - 書いている間に `npm run dev` でサイトを見る場合、訳の状態（古い節の注）は起動したときに作る。`src` や英語を直した後は dev のサーバーを起動し直す

11. 実行確認を行う
    - ユーザーに次を確認する: 「このマニュアルで進めますか？」
    - 選択肢:
      - 採用する: 終了する（コミットは commit-msg の手順で行う）
      - 修正する: 指摘内容を反映してステップ6へ戻る
      - キャンセル: ここまでの作成ファイルは保持したまま終了する
    - サイトの公開はこの手順で行わない。製品のリリースに続けて `agent-rules/workflows/publish-site/workflow.md` で行い、GitHub Actions が組んで出す

12. 出力ルール

- コード例はサンプルアプリ画面コードを正とする（ID・パラメータ値・コールバック処理はサンプルアプリのものをそのまま使用）
- コード例は既存マニュアルと同水準の本番品質（実行可能・クラス名・コールバック処理まで含む）
- 翻訳は機械的直訳ではなく、各言語の自然な表現を使う
- 絵文字は使用しない
- 不確実な API 仕様は断定せず、要確認として明記する

## 仕様のページ

仕様のページ（`spec/<feature>.md`）は、OS を横に比べて、ガイドの約束の節を指す。約束の文は持たない。表の語は要約で、食い違えばガイドの節が正しい。

- 手で書くもの: 記録 `website/spec/<feature>.json` と、ページの頭（印 `<!-- generated: … -->` より上。用語だけ）。印より下は道具が作る
- 記録の形は `scripts/common/spec_pages.py` の頭にある
  - `operations`: 操作 1 つが 1 行。OS ごとに、API の名と節の id、C の関数と節の id。ライブラリに無ければ `null`（OS に働きが無いのか、作っていないだけかは書き分けない）。C ABI に無ければ `"c": null`
  - 呼ばなくても済むとき（OS が自動で行う、別の操作で足りる）は、`text` に数語と節の id
  - `behaviors`: 比べる点 1 つが 1 行。ネイティブの API と C で答えが違う点は 2 行にする。「C ABI contracts」と「Not verified」の行は必ず置く
  - `excluded`: どの表にも入らない節と理由（`setup`・`migration`・`example`・`dev-only`）。**約束を書いた節は外さない**。止まったからといって、ここに足して済ませない
- 語は、ガイドの節に書いてあることだけにする。節に無ければ、先に節に書く（3 言語）
- 確かめていないことは、ガイドに（確かめた版・構成と、確かめていない理由を）書き、「Not verified」の行で指す

例外は `spec/versions.md`（版とサポートの約束）で、機能のページではなく、約束の正本。記録も表の生成も無く、手で書く（`spec_pages.py` の `GENERAL_PAGES`）。変えるときは `agent-rules/coding-rules/common.md` の「版と非推奨」に従う。

手順:

1. `python3 scripts/common/spec_pages.py diff <feature>` で、増えた・消えた C の関数と、表が指す節のうち英語が変わったものを見る（コード例も数える。注釈に約束が書いてあるため）
2. 記録を直す。新しい関数は操作の行に入れる。値を読むだけの関数・設定の関数・解放の関数は、次の `accept` で名を挙げる。変わった節は、指している行の語が今も正しいかを読み直す
3. `python3 scripts/common/spec_pages.py accept <feature>`（節のハッシュを記録する。差を見ずに流さない）。操作に当たらない新しい関数は `--other ntk_share_result_*` のように名指しする。名指しも操作の行も無い新しい関数があると、記録せずに止まる
4. `python3 scripts/common/spec_pages.py write <feature>`
5. `python3 scripts/common/spec_pages.py check`

機械で見えないもの: 語が正しいか、`null` が今も正しいか、Swift・Kotlin・C++ だけにある API を足したこと。実装を見て確かめる。
