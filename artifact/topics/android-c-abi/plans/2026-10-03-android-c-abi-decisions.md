# Android の汎用 C ABI — 未決事項（8 章）

- 2026-12-12 に README から移した（`topic-document-size`、`sdk-maintenance` の段階 3）。中身と章の番号は変えていない。今の状態は [README](../README.md)
- 本文の `results/…`・`reviews/…` などの相対のパスは、トピックのフォルダー（`artifact/topics/<topic>/`）から見たもの

## 8. 未決事項

### 8.1 決めること

| ID | 決めること | 選択肢 | 推奨 |
|---|---|---|---|
| D-1 | 進める順番 | Android → iOS → macOS / 3 OS を並行 | **決定（2026-10-03）: Android から 1 OS ずつ**。Android だけが「C のコードが 0 からの新規」で、JNI の寿命とスレッドの規則が他の 2 OS と違う。iOS と macOS は Swift の `@_cdecl` でほぼ同じ形になるので、後でまとめて行える |
| D-2 | 破壊的変更の扱い | A: C ABI を足すのと同じリリースで `unity_android_plugin` を消す / B: 1 リリースは両方を配り、次で消す | **決定（2026-10-03）: A**。Windows の D-4 と同じ理由で、2 つの公開面を並行して保守しない。古い AAR は `dist/1.12.0/android` に残るので、既存の利用者はその版を使い続けられる。段階 2c（`unity-native-plugin` の移行）の成功を段階 3（削除）の条件にする。**2c が終わらなければ 2.0.0 のリリースを待つ**（2026-10-03 に決定。B に切り替える経路は作らない。そのためブリッジは改名せず、段階 3 で消す） |
| D-3 | OS をまたいだ C ABI の形 | A: 規約と OS に依存しないヘッダーを共通にし、機能のヘッダーは OS ごと / B: 全 OS で 1 つのヘッダー | **決定（2026-10-03）: A**（3.3）。機能の中身が OS ごとに違うので、B は最小公倍数か、OS ごとに失敗するだけの関数だらけになる。`Common.h` の分け方と `NTK_VERSION` の意味は C ABI の設計で決める（8.6） |
| D-4 | Context と JavaVM の受け取り方 | A: androidx.startup の Initializer で自動 / B: `ntk_android_init` を呼んでもらう / A と B の両方 | **決定（2026-10-04）: 両方**（C ABI の設計 第 1 部 AC-1。下の理由は決める前の記録）。A の Initializer の中で `System.loadLibrary("ntk")` を呼べば、`JNI_OnLoad` がアプリの ClassLoader で走り、クラスと `RegisterNatives` を用意できる（Flutter の `DynamicLibrary.open` は `dlopen` なので `JNI_OnLoad` を呼ばない）。ただし Startup が**利用者より先に走る保証は無い**（ContentProvider の順序は決まっておらず、利用者は manifest で Startup を無効にできる）ので、すべての入口で初期化の状態を確かめ、まだなら専用のエラーを返す。B は Startup を無効にしたアプリと、既定でないプロセス用。B では `context.getClassLoader()` からクラスを引く。Context は Application の Context にしてグローバル参照で持つ。2 回目の呼び出し、途中の失敗、終わるときの解放の契約を設計で決める。minSdk 31 の端末では `JNI_GetCreatedJavaVMs` で JavaVM を取れる見込み（NDK の `jni.h` に宣言がある）なので、`ntk_android_init(void* context)` にできるかを 1a で確かめる。B で渡す Context が Activity なら、それを前面の Activity として `ForegroundActivityTracker` に渡す（Startup を無効にしたアプリでは、Callbacks を登録した時点で既に前面にある Activity を知る方法が無いため）。`System.loadLibrary` の `UnsatisfiedLinkError`（32 ビットで入ったアプリ）は捕まえ、アプリを落とさず「C ABI は使えない」状態にする。引数を `void*` にするのは、公開ヘッダーに `<jni.h>` を入れないため（ARCore の `ArSession_create(void* env, void* context, ...)` と同じ）。リフレクションで Context を取る方法は非 SDK インターフェースなので使わない。Google の C API（`Pgs_initialize(JavaVM*, jobject)`、ARCore など）はどれも明示的な初期化だけで、自動の初期化を主にする点は違うが、B も用意するので Google と同じ使い方もできる。**1a の結果（2026-10-04）**: `JNI_GetCreatedJavaVMs` で JavaVM は取れるので、B の引数に JavaVM は要らない。`dlopen` だけで開かれると（Startup も無効）アプリのクラスを引けないので、B で Context（のクラスローダー）を受け取る。`JNI_OnLoad` は、利用者が `libntk.so` に依存する自分の `.so` を `System.loadLibrary` したときにもう一度呼ばれるので、冪等にする（2 回目は利用者のクラスローダーの文脈で、失敗を返すと利用者の読み込みが失敗する）（1a の結果 3.1、3.2） |
| D-5 | C ABI に入れる範囲 | A: 今のブリッジの振る舞い（6 章の集合）+ 通知の権限の要求 / B: `android_library` の全機能 | **決定（2026-10-03）: A**。`unity-native-plugin` が使っている範囲を先に固める。範囲は 45 の操作だけでなく、完了・イベント・登録と解除を含む 6 章の振る舞いの集合（レビュー v1 の A-1 で明記した）。権限の要求を足すのは、Unity 以外の利用者には手段が無いため。B の残り（CallStyle、`getActive` など）は後から関数を足せば互換を保てる |
| D-6 | コールバックと `release` を呼ぶスレッド | A: 常に Android の main スレッド、非同期に（開始した関数の中では呼ばない）/ B: 呼び出し元のスレッド | **決定（2026-10-04）: A**（第 1 部 AC-4〜AC-6。AC-5 で、main から呼ばれたときも積む形に改めた）。Android の API の多くが main に結び付いており、1.3 のばらつきを 1 つにできる。Unity は `[MonoPInvokeCallback]` の static メソッドで受けて Unity のメインスレッドへ渡す（Unity のスクリプトは Activity の種類によらず UnityMain スレッドで動き、Android の main ではない）。Dart は `NativeCallable.listener` で受ける。あわせて次の 2 つを規則にする。(1) **どの関数も main スレッドを待たない**。main で動かす必要がある処理は main に投げて結果をコールバックで返す。main から呼ばれたときも積む（2026-10-04、C ABI の設計書 AC-5 で「その場で実行する」から改めた。どのスレッドから呼んでも同じ順序になるため）。Flutter は Dart が main で動くので、main に投げて待つとデッドロックする。(2) `release` の規則をコールバックと分けて書く。入口で受け付けなかった失敗は、Windows と同じく呼び出し元のスレッドで関数が戻る前に呼ぶ。受け付けた後は、main に積んだコールバックと解除・close・再入・差し替えが重なってもちょうど 1 回になる状態機械を設計書で決め、競合のテストを書く |
| D-7 | Activity が要る機能（Dialog、通知の権限の要求）の出し方 | A: いつもライブラリの透明な `FragmentActivity` を前面に起動し、その上で出す / B: 前面の Activity が `FragmentActivity` ならその上に出し、違えば A | **決定（2026-10-03）: B**（レビュー v1 の A-4 を受けて A から変更）。`unity-native-plugin` が使う GameActivity は `AppCompatActivity` の派生で `FragmentActivity` なので、今のブリッジはゲームの上にそのまま Dialog を出している。A に統一すると、Dialog のたびにゲームが止まる（`onPause`）ようになる。Flutter の `FlutterActivity` と Unity の `UnityPlayerActivity` は `android.app.Activity` の派生なので、透明な Activity が要る。前面の Activity は `ActivityLifecycleCallbacks` で追い、追う仕組みは `android_library` の Initializer が登録する（Kotlin だけの利用者にも効くように。遅い初期化は D-4）。前面が `FragmentActivity` のときの権限の要求は、後から足す Fragment か `ActivityResultRegistry.register` で行える（どちらを使うかは設計書で決める）。設計書で決めること: アプリが前面にいないときのエラー（Android 10 以降はバックグラウンドから Activity を起動できない）、同時の要求（待たせるか断るか）、透明な Activity のタスクと `excludeFromRecents`・`configChanges`、終わる条件、画面の回転とプロセスの死のときの結果の契約 |
| D-8 | Dialog の同期性 | A: 非同期（完了コールバック）だけ / B: Windows と同じく呼び出し元をブロックする | **決定（2026-10-04）: A**（第 1 部 AC-7）。Flutter は 3.29 から Android で Dart が main スレッドで動き、無効にする選択肢も削除された（flutter/flutter#174408）ので、main をブロックするとデッドロックする。Windows の Dialog はモーダルで呼び出し元をブロックするので、**Dialog の関数は Windows と同じ名前・同じ形にはならない**（D-3 の A でなければ成り立たない理由の 1 つ） |
| D-9 | C ABI の配布物 | A: 1 つの AAR（Kotlin の受け口 + `jni/<abi>/libntk.so` + Prefab のヘッダー）/ B: AAR と、`.so` とヘッダーを別に配る | **決定（2026-10-04）: A**（第 1 部 AC-13。Prefab の名前は `ntk`）。Kotlin の受け口と `.so` は必ず一緒に要る。Prefab に入れれば NDK・React Native・Godot は `find_package` で使える。名前は `android-native-toolkit-capi-<版>.aar`（Windows の `windows-native-toolkit-capi-<版>` に合わせる）。`android-native-toolkit-<版>.aar` への依存は D-17 の Maven リポジトリの POM で伝える |
| D-10 | ネイティブのビルドの設定 | NDK の版、libc++、公開シンボル、ABI | **ABI は決定（2026-10-03）: `arm64-v8a` と `x86_64` だけ**（レビュー v1 の A-2 を受けて `armeabi-v7a` を外した）。Windows の `struct_size` の規則（sizeof を 8 バイトの倍数で増やす、最小の大きさを 2.0.0 の sizeof に固定）とヘッダーの `/* sizeof N */` は 64 ビットが前提で、32 ビットでは構造体の大きさが変わり、照合スクリプトと 1 つのヘッダーから作るバインディングが成り立たない（Windows も E-17 で x64 だけにした）。32 ビットの端末（安価な端末、Android TV、Wear OS）は残っており、そこで 32 ビットの ABI を組んだアプリが入ると `.so` が無い。そのため `NtkInitializer` は `UnsatisfiedLinkError` を捕まえてアプリを落とさず、Kotlin の受け口は「`.so` が無い」状態として扱う。C ABI の関数そのものは存在しないので、利用者の側の扱いは 3.1 のとおり（7 章の 32 ビットのテスト）。**残りも決定（2026-10-04。第 1 部 AC-12。下の 1a の結果のとおり `ANDROID_STL=none` に改めた）**: NDK r30（LTS、30.0.16248370）を `ndkVersion` で固定、`c++_static`、version script で `ntk_*` と `JNI_OnLoad` だけを公開、native メソッドはすべて `JNI_OnLoad` の `RegisterNatives` で登録する（JNI の命名規則の `Java_*` を公開しないため）。`c++_static` と version script は middleware ベンダー向けガイドの推奨で、Unity や Flutter が持つ `libc++_shared.so` と衝突しない。r28 以降は 16 KB のページに既定で合う。C ABI の境界を C++ の例外が越えないことは Windows と同じ。**1a の結果（2026-10-04）で libc++ の組み方を改める**: AGP の Prefab は、`c++_static` で組んだ共有ライブラリ（`abi.json` の `stl: c++_static`）を、STL を使う利用者とも使わない利用者とも組ませない（CXX1211 / CXX1213）。そこで `ANDROID_STL=none` で組み、NDK の `libc++_static.a` と `libc++abi.a` を手でリンクして version script で隠す（Prefab には `stl: none` と書かれる。ガイドの「libc++ のシンボルを外に出さない」を満たす）。STL なし・`c++_static`・`c++_shared` の利用者で組めて動くことを確かめた。Prefab のパッケージ名は Gradle のプロジェクト名（`android_library_capi`）になるので、利用者が書く `find_package` の名前を設計で決める（1a の結果 3.3） |
| D-11 | 1.x で予約・表示した通知 | A: 古いクラス名を残して移行する / B: 2.0.0 への更新の後に一度だけ破棄し、保存形式をクラス名に依存しない JSON にする | **決定（2026-10-03）: B**（レビュー v1 の A-3 を受けて決め直し、v2 を受けて具体にした。前の決定は「互換を捨てて `restoreScheduled` で作り直す」だったが、改名の後は `restoreScheduled` でも作り直せない）。**破棄**: 既存の BootReceiver が受ける `MY_PACKAGE_REPLACED` と、ライブラリを初めて使うときに、印を付けて一度だけ行う。保存した予約（`persistAcrossBoot=true`）は、保存データの平文の `tag::id` から 0e で記録した式で PendingIntent を作り直して Alarm を取り消し（`filterEquals` はコンポーネント名を文字列で比べるので、クラスが無くても一致する）、保存データを消す。保存しなかった予約（`persistAcrossBoot=false`）は列挙できないので取り消せないが、発火しても受け手のクラスが無いので何も表示されない（更新テストで確かめる。アプリを更新しても OS が Alarm を残すことは、段階 0a で確かめた）。**保存形式**: ライブラリのデータは JSON、利用者が Kotlin の API で渡した `Intent`（タップ先など）は `Intent.toUri` で保存する（2026-10-03 に決定）。Parcel は公式に永続化に使うべきでないとされ、今後の改名や R8 の難読化でも壊れる。`toUri` では、再起動をまたぐ予約の `Intent` の extra は基本型と文字列だけが残る（Kotlin の API の設計書の対応表と、マニュアルに書く。C ABI からは `Intent` を渡さないので影響しない）。A は古いクラス名（`android.*`）を移行のためだけに残し続けることになる（B も取り消しのために古い名前を文字列で持つが、クラスは残さない）。利用者は更新の後に予約し直す（移行ガイドに書く）。1.x で表示中の通知のタップは、旧 Receiver が無くなるので反応しない（同じく書く） |
| D-12 | 版 | `android_library` と C ABI の版 | **決定（2026-10-03）: どちらも 2.0.0**。`unity_android_plugin` を消すのは破壊的変更で、Windows も 2.0.0 にした。`android_library` もパッケージ名が変わる（D-15） |
| D-13 | `ntk_last_system_code()` に入れる値（E-4） | 0 のまま / Android のシステムのエラーを数値にして入れる | **決定（2026-10-04）: Android では常に 0**（第 1 部 AC-10。失敗の詳細は logcat のタグ `ntk`）。Android の失敗は数値ではなく例外で来ることが多い。例外のクラス名を返す関数を足すか、Windows の HRESULT の定数を `Common.h` から分けるか（3.3）も含めて決める |
| D-14 | `android-toolchain-migration`（`migration/README.md`）との関係 | 統合する / 分ける | **決定（2026-10-03）: 統合する**。版は AGP 9.3.1 + Gradle 9.7.0 + Kotlin 2.4.20（8.3。レビュー v1 の A-12 を受けて、KGP 2.4.20 が確かめている範囲に合わせた）。2.0.0 は破壊的変更なので、版を上げるならここが最も安い。Google Play が 2026-08-31 から targetSdk 36 を求めており、サンプルの targetSdk 35 は上げる必要がある。Windows も D-1 で同じ理由から統合した |
| D-15 | パッケージ名（`namespace` と Kotlin の package） | A: 今のまま（`android.library`）/ B: 2.0.0 で `com.jonghyunkim.nativetoolkit.*` に変える | **決定（2026-10-03）: B**。`android.*` は OS の名前空間で、OS が同じ名前のクラスを足すと、親の ClassLoader が先に引かれてライブラリのクラスが隠れる危険がある。慣習も逆ドメインである（サンプルの `com.jonghyunkim.android.nativetoolkit.example` と、`unity-native-plugin` の `com.jonghyunkim.nativetoolkit.androidlib` は既にその形）。改名で 1.x の予約が壊れる件は D-11 で扱う。段階 0e で機械的な改名だけを 1 PR で行う。ブリッジ（`android.unity.*`）は改名せず、段階 3 で消す（D-2） |
| D-16 | Gradle のルート | A: 今のまま（`AndroidLibraryExample/` がルートで、ライブラリを絶対パスで include）/ B: `android/` をルートにし、サンプルをモジュールの 1 つにする | **決定（2026-10-03）: B**。ライブラリのプロジェクトはライブラリの側をルートにするのが普通で（Oboe など）、今の絶対パス（`/Users/jonghyunkim/...`）はほかの Mac や CI では組めない。Windows の段階 7（CI）と同じものを Android に作るときにも要る。段階 0 で行う |
| D-17 | 配布の方法 | A: `dist/` に AAR のファイルだけを置く / B: A に加え、`maven-publish` で作るファイルの Maven リポジトリ（POM と Gradle Module Metadata 付き）を `dist/<版>/android/m2/` に置く / C: Maven Central などで公開する | **決定（2026-10-03）: B**（レビュー v1 の A-5 を受けて A から変更）。A では依存が利用者に伝わらず、Gradle は利用者が宣言した古い androidx を選んで `NoSuchMethodError` になりうる。`unity-native-plugin` が依存を補っているという前の根拠は誤りで、androidx は Unity の GameActivity のテンプレートにたまたま乗っているだけだった（`UnityPlayerActivity` を選ぶと入らない）。B は登録も署名も要らない。C は別のトピックにする（着手時に作る）。**座標は `io.github.kimjh4941:android-native-toolkit` と `io.github.kimjh4941:android-native-toolkit-capi`**（2026-10-03 に決定。GitHub のアカウントで Maven Central の namespace を確かめられるので、後で C にしても変わらない。artifactId は AAR の名前と同じ）。依存の一覧はビルド（`releaseRuntimeClasspath`）から機械的に作ってマニュアルに載せ、DoD で照合する。`material` を外し、`appcompat` を外せるか確かめて、利用者の依存を減らす（0g） |
| D-18 | minSdk | A: 31 のまま / B: 下げて、古い OS では関数が `NOT_SUPPORTED` を返す形にする | **決定（2026-10-03）: A**（レビュー v2 を受けて、設計の細目から決定に上げた）。下げると AAR の minSdk（配布の契約）、通知などの API の版の分岐、試験の端末、8.3 の表が変わり、2.0.0 の作業が大きく増える。Unity（25）と Flutter（24）の利用者に 31 を求めるのは今と同じ。下げる必要が出たら別のトピックで行う |

