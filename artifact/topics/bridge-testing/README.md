# ブリッジ層の検証負債

- 記録日: 2026-08-15
- 分類: 横断課題（機能単位でも 1 チケット単位でもない）
- 関連: 設計書 `2026-08-02-ios-clipboard-design-v4.md` の T-11b（I-08 / I-09）

> **2026-11-22 の追記（iOS）:** iOS の Objective-C ブリッジ（`UnityIos*ManagerBridge.m`）と `ios/UnityIosPlugin` は、
> iOS 2.0.0（製品 1.14.0）で削除した（`artifact/topics/ios-c-abi/` の段階 3）。Unity から呼ばれる境界は、
> 汎用の C ABI `IosLibraryCApi`（`ntk_*` の 134 関数）に置き換わった。この境界は `IosLibraryCApiTests`
> （C ABI の関数を直接呼ぶ。NULL のハンドラ、文字列の寿命、コールバックのスレッドを含む。シミュレーターで通常・ASan・TSan）と
> `IosLibraryCApiUITests` で確かめる。実行は `scripts/ios/test_ios.sh --capi` と `--capi-ui`（`artifact/topics/ios-c-abi/README.md` の 7 章）。
> このため、下の iOS の現状・図・優先度・DoD は当時の記録として残す。iOS の分はこのトピックでは閉じた。
> macOS の Objective-C ブリッジ（`mac/UnityMacPlugin`）は残っていて、このトピックの対象として残る。

> **2026-12-06 の追記（macOS）:** macOS の Objective-C ブリッジ（`mac/UnityMacPlugin`）も、macOS 2.0.0（製品 1.15.0）で
> 削除した（`artifact/topics/macos-c-abi/` の段階 3）。境界は汎用の C ABI `MacLibraryCApi`（`ntk_*` の 104 関数）に
> 置き換わり、`MacLibraryCApiTests`・`MacLibraryCApiHostlessTests`（VM で通常・ASan・TSan・Rosetta の x86_64）と
> `MacLibraryCApiUITests` で確かめる。実行は `scripts/mac/test_mac.sh --capi` と `--capi-ui`。これで全 OS のブリッジが
> C ABI に置き換わり、このトピックの対象は残っていない。下の macOS の記述も当時の記録として残す。

## 何が問題か

Unity から呼ばれる **Objective-C ブリッジ（`.m`）を通るテストが、iOS の 4 機能すべてに存在しない。**

```
Unity C# (DllImport)              ← unity-native-plugin リポジトリの担当
        ↓
UnityIos*ManagerBridge.m          ← ここを通るテストがゼロ
        ↓
UnityIos*Manager (Swift)
        ↓
Ios*Manager (Swift)
```

Clipboard 実装時に発見した。Clipboard 固有ではなく、**リポジトリの構造的な穴**である。

## iOS の現状（2026-08-15 実測）

| 機能 | Swift facade | ObjC ブリッジ | テスト |
|---|---|---|---|
| Clipboard | あり | `.m` あり | JsonParser 197 行 + CallbackContract 189 行 |
| Notification | あり | `.m` あり | JsonParser 414 行のみ |
| Share | あり | `.m` あり | JsonParser 97 行 + Manager 24 行 |
| **Dialog** | あり | `.m` あり | **なし** |

`UnityIosPluginTests.swift` は 17 行のテンプレート。
テストコード中の C 関数呼び出しは **0 件**（`grep -c "clipboard_\|dialog_\|notification_\|share_"`）。

**Notification / Dialog / Share は、この状態で v1.8.0 として出荷済み。**

## 他プラットフォーム

**未調査。** Android の JNI 層、Windows の C API 層にも同じ穴がある可能性がある。着手時にまず確認すること。

（2026-11-22 の追記: Windows は 1.12.0 で `WindowsLibraryCApi` とそのテスト（`windows-architecture`）、Android は 1.13.0 で
`android_library_capi` とそのテスト（`android-c-abi`）に置き換わった。どちらも Unity 専用のブリッジは無くなった）

## 責任分界

Unity 側の実装・検証は `https://github.com/kimjh4941/unity-native-plugin` へ移管した。境界は次のとおり。

| 層 | 担当 |
|---|---|
| C# ↔ native | unity-native-plugin |
| **ObjC ブリッジ ↔ Swift facade** | **native-toolkit（本リポジトリ）** |
| Swift facade ↔ ライブラリ本体 | native-toolkit |

xcframework を渡す側として、**渡す前にブリッジ経路を検証しておく**のが本リポジトリの責任範囲。
C# 側のテストだけでは、不具合が C# / ObjC / Swift のどこにあるか切り分けられない。

## この層でしか出ない不具合

| 例 | なぜ他層で見つからないか |
|---|---|
| ブロック引数の `bool` と `BOOL` の不一致 | 型が合わないと C# からは「たまに壊れる」としか見えない |
| C 文字列の寿命（解放後参照） | 同上 |
| NULL ハンドラの扱い | Swift 側テストでは NULL を渡せない |
| callback の呼び出しスレッド | C# 側からは observable でないことがある |

## 優先度

カバレッジの薄い順。

```
Dialog（テストゼロ） > Notification > Share > Clipboard
```

Clipboard は 4 機能中もっとも手厚い。**この課題は Clipboard のリリースを止める理由にしない**
（既存 3 機能と同条件のため）。

## DoD（着手時）

- [ ] Android / Windows のブリッジ層に同じ穴があるか調査する
- [ ] 各機能の全 endpoint を ObjC 側から直接呼ぶ統合テストを追加する
- [ ] NULL ハンドラ、C 文字列の寿命、callback スレッドを含める
- [ ] Dialog を最優先で着手する
- [ ] 着手時にチケットを割り当てる（本ファイルはチケット化前の記録）

## 備考

本ファイルは**チケットを立てずに記録だけ残したもの**。着手を決めた時点でチケット化し、
必要なら企画書・設計書を `artifact/topics/bridge-testing/plans/` `artifact/topics/bridge-testing/designs/` へ起こす。
