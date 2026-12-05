---
title: "PCエンジン互換BIOS開発：DEV APIが22/81へ。マルチバンク実験とCI並列化の現在地"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-12-02"
---

[oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) は、PCエンジンCD-ROM²向けにオリジナルのオープンソースSystem Card互換BIOSを目指すプロジェクトです。

[前回の12月1日版](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-01)では、81候補APIに対するホストテスト基盤の拡充を取り上げました。

今回は、**通常DEV ROMの独自API実装数が18件から22件へ増えたこと**と、ROM容量の制約を乗り越えるための**マルチバンク実験がmainへ統合されたこと**が主題です。CI並列化も一段進みました。

2026年12月2日18時頃の `main` `682ac8cb` を基準にしています。これは開発・診断用の進捗であって、**市販ゲーム互換BIOSの完成報告ではありません**。

## 通常DEVの独自実装が18/81から22/81に

前回の記事公開時点では、通常DEV ROMの実装は18/81件、未実装スタブは63/81件でした。

その後、次の4件がmainに統合されました。

| 候補API | DEV専用に実装した範囲 | PR |
| --- | --- | --- |
| `$2D EX_IRQOFF` | CPUの割込み禁止フラグIを設定する限定処理。VDCや割込み制御器は操作しない | [#1009](https://github.com/mao2009/oss-pce-cd-bios/pull/1009) |
| `$3B EX_SETDMA` | VDCのDMA転送先アドレスレジスタDESRへの設定。DMA転送の開始はしない | [#1013](https://github.com/mao2009/oss-pce-cd-bios/pull/1013) |
| `$39 EX_SETRED` | VDCのVRAM読出しアドレスレジスタMARRだけを設定する | [#1015](https://github.com/mao2009/oss-pce-cd-bios/pull/1015) |
| `$38 EX_SETRCR` | VDCのRCRレジスタに値を設定する。CRなど他のレジスタは対象外 | [#1014](https://github.com/mao2009/oss-pce-cd-bios/pull/1014) |

これで、通常DEV ROMは**22/81件が独自実装、59/81件が未実装スタブ**になりました。

ただし、これらはプロジェクト自身が定義した**DEV専用の処理**です。純正System Cardの入出力規約や副作用を独立に証明したわけではなく、81件すべてが台帳上は `NOT_READY` のままです。純正ABI VERIFIEDは依然0/81です。

また、`$4A`用の限定的な受動観測ゲートを追加した [PR #1017](https://github.com/mao2009/oss-pce-cd-bios/pull/1017) も統合されました。これは**明示的な条件で観測可否を判定する補助レイヤー**で、純正BIOSの実行許可を与えるものではありません。永続的な参照JSRゲートは0/81のままです。

## README・Pages・status.mdも22件へ同期

実装が増えると、コードだけではなく公開ドキュメントも古くなります。

[PR #1022](https://github.com/mao2009/oss-pce-cd-bios/pull/1022) では、日本語・英語のREADME、概要SVG、公開Pages、`docs/status.md`、`docs/pages.md`、機械可読の紹介ページなどを**22実装・59スタブ**へ合わせました。

単なる数値置換でなく、台帳から導いた期待値をチェックするテストも増やしています。過去の18件時代の記録は歴史として残し、今の状態と混同しないようにしています。

## なぜマルチバンク化が必要なのか

開発用BIOSのROMイメージは256KiBですが、**256KiBすべてをAPI本体に自由に使えるわけではありません**。

HuC6280のメモリマッピング、共通のAPIテーブル、リセット・割込みベクタ、診断プローブ用の予約領域などにより、特にBank0の`OVERRIDES`領域には厳しい配置制約があります。境界`$E800`を越えてよい、という話にはできません。

そこで、共通API入口をBank0に残し、処理本体を別バンクへ配置して呼び出す設計を進めています。

[PR #1023](https://github.com/mao2009/oss-pce-cd-bios/pull/1023) では、`$3F MA_MUL8U` を対象に、**実験専用ROMでのマルチバンクPoC**を統合しました。

概念的には次の構成です。

```text
呼出元
  ↓ APIテーブル ($E0BD)
Bank0 共通dispatcher ($E000-$FFFF, MPR7)
  ↓ MPR6をBank1へ一時切り替え
Bank1 API処理本体 ($C000-$DFFF)
  ↓ RTSでdispatcherへ復帰
MPR6を復元
  ↓ RTSで元の呼出元へ復帰
```

重要なのは、`MPR7`を切り替えず、テーブルやベクタをBank0に保持し、**呼出元への復帰前にMPR6を元に戻す**ことです。スタックとレジスタの保存・復元も厳密に検証しています。

PR報告では、**通常DEV ROMのバイト同一性**を保ちつつ、実験ROMのサイズは従来どおり262,144バイト（256KiB）。固定版Geargrafxによる合成実コア検証と、失敗を検出する負例も通過しました。

これは「別バンクにAPI本体を置いて戻れる」ことを特定条件で示した成果です。**通常DEV ROM全体がマルチバンク方式になったわけではありません**。

## 形式的な移行規約と、まだ残る制約

PoCの後、[PR #1042](https://github.com/mao2009/oss-pce-cd-bios/pull/1042) で正式な移行設計・構造テストを追加しました。

共通Bank0にはAPIテーブル・ベクタ・dispatcherを置き、追加バンクにはAPI処理本体だけを置くこと、スロットとバンクの対応を台帳で管理することを定めています。

ただしPoCの確認範囲は、**`T=0`、`I=1`、所定のMPR・スタック条件**を持つ合成実行です。`T=1`時の動作やIRQ再入などは未検証として残っています。ここを確認せず、ほかのAPIに無条件に展開することはしません。

ROM容量対策も並行しています。[PR #1043](https://github.com/mao2009/oss-pce-cd-bios/pull/1043) では`MA_SQRT`の処理を3バイト削減し、報告されたOVERRIDES終端を`$E7E7`、`$E800`までの余裕を`$18`バイトとしています。

その一方、[PR #1046](https://github.com/mao2009/oss-pce-cd-bios/pull/1046) の容量調査は、未解消の候補について**BLOCKED_CAPACITYを維持**しました。数バイト削減したからといって、すべての追加APIが配置できるようになったわけではありません。

## CIの並列化：基盤は統合、60%短縮は未達

テストが増えるにつれ、CIの長さも大きな課題になっています。

[PR #1041](https://github.com/mao2009/oss-pce-cd-bios/pull/1041) では、staging用実行器に、依存関係を考慮したDAG波スケジューリングと`--jobs`指定を追加しました。並列時の停止処理やタイムアウトもテストしています。

ただし、**既定値は`--jobs 1`の逐次実行**。検証していない組み合わせを無理に並列化せず、共通のビルド成果物を読み書きする処理は直列に戻します。

実測ではL3の主要工程が次のように重くなっています。

| 工程 | 報告された実行時間 |
| --- | ---: |
| `test-real-core` | 約1,671秒 |
| `test` | 約356秒 |
| `dev-integration` | 約159秒 |

この条件では、コマンド単位の並列化によるL3全体の短縮は**ほぼ0%**でした。つまり、当初検討していた**60%短縮は未達成**です。

大きなボトルネックは`test-real-core`自体にあります。[PR #1047](https://github.com/mao2009/oss-pce-cd-bios/pull/1047) ではstagingでの実コアテスト分割を加算的に追加し、さらに分割実行の取り組みが続いています。ただし、公開時点でそれを「60%高速化達成」とは書けません。

## 12月2日18時時点の現在地

確認した`main`は`682ac8cb`（PR #1047統合後）です。

| 指標 | 状態 |
| --- | ---: |
| 通常DEV独自API | **22 / 81** |
| 未実装スタブ | **59 / 81** |
| 純正ABI VERIFIED | **0 / 81** |
| 純正BIOS JSR許可 | **0 / 81** |
| Owner承認DEV_CALLABLE | **0** |
| 市販ゲームのタイトル画面 | **未到達（`G5_OBSERVED=false`）** |
| リリース | **`release_eligible=false`** |

今回の進歩は、**実装が実際に4件増えたこと、容量制約に対する別バンク方式が実コアで検証できたこと、CIのボトルネックを数字で明らかにしたこと**です。

互換BIOSの完成まではまだ距離があります。それでも、残りのAPIを無理にBank0へ詰め込むだけでなく、設計そのものを改善しながら進める段階に来ています。

リポジトリ: https://github.com/mao2009/oss-pce-cd-bios

主要PR: [#1022 ドキュメント同期](https://github.com/mao2009/oss-pce-cd-bios/pull/1022) / [#1023 マルチバンクPoC](https://github.com/mao2009/oss-pce-cd-bios/pull/1023) / [#1041 CI並列実行基盤](https://github.com/mao2009/oss-pce-cd-bios/pull/1041) / [#1042 正式移行設計](https://github.com/mao2009/oss-pce-cd-bios/pull/1042)

※ 本プロジェクトはNEC・Hudson等の権利者とは無関係です。純正BIOSや市販ゲーム由来のデータ・コードを公開・再配布するものではありません。

## 関連する開発進捗

- [次回の開発進捗：2026-12-03](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-03)