### 8.2 段階 1a で確かめること

| 項目 | 確かめ方 | 影響する決定 |
|---|---|---|
| Unity 6 で `DllImport` した `.so` に `JNI_OnLoad` が呼ばれるか | 実機で `JNI_OnLoad` にログを出す | D-4（呼ばれなくても Initializer で足りるが、2 回呼ばれる場合に備えて冪等にする） |
| `JNI_GetCreatedJavaVMs` で JavaVM を取れるか（minSdk 31） | 雛形の `.so` から呼ぶ | D-4（`ntk_android_init` の引数を Context だけにできるか） |
| `RegisterNatives` と version script の組み合わせ、R8 を有効にした利用者で native メソッドが結べるか | 雛形の Kotlin の受け口と smoke | D-10 |
| `c++_static` で作ったモジュールを、`c++_shared` の利用者が Prefab で取り込んだときに、STL の不一致として止められるか | NDK のサンプルのアプリで取り込む | D-10 |
| テスト用の `.so` を別のモジュール（`android_library_capi_test`）に置き、配る AAR に混ざらないか | AAR の中身を確かめる | 7 章 |
| GoogleTest の入れ方 | Prefab で配られているのは 1.11.0-beta-1（2021 年）だけ。古さが問題なら、ソースを取り込んで組む（BSD-3-Clause なので LICENSE を同梱し、置き場所を決める。テストにしか使わず配布物には入らない） | 7 章 |
| 利用者の minSdk | `unity-native-plugin` の設定は `AndroidMinSdkVersion` 25 だが、書き出し済みの `Build/Android` は minSdk 31 になっている。どこで 31 に上がるのか（AAR の manifest の merge か、手で変えたか）を確かめる | 3.1 |
| Kotlin 2.2 でコンパイルする利用者が、このライブラリを使って組めるか（2026-10-04 に段階 0g で発見） | KGP 2.4.20 は既定で `kotlin-stdlib:2.4.20` を依存に入れ、Parcelize のランタイム（`kotlin-parcelize-runtime:2.4.20`）も stdlib 2.4.20 を求める。Kotlin のコンパイラは 1 つ先の版のメタデータまでしか読めないので、`languageVersion = apiVersion = 2.2` にしても、Kotlin 2.2 の利用者が組めない可能性がある（C ABI の利用者は Kotlin をコンパイルしないので関係しない）。KGP 2.2.x の小さなアプリから、このライブラリの AAR と POM で組んでみる。組めなければ、stdlib と Parcelize のランタイムを 2.2.21 で明示し、Parcelize のプラグイン 2.4.20 が作るコードがそのランタイムで動くかも確かめる | 8.3 の Kotlin の行（利用者に求める Kotlin の版） |

