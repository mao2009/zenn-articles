---
title: "PCエンジン互換BIOS開発：通常DEVのマルチバンク化を統合、23/81 APIへ。実コア検証も前進"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-12-10"
---

[oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) は、PCエンジンCD-ROM²向けのオープンソースSystem Card互換BIOSを目指すプロジェクトです。

[前回の12月9日版](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-09)では、純正BIOSのRUN入力条件でのCDアクセス観測と、出力リングのオーバーフローによる誤った推論を訂正した話を紹介しました。

今回は、**通常DEV ROMのマルチバンク化がmainへ統合されたこと**、そして **DEV専用APIが23/81件に増えたこと**が大きな変化です。さらに、実コアでの各APIの挙動検証と、CD実行系・純正BIOSの契約調査も進みました。

この文章は**2026年12月10日12時08分頃（JST）のmain `062206a84bc8`**を基準にしています。すべて開発用の検証結果であり、**純正System CardとのABI一致や市販ゲームの起動成功を宣言するものではありません**。

エミュレータやファームウェア開発に関心のある方向けに補足すると、DEVはプロジェクト独自の開発用ROMを指し、純正互換性を保証するものではありません。マルチバンク化は切替可能なROM領域にコードを分散する手法で、ABIはバイナリレベルの呼出し規約です。今回は配置の改善と、独自実装・純正BIOSそれぞれの検証を分けて紹介します。

## 1. 実験から通常DEVへ：マルチバンク構成が統合

これまでは、APIテーブルを置くBank0のコード領域が逼迫し、数バイト単位のコード削減も繰り返してきました。実験用ROMでは別バンクへAPI本体を置くPoCができていましたが、通常DEV ROMへの移行は未完了でした。

