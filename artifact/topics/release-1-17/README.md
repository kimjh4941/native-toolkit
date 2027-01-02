# 1.17.0: 機能を足さない保守のリリース

- 記録日: 2027-01-02
- 分類: 整備（リリースの計画）
- 状態: 未着手。1.16.0 のリリースの後に始める
- 関連: [sdk-maintenance の残りの計画](../sdk-maintenance/plans/2026-12-27-remaining-maintenance-plan.md)（1.16.0 まで）、[2026-yearly-update](../2026-yearly-update/README.md)、[package-registries](../package-registries/README.md)、[agent-interface](../agent-interface/README.md)

## 決定（2027-01-02、利用者）

**1.17.0 は機能を足さない保守のリリースにし、機能は 1.18.0 から足す。** それまでの計画では、機能は 1.17.0 からだった。

- 理由: 不具合が出たとき、道具や依存の更新と新しい機能のどちらが原因かを見分けやすい。利用者も、機能の変更を気にせずに上げられる
- **出す時期は 2027 年 4 月中旬まで。** 全部がそろうのを待たず、下の「必須」がそろえば出す
- Windows App SDK の次の系列がそれまでに出ていなければ、そのとき決め直す

| 期限 | 何が起きるか |
|---|---|
| 2027 年 4 月 | App Store に出すアプリは、iOS 27 の SDK で組む必要がある（[公式](https://developer.apple.com/news/upcoming-requirements/)）。iOS 27 の確かめは済んでいる |
| 2027-04-29 | Windows App SDK の 2 系のサポートが切れる（[公式](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/release-channels)） |

## 行うことと順番

| 順 | 行うこと | 1.17.0 に | 配布物 | この順にする理由・決まり |
|---|---|---|---|---|
| 1 | 古い `dist/`・`docs/`・`manual/` の削除（[repository-size](../repository-size/README.md)） | 関係しない | 変わらない | 1.16.0 のサイトを公開した直後。消す前に利用者の許可を得る。OS ごとに、1 つ前のライブラリの版は残す |
| 2 | Android・iOS・macOS の CI（N50） | 関係しない | 変わらない | 3 と 4 で壊れたときに、すぐ気づけるようにする |
| 3 | macOS 27 と Android 17 の確かめ（N47） | **必須** | 直しが出れば変わる | 新しい OS で動くと言えるようにする。VM の複製は利用者の許可を得てから。[作り直す手順](../../../agent-rules/test-environment.md)を最初から通す（N49） |
| 4 | 道具と依存の更新（Windows App SDK の次の系列を含む） | **必須** | 変わる | このリリースの中心。[毎年の更新の手順](../../../agent-rules/yearly-update.md)のとおり、1 つずつ上げる |
| 5 | メディアの通知を media3 に替える（N45） | 間に合えば | 変わる（公開の API も増える） | 非推奨の部品の置き換え。急がない |
| 6 | 公開のレジストリに出す（[package-registries](../package-registries/README.md)） | 間に合えば | 配り方が変わる | 一度出した版は取り消しにくいので、大きく変わる 1.16.0 より、形が落ち着いた版から出す。Maven Central と SwiftPM を先に |
| 7 | AI の agent 向けの文書（[agent-interface](../agent-interface/README.md)） | 間に合えば | 文書だけなら変わらない | 文書だけなら、サイトの改訂として先に出してもよい |

「間に合えば」のものは、間に合わなければ次のリリースに回す。

## 1.18.0（機能）

- 足す機能の候補の調査は、ファイルを変えないので、1.17.0 の作業の合間に進めてよい。**設計と実装は、1.17.0 を出した後に始める**
- 機能の設計を始める前に、配布物を機能ごとに分けるかを見直す条件の確かめ（N51）を、設計とリリースの手順に入れる

## 次にすること

1.16.0 のリリースを待つ。