**1a の結果**（2026-10-04、`results/2026-10-04-android-c-abi-stage1a-spike-result.md`）: 上の 8 項目のうち 7 項目を確かめた。`JNI_GetCreatedJavaVMs` で JavaVM は取れるが、`dlopen` だけで開かれたときアプリのクラスは引けない（3.1）。`RegisterNatives` と version script は R8 を有効にした利用者で結べた。ただし `JNI_OnLoad` は、利用者が自分の `.so` を `System.loadLibrary` したときにもう一度呼ばれる（3.2）。Prefab は `c++_static` の共有ライブラリをどの利用者とも組ませないので、`ANDROID_STL=none` で組み libc++ を手でリンクする形にし、3 通りの利用者で動いた（3.3）。テスト用の `.so` は別のモジュールに置ける（3.4）。GoogleTest は v1.18.0 をソースから組める（3.5）。Kotlin 2.2 の利用者は今の設定では組めず、stdlib と Parcelize のランタイムを 2.2.21 にすれば組める（3.6）。Unity の minSdk 31 は Build Profile の上書き（3.7）。Unity の `DllImport` の項目は 2c で確かめる（4 章）。**2c の結果（2026-10-17）**: Unity の `DllImport("ntk")` で読んだ `libntk.so` は、`NtkInitializer` が初期化したものと同じだった（`ntk_android_is_initialized()` が 0 以外。`unity-native-plugin` の `artifact/topics/android-c-abi-2`）。