[PR #1106](https://github.com/mao2009/oss-pce-cd-bios/pull/1106)が12月9日に統合され、**通常DEVのビルド経路に正式なマルチバンク配置が導入**されました。現在の対応は次の2つです。

| API | 通常DEVの配置 |
| --- | --- |
| `$3F MA_MUL8U` | Bank1の処理本体＋Bank0のdispatcher |
| `$45 MA_SIN` | Bank3の処理本体＋Bank0のdispatcher |

呼び出しの入口はBank0のAPIテーブルに残したまま、MPR6で別バンクを選択し、本体の実行後に元のマッピングへ復帰します。

```text
API入口 (Bank0)
  → Bank0 dispatcher
  → MPR6を保存・切替
  → Bank1/Bank3の処理本体
  → dispatcherへ戻る
  → MPR6を復元
  → 呼出元へ戻る
```

この移行では、**スタックポインタが低い値のときの不具合**も修正されました。インデックス付きスタック参照がページを越えて別のRAMを読み、MPR6の復帰値や計算結果を壊すことがあったため、スタックページ内の参照方法を見直しています。

修正後は、固定版Geargrafxで`MA_SIN`の256角度、複数のSP初期値・MPR6値、`MA_MUL8U`、バンクをまたぐ呼出元復帰などを検証しています。[PR #1128](https://github.com/mao2009/oss-pce-cd-bios/pull/1128)では、MPR6復元の破損をわざと作った変異体も正しく拒否できることを確認しました。

ROMは従来どおり**256KiB固定**。予約された`$E800-$EFFF`を未使用のまま保つ制約も維持しています。なお、**すべてのAPIが別バンク化されたわけではありません**。

## 2. `EX_DSPON $32` がDEV実装に追加され、23/81件へ

[PR #1103](https://github.com/mao2009/oss-pce-cd-bios/pull/1103)も12月9日に統合され、DEV専用の`EX_DSPON`（`$32`）が通常ROMに追加されました。

この処理はVDCのCR制御を対象としますが、純正BIOSの契約を真似たと断言できるものではありません。プロジェクト独自のCR-shadow規約に基づいた、限定的な開発用実装です。

- `$2503==$A5`という初期化マーカーを確認する。
- 有効なら`$2502`のCR-low shadowにBB/SBビットを設定し、VDC R05へ反映する。
- 不正な初期化状態なら書込みを拒否する。
- A/X/Y/P・SPやMPR0を、定義した範囲で保存・復元する。

統合PRには、固定版Geargrafxで**正常8ケースと変異体7件の拒否**が記録されています。ROMとデバッグシンボルの対応を信頼できる再ビルド結果から検証する仕組みも強化されました。

これにより、mainの正規台帳`spec/dev_implementations.json`では、**独自DEV実装23/81件、未実装スタブ58/81件**となりました。READMEの表示も23/81件に更新されています。

ただし、全81候補は引き続き`NOT_READY`。**DEV実装に数えられることと、純正ABIがVERIFIEDになることは別**です。

## 3. 実コア検証を「実装とは別の成果」として積み上げる

実装を増やすだけでなく、既存のDEV用処理を実際のエミュレータコア上で動かし、保存・副作用・拒否条件を詳しく確かめるPRも多数統合されました。

| API・領域 | 今回追加・拡充された証拠 | 主なPR |
| --- | --- | --- |
| `EX_IRQOFF $2D` | Iフラグ設定、レジスタ・RAM保存、異常変異の拒否。後続でdev-integrationへ接続 | [#1124](https://github.com/mao2009/oss-pce-cd-bios/pull/1124)、[#1150](https://github.com/mao2009/oss-pce-cd-bios/pull/1150) |
| `EX_SETRCR $38` / `EX_SETDMA $3B` | VDCレジスタ書込みや範囲外入力、保存条件を実コアで確認 | [#1113](https://github.com/mao2009/oss-pce-cd-bios/pull/1113) |
| `EX_SETRED $39` | VDC読出しアドレス設定の実コア経路を検証 | [#1129](https://github.com/mao2009/oss-pce-cd-bios/pull/1129) |
| `EX_SCRSIZ $23` | 境界条件を含む8ケースと変異体4件、CI接続 | [#1137](https://github.com/mao2009/oss-pce-cd-bios/pull/1137) |
| `EX_BGON $2E` | 初期化済み状態、低SP、shadow未反映変異などを検証 | [#1134](https://github.com/mao2009/oss-pce-cd-bios/pull/1134) |
| `EX_SETDMA $3B`の詳細 | DESR値・拒否時の不変性を8ケース＋変異体2件で確認 | [#1147](https://github.com/mao2009/oss-pce-cd-bios/pull/1147) |

例えば`EX_SETDMA`では、DESRと一部VDCレジスタの読戻しを確認する一方、プローブで観測していない`SOUR`・`LENR`・`DVSSR`は**未観測**として明示しています。

[PR #1114](https://github.com/mao2009/oss-pce-cd-bios/pull/1114)では、合成DEVプローブを使ってCD-ROM RAM **64KiB全域**を、各アドレスに依存する2種類のパターンで読み書き検証しました。8バンク×8192バイトを網羅し、境界やMPRの切替も確認しています。ただし、**実機での結果やCD-DMAによる書込みの検証ではありません**。

[PR #1134](https://github.com/mao2009/oss-pce-cd-bios/pull/1134)の時点では、Bank0のOVERRIDES終端は`$E79F`で、`$E800`まで**96バイトの余裕**と報告されています。これは測定した構成の値であり、将来のAPI追加すべてが無条件に収まるという意味ではありません。

## 4. CD系：連続READとRAMロード、しかし`CD_EXEC`のABIは未確定

CD系にも具体的な進展があります。

[PR #1127](https://github.com/mao2009/oss-pce-cd-bios/pull/1127)と[PR #1153](https://github.com/mao2009/oss-pce-cd-bios/pull/1153)では、**連続する2回のREAD**を含む自作のCDLOAD_EXEC実験を検証しました。

成功する2回目のREADでステージングバッファが更新されること、2回目が失敗した場合に最初の読込み結果を保持すること、SCSIフェーズの順序やSP/MPRの一部を確認しています。拡張後の報告は**21シナリオ（cold/warm）**です。ただし2回のREADの間の観測はプローブの**32バイト先頭領域**などに制約が残ります。

[PR #1135](https://github.com/mao2009/oss-pce-cd-bios/pull/1135)では、既存の1セクタREAD経路を再利用して、検証済みのRAM宛先に2048バイトをコピーする**実験専用のRAMロード補助処理**が統合されました。無効な媒体・長さ・宛先の条件では、転送に入る前に拒否します。

重要なのは、**このPRの実コア実行は環境上のツール不足でNOT_RUNだった**点です。合成ホストテストを通過したことと、今回の補助処理が実コアでPASSしたことは同義ではありません。

さらに[PR #1133](https://github.com/mao2009/oss-pce-cd-bios/pull/1133)は、`CD_EXEC $05`について、呼出元から分かる事実、未確認のcallee契約、DEV専用fixtureを分類しました。

しかし**`CD_EXEC $05`そのものは未実装**です。正常時の制御移譲、失敗時の返値、レジスタやMPRの扱いなどは分かっていません。読み込みができることを、そのまま純正`CD_EXEC`の再現とは見なしません。

## 5. `EX_VSYNC $29`は、分からないままにしておく

[PR #1136](https://github.com/mao2009/oss-pce-cd-bios/pull/1136)では、`EX_VSYNC $29`の契約を調べ、**`BLOCKED_ABI`を明記する**判断が統合されました。

VBlankを待てばよいと単純化しがちですが、VDCステータスの読取りにはラッチやIRQへの副作用があります。純正System Card側の入力・戻り値・待機条件・IRQ処理などが未確定の段階で、単なるポーリング待ちや保存だけのスタブを`EX_VSYNC`として実装するのは危険です。

したがって、**実装しないこと自体が正しい進捗**です。未確認部分を埋めたふりをしない方針を維持しています。

## 6. 純正BIOSのTABLE呼出しを追加のcaller範囲で調査

[PR #1132](https://github.com/mao2009/oss-pce-cd-bios/pull/1132)では、純正BIOSを外部観測するAPI-entryプローブに、通常のWRAM呼出元だけでなく、**BIOS内部からTABLEを呼ぶ経路を区別できるcallerスコープ**を追加しました。

報告された純正BIOSの合成ディスク観測では、**coldおよびwarm-mediaそれぞれ1,000万命令**の範囲で、WRAM呼出元のTABLE到達は0件、BIOS領域との**和集合スコープ**でもTABLE到達は0件でした。

ただし、和集合の非TABLE遷移数をBIOS内部専用の数と誤記しないよう訂正しています。また、**修正後のBIOS内部専用スコープで純正BIOSを再実行したわけではありません**。TABLE到達0件は同一条件下の集合包含関係からの推論であって、新しい専用実測ではありません。

対象とした`EX_VSYNC`、`CD_EXEC`、`EX_DSPON`、`EX_BGON`の4候補×cold/warmは、**8ケースすべてINCONCLUSIVE**。測定時間内に自然なTABLE入口へ到達しないことは、これらのAPIが存在しないという証拠にはなりません。

参照JSRゲートは解除しておらず、特定APIを強制実行する方法も採っていません。

## 12月10日12時時点の状況

| 項目 | 状態 |
| --- | ---: |
| 通常DEV独自API実装 | **23 / 81** |
| 未実装スタブ | **58 / 81** |
| 通常DEVマルチバンク構成 | **統合済み（対象は一部API）** |
| 純正BIOS ABI VERIFIED | **0 / 81** |
| 純正BIOS JSR許可 | **0 / 81** |
| Owner承認DEV_CALLABLE | **0** |
| 市販ゲームのタイトル画面 | **未確認（`G5_OBSERVED=false`）** |
| リリース適格性 | **`release_eligible=false`** |

なお、`EX_BGOFF $2F`の実装[PR #1146](https://github.com/mao2009/oss-pce-cd-bios/pull/1146)や、API-entryプローブ強化[PR #1148](https://github.com/mao2009/oss-pce-cd-bios/pull/1148)などは**この時点では未マージ**なので、mainの完成機能に含めていません。

今回は、マルチバンク化の正式統合という**構造的な前進**と、既存DEV APIに対する**本当に観測した内容を増やす進展**が重なりました。

それでも`CD_EXEC`や`EX_VSYNC`、純正BIOSとの一致には未解決の課題があります。**「動く部分が増えた」と「互換性を証明した」を混ぜないこと**は、引き続き大切にしていきます。

リポジトリ: https://github.com/mao2009/oss-pce-cd-bios

主なPR: [#1106 通常DEVマルチバンク](https://github.com/mao2009/oss-pce-cd-bios/pull/1106) / [#1103 EX_DSPON](https://github.com/mao2009/oss-pce-cd-bios/pull/1103) / [#1132 純正TABLE観測](https://github.com/mao2009/oss-pce-cd-bios/pull/1132) / [#1135 実験RAMロード](https://github.com/mao2009/oss-pce-cd-bios/pull/1135) / [#1136 EX_VSYNC契約](https://github.com/mao2009/oss-pce-cd-bios/pull/1136)

※ 本プロジェクトはNEC・Hudsonなど各権利者とは無関係です。純正BIOS・市販ゲームのコード、バイト列、媒体内容は配布していません。純正BIOSの外部観測は許可されたローカル・読取り専用条件で行っています。
