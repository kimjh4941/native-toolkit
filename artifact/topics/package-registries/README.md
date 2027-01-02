# 公開のレジストリに出す（Maven Central・SwiftPM・NuGet）

- 記録日: 2026-12-29
- 分類: 配布（横断課題）
- 状態: 未着手。間に合えば 1.17.0 から出す（2027-01-02、[release-1-17](../release-1-17/README.md)）。1.16.0 では出さない（[sdk-maintenance の段階 5](../sdk-maintenance/designs/2026-12-29-stage5-distribution-design-v2.md)の H8）
- 元の決定: Android の C ABI の D-17（`../android-c-abi/plans/2026-10-03-android-c-abi-decisions.md`）と iOS の同じ決定が「別のトピック」とした

## 何が問題か

今の利用者は、リポジトリか GitHub の Release から配布物を落とし、自分のプロジェクトに置く。版を上げるときも、同じことを手で行う。レジストリに出せば、Gradle・Xcode・Visual Studio から名前と版だけで入れられる。

## 1.16.0 で出さない理由

- 一度出した名前と版は、取り消せないか、取り消しにくい。Android と Windows が 3.0.0 で大きく変わるので、その形が落ち着いてからにする
- 出した後は、リリースのたびに、署名の鍵・アカウント・公開の確かめを 1 人で保つことになる

## 出す先ごとの条件（2026-12-29 に公式の文書で確かめた）

| 出す先 | 要るもの | 今あるもの | 足りないもの |
|---|---|---|---|
| Maven Central | `io.github.kimjh4941` の名前の確かめ（GitHub で登録すれば多くは自動）、sources と javadoc の jar、GPG の署名、MD5・SHA-1、POM の name・description・url・licenses・developers・scm | 名前どおりの Maven の形の置き場（`dist/<版>/android/m2/`）と、POM の大半の項目 | アカウント、GPG の鍵、sources と javadoc の jar。公式の Gradle のプラグインは無く、公式の頁には外部のものだけが並ぶ |
| SwiftPM | xcframework ごとの zip（一番上に xcframework）の URL とチェックサムを書いた `Package.swift` | GitHub の Release の添付（1.16.0 から） | xcframework ごとの zip。`Package.swift` の置き場とタグの形（製品の版と、OS のライブラリの版が違う）。C ABI の framework が `IosLibrary` を要ることの表し方 |
| NuGet | アカウント、`<license>` の入った nuspec、ID。GitHub Actions からは鍵を持たずに出せる（Trusted Publishing） | 2 つの nupkg | アカウント、ID。`NativeToolkit` は一般的な語なので、取られているかを先に見る |
| CocoaPods | - | - | **出さない**。新しい Podspec の受け付けが 2026-12-02 に終わった |

- 出どころ: [Maven Central の条件](https://central.sonatype.org/publish/requirements/)、[名前の登録](https://central.sonatype.org/register/namespace/)、[Gradle での公開](https://central.sonatype.org/publish/publish-portal-gradle/)、[PackageDescription](https://docs.swift.org/package-manager/PackageDescription/PackageDescription.html)、[CocoaPods の知らせ](https://blog.cocoapods.org/CocoaPods-Specs-Repo/)、[NuGet への公開](https://learn.microsoft.com/en-us/nuget/nuget-org/publish-a-package)、[Trusted Publishing](https://learn.microsoft.com/en-us/nuget/nuget-org/trusted-publishing)
- 確かめていないこと: Maven Central の版を消せるか、AAR に sources と javadoc の jar がどう求められるか、SwiftPM の `Package.swift` の置き場とタグの決まり（Apple の頁を読めなかった）

## 着手するときに決めること

1. どれから出すか。推奨: Maven Central と SwiftPM。Android と iOS・macOS の利用者は、手で置く形にいちばん慣れていないため
2. 名前と版の付け方。レジストリの版は、製品の版ではなく OS ごとのライブラリの版になる
3. 公開を手元で行うか、GitHub Actions で行うか