確認済みのもの（2026-10-03）:

- Unity 6000.4.2f1（`unity-native-plugin` の版）の `PlaybackEngines/AndroidPlayer/Source/com/unity3d/player/` で、`UnityPlayerActivity extends android.app.Activity`、`UnityPlayerGameActivity extends com.google.androidgamesdk.GameActivity`。`GameActivity`（games-activity 4.4.0）は `androidx.appcompat.app.AppCompatActivity` の派生なので `FragmentActivity` である（javap で確認）。D-7 の根拠
- Unity 6000.4.2f1 が同梱している NDK は r27c（27.2.12479018）。C ABI の AAR を r30 で作っても、`c++_static` と version script で libc++ を隠すので、Unity の側の NDK の版とは関係しない（上の 4 つ目の項目で確かめる）

### 8.3 ツールチェーンの版（D-14）

2026-10-03 に調べ、レビューのときに公式の出典と AAR の実物でもう一度確かめた。利用者が組めなくなる版は使わない、を基準にする。

**利用者の側の上限**:

| 利用者 | Gradle / AGP | compileSdk | Kotlin |
|---|---|---|---|
| Unity 6000.4.2f1（`unity-native-plugin` の版。手元のインストールで確認） | Gradle 8.13 / AGP 8.10.0 | 36 まで（SDK に入っているのは 34〜36） | Unity は持たない。`unity-native-plugin` の `PostBuildProcessor` が KGP と `kotlin-stdlib` / `kotlin-reflect` を 2.0.21 で足している（2c で直す） |
| Unity 6000.4.4f1 以降・6000.5 | Gradle 9.1.0 / AGP 9.0.0 | 36 まで | 同上 |
| Unity 6000.0.85f1 以降・6000.3.26f1 以降 | Gradle 9.3.1 / AGP 9.1.1 | 36 まで | 同上 |
| Flutter stable 3.47.6 | 既定は AGP 9.1.0。AGP 8.11.1 未満はエラー | 既定 36 | 既定 2.4.0。2.2.20 未満はエラー |

ここから、**利用者に求めてよいのは compileSdk 36、AGP 8.10.0、Kotlin 2.2 まで**とする。

**上げる版**:

| 対象 | 今 | 上げる先 | 段 | 理由・注意 |
|---|---|---|---|---|
| AGP | 8.9.1 | 9.3.1 | 0f | 最新は 9.4.1 だが、KGP 2.4.20 が確かめている AGP は 9.3.1 まで。AGP 9 は新しい DSL と組み込みの Kotlin が既定になる（`org.jetbrains.kotlin.android` プラグインは使わない）。consumer の ProGuard の規則に `-dontoptimize` などがあると公開時にエラーになる |
| Gradle | 8.11.1 | 9.7.0 | 0f | AGP 9.3 の下限 9.5.0 以上で、KGP 2.4.20 が確かめている上限 |
| Kotlin | 2.0.21 | 2.4.20、`languageVersion = apiVersion = 2.2` | 0f | 既定（2.4）のままだと、Kotlin でコンパイルする利用者に 2.3 以上を求める。2.2 に下げれば 2.1 以上で使える。`apiVersion` 2.2 は実行時に `kotlin-stdlib` 2.2 以上を求める。`m2/` の POM で伝わるが、`unity-native-plugin` が固定で足している stdlib 2.0.21 は 2c で外すか 2.2 以上にしてもらう。**1a の結果（2026-10-04）**: KGP 2.4.20 の既定では POM の stdlib と Parcelize のランタイムが 2.4.20 になり、Kotlin 2.2・2.1 の利用者は組めない。2b で `coreLibrariesVersion = "2.2.21"`、Parcelize のランタイムの 2.2.21 への固定、POM への解決後の版の書き込み（`versionMapping`）を入れる（1a の結果 3.6） |
| Dokka | 2.0.0 | 2.2.0 | 0f | 2.1.0 から Dokka Gradle Plugin v2 が既定。`publish_docs.sh` の `dokkaHtml` を直す |
| Java / JVM の target | 11 | 17 | 0f | 公式の例は 17。Unity 6 も Flutter も JDK 17 が前提で、D8 が変換するので利用者への影響はほぼ無い |
| Gradle を動かす JDK とコンパイルする JDK | Android Studio Panda 1 の JBR 21（`~/.gradle/gradle.properties` の `org.gradle.java.home` とスクリプトのパスで指定） | JetBrains Runtime 21（`gradle/gradle-daemon-jvm.properties` の Daemon JVM criteria と、各モジュールの `java { toolchain }`。foojay の resolver を足した） | 2026-10-18 | Android Studio の版や名前に結び付けないため（Panda 1 を消すと壊れた）。Google の推奨（toolchain を必ず指定する）に合わせた。出力は 17 のまま。`android/` と smoke のビルドに入れた。consumer のビルド（Gradle 8.13）は古い道具の利用者を再現するので入れず、起動用の `JAVA_HOME` で動く。スクリプトは `/usr/libexec/java_home -v 21` で起動用の JDK を選ぶ。1.13.0 の 2 つの AAR を組み直すと `dist/1.13.0` と同じバイト列になり、単体テスト（174 件）、C ABI の段（165 件。smoke と Kotlin 2.2.21 / 2.1.21 の利用者を含む）、Dokka（`docs/1.13.0` と同じ）を確かめた |
| Android Studio | Panda 1（2025.3.1） | Quail 2（2026.1.2）以降。確かめたのは Rabbit 1（2026.2.1） | 2026-10-18 | AGP 9.3.1 を開くには Quail 2 以降が要る（Panda 1 は AGP 9.0 まで。公式の対応表 https://developer.android.com/build/releases/about-agp ）。0f で AGP を上げたときに、Android Studio の対応を確かめていなかった（記録の漏れ）。2026-10-18 に、利用者が Rabbit 1 で開いてサンプルが動くことを確かめた |
| compileSdk | 35 | 36 | 0g | **37 にしない**。AGP 9 は既定で利用者に同じ compileSdk 以上を求める（AAR の `minCompileSdk`）。37 は Flutter の既定と Unity 6000.4 の上限を超える。`aarMetadata.minCompileSdk = 36` を明示する |
| core-ktx | 1.15.0 | 1.18.0 | 0g | **1.19 にしない**（利用者に compileSdk 37 と AGP 9.1.0 を求める） |
| appcompat | 1.7.0 と 1.6.1 | 1.8.0 にそろえる（外せるなら外す） | 0g | 使っているのは `AppCompatResources` の 1 か所だけ |
| fragment-ktx | 1.8.6 | 1.9.1（`android_library` で明示の依存にする） | 0g | `AndroidDialogFragment` が使うが、今は `appcompat` 経由で入っている |
| activity-compose | 1.8.0 | 1.13.0 | 0g | compileSdk 36 と AGP 8.9.1 を求める（上限の内） |
| lifecycle-runtime-ktx | 2.6.1 | 2.10.0 | 0g | **2.11 にしない**。2.11 は activity-compose と組むと Compose の lifecycle も 2.11 にそろえさせ、利用者に compileSdk 37 と AGP 9.1.0 を求める |
| Compose BOM（サンプルだけ） | 2024.09.00 | 2026.06.01 | 0g | **2026.08.00 以降にしない**（compileSdk 37 と AGP 9.1 以上が要る） |
| material | 1.12.0 | 外す | 0g | `android_library` のコードで使っていない |
| androidx.media | 1.7.0 | 1.8.0 | 0g | androidx.media は 1.8.0 で非推奨になった。Media3 への移行は Media の style を C ABI に入れるとき（D-5 の残り）に検討する |
| targetSdk（サンプル） | 35 | 36 | 0h | Google Play は 2026-08-31 から、新規アプリと更新に API 36 以上を求めている |
| minSdk | 31 | 31 のまま | - | D-18。Unity（25 以上）と Flutter（24 以上）の利用者は 31 に上げる必要がある（今と同じ） |
| NDK | - | r30（30.0.16248370、LTS） | 1a | `ndkVersion` を明示する（AGP 9.3 の既定は r28.2） |
| CMake | - | 3.31.6、`cmake_minimum_required(VERSION 3.22.1)` | 1a | `externalNativeBuild.cmake.version` を明示する（AGP の既定は 3.22.1。公式の文書は 3.10.2 と書くが古い）。CMake 4 は古い `cmake_minimum_required` を拒む |
| androidx.startup | - | 1.2.0 | 1a | |
| UiAutomator | - | 2.4.0 | 0c | テストだけ。AGP 8.1.1 / compileSdk 34 で入るので、0f より前に足せる |
| espresso / ext.junit | 3.6.1 / 1.2.1 | 3.7.0 / 1.3.0 | 0c | テストだけ。aar-metadata が無いので制約は無い |
| GoogleTest | - | 1a で決める | 1a | 8.2 |

この組み合わせで依存が求める AGP の最大は 8.9.1（activity 1.13.0、core 1.18.0、navigationevent 1.0.0 から。Gradle の `.module` を辿って確かめた）なので、**Unity は 6000.0.61f1 以降、6000.3.1f1 以降、6000.4.1f1 以降が対象**になる（6000.0 のそれより前のパッチは AGP 8.3.0 / 8.7.2 で、組めない）。マニュアルの動作環境に書く。

出典: AGP のリリース（https://developer.android.com/build/releases/gradle-plugin ）、AGP 9.0 の変更（https://developer.android.com/build/releases/agp-9-0-0-release-notes ）、KGP と AGP の対応（https://kotlinlang.org/docs/gradle-configure-project.html ）、ライブラリ作者向けの後方互換（https://kotlinlang.org/docs/api-guidelines-backward-compatibility.html ）、Google Play の対象 API（https://support.google.com/googleplay/android-developer/answer/11926878 ）、Unity の Gradle の対応（https://docs.unity3d.com/6000.4/Documentation/Manual/android-gradle-version-compatibility.html ）、Flutter の既定値（flutter/flutter の stable の `gradle_utils.dart`、`FlutterExtension.kt`、`DependencyVersionChecker.kt`）、androidx の AAR の `aar-metadata.properties`（dl.google.com/android/maven2 から取得して確認）、AGP の既定の CMake（AGP のソースの `CmakeLocator.kt`）。

### 8.4 決めないこと

- Maven Central などへの公開（D-17 の C）。別のトピックにする
- `android_library` にあってブリッジに無い機能の C ABI（D-5 の B）。2.0.0 の後に関数を足す
- Android の CI。Windows の段階 7 と同じく、別に行う
- Flutter・Rust・Godot・React Native での動作の確認。2.0.0 で確かめる利用者は Unity（2c）と smoke の C のアプリだけで、ほかはマニュアルに「確かめていない」と書く。手元の Flutter は 3.7.0（fvm）で、Dart が main で動く 3.29 より古い

### 8.5 出典（調査で使った公式の文書）

- JNI Tips（`JNI_OnLoad`、ClassLoader、`RegisterNatives`、`AttachCurrentThread`、Modified UTF-8）: https://developer.android.com/training/articles/perf-jni
- middleware ベンダー向けガイド（1 つの JNI ライブラリ、`c++_static` と version script、Prefab）: https://developer.android.com/ndk/guides/middleware-vendors
- Prefab の公開: https://developer.android.com/build/native-dependencies
- 16 KB のページ: https://developer.android.com/guide/practices/page-sizes
- NDK のリリース: https://developer.android.com/ndk/downloads 、 https://github.com/android/ndk/wiki
- App Startup: https://developer.android.com/topic/libraries/app-startup
- バックグラウンドからの Activity の起動の制限: https://developer.android.com/guide/components/activities/secure-bal
- 非 SDK インターフェースの制限: https://developer.android.com/guide/app-compatibility/restrictions-non-sdk-interfaces
- ARCore の C API（`void*` で `JNIEnv` と Context を受ける例）: https://developers.google.com/ar/reference/c/group/ar-session
- Play Games Services v2 の C API（`Pgs_initialize(JavaVM*, jobject)`）: https://developer.android.com/games/services/cpp/v2/api/group/play-games
- Unity 6 の GameActivity（プレイヤーループがネイティブのスレッドで動く）: https://docs.unity3d.com/6000.4/Documentation/Manual/android-application-entries-game-activity-requirements.html
- Unity の `DllImport`: https://docs.unity3d.com/6000.3/Documentation/Manual/plug-ins-native-dllimport.html
- Flutter の main スレッドの統合（Android / iOS は 3.29）: https://flutter.dev/blog/whats-new-in-flutter-3-29 。無効にする選択肢の削除: https://github.com/flutter/flutter/pull/174408
- Dart の `NativeCallable`: https://api.dart.dev/dart-ffi/NativeCallable-class.html
- `FlutterActivity` の基底クラス: https://api.flutter.dev/javadoc/io/flutter/embedding/android/FlutterActivity.html

### 8.6 設計で決めること（レビュー v1 で挙がったもの）

決定（D-n）ではないが、設計書で必ず決める項目。決める設計書を右に書く。

| 項目 | 設計書 |
|---|---|
| 機能ごとに使う Context（Application / 前面の Activity / 透明な Activity）。Share と設定画面を Application の Context で開くと `FLAG_ACTIVITY_NEW_TASK` が付き、Chooser のタスクの扱いが変わる | C ABI |
| `ntk_android_init` の契約（D-4）と、すべての入口での初期化の確認 | C ABI |
| JNI の作法: `GetEnv` → `AttachCurrentThread`、自分で attach したスレッドだけ `pthread_key` のデストラクタで detach。Go のように OS のスレッドを渡り歩く呼び出し元の扱い。JNI を呼ぶたびの例外の確認と、Kotlin の例外とエラーの値の対応表 | C ABI |
| 文字列の変換: JNI の `NewStringUTF` / `GetStringUTFChars` は Modified UTF-8 なので使わず、Kotlin 側で UTF-8 の `ByteArray` にして受け渡す | C ABI |
| `release` の状態機械（D-6） | C ABI |
| `Common.h` の分け方、共通の部分の置き場所（1 か所か、写して照合か）、`NTK_VERSION` の意味（3.3） | C ABI |
| イベントを保つ件数・期限・順序・重複の扱い（4 章） | Kotlin の API |
| 予約の保存の書き込みを確実にすること。今は `apply()` なので、予約した直後にプロセスが止まると保存が失われ、再起動の後に戻らない（段階 0a で見つけた） | Kotlin の API |
| 透明な Activity の契約（D-7） | Kotlin の API |
| `consumer-rules.pro` の中身: JNI から名前で引くクラスと native メソッド、manifest の Receiver と Activity、Initializer、保存に名前を使うクラス | Kotlin の API・C ABI |
| manifest の merge で利用者に入る権限とコンポーネントの扱い。任意の権限を利用者が選んで入れる形にするか、`tools:node="remove"` の手順を書くか | Kotlin の API |
| ログの規則の例外: 秘密の値（パスワード、入力欄、クリップボードの本文）は伏せる。C / C++ のコードのログの規則も決める。`agent-rules/coding-rules/android.md` を直してから 1b に入る | Kotlin の API |
| `unity-native-plugin` に渡す対応表の範囲: Runtime テストの約 60 件は JSON のテストで意味を失うので、何を基準に作り直すか | C ABI |
