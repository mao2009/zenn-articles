---
title: "PCエンジン互換BIOS開発：マルチバンク基盤を拡充、81 APIのブラックボックス検証へ"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-12-03"
---

[oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) は、PCエンジンCD-ROM²向けのオープンソースSystem Card互換BIOSを目指すプロジェクトです。

[前回の12月2日版](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-02)では、通常DEV実装が22/81件になったことと、最初のマルチバンクPoC、CIの並列化基盤を紹介しました。

今回、2026年12月3日15時頃までのmainを確認すると、**マルチバンク化の仕組みが単一APIのPoCから汎用化へ進み、ブラックボックステスト用の81件の契約台帳と共通実行器が統合**されていました。

ただし、そのどちらも**純正System CardのABIを検証できた**という意味ではありません。開発用の仕組み、合成テストの結果、商用ゲームに対する真正な互換性を区別して書きます。

## 1. マルチバンク化：単一PoCから共通基盤へ

先日のPoCは、`$3F MA_MUL8U` の処理本体をBank1へ配置し、Bank0のAPI入口から呼び出して戻れることを実験用ROMで示したものでした。

その後、次のPRがmainに統合されました。

| PR | 内容 |
| --- | --- |
| [#1053](https://github.com/mao2009/oss-pce-cd-bios/pull/1053) | バンクごとの配置・空き容量レポート、物理配置とオーバーフローを検証する汎用リンカー |
| [#1050](https://github.com/mao2009/oss-pce-cd-bios/pull/1050) | APIごとに共通化できるfar-call dispatcherのソース構成 |
| [#1049](https://github.com/mao2009/oss-pce-cd-bios/pull/1049) | スロットとバンクの対応台帳、全32バンクの構造検証 |
| [#1048](https://github.com/mao2009/oss-pce-cd-bios/pull/1048) | ビルド入力の由来・SHA-256・昇格条件を厳格に確認するゲート |
| [#1044](https://github.com/mao2009/oss-pce-cd-bios/pull/1044) | Tフラグ・IRQ・MPR・スタック・呼出元バンクを対象とした実コア検証の補強 |

基本的な構成は変わりません。

```text
呼出元
  -> Bank0のAPIテーブル
  -> Bank0のdispatcher
  -> MPR6を切り替えて別バンクのAPI本体へ
  -> Bank0のdispatcherへ復帰
  -> MPR6を戻して元の呼出元へ復帰
```

Bank0にはテーブル、起動処理、ベクタを保持し、追加バンクにAPI本体を置くという設計です。ROMイメージは**256KiB固定**、Bank0の診断用`$E800`境界を侵食しないことも継続して確認しています。

[#1053](https://github.com/mao2009/oss-pce-cd-bios/pull/1053)では、宣言されていないバンクや物理的におかしな配置を拒否するようになりました。[#1049](https://github.com/mao2009/oss-pce-cd-bios/pull/1049)では、どのスロットをどのバンクへ置くかを台帳と構造検証に結び付けています。

[#1044](https://github.com/mao2009/oss-pce-cd-bios/pull/1044)の報告には、固定版Geargrafxでの**GREEN 7件・RED検出6件**が記録されています。ただし、**T=1での途中動作やIRQ再入は依然UNVERIFIED**。特定条件下の成功をすべての呼出し状況へ一般化することはしていません。

これらは引き続き**experimental profile向け**です。通常DEV ROMが全面的にマルチバンクへ移行したわけではなく、実験用バリアントから正式構成へ昇格するには追加の証拠と承認が必要です。

## 2. 81スロット分のブラックボックス契約台帳

もう一つの大きな進展が、[PR #1057](https://github.com/mao2009/oss-pce-cd-bios/pull/1057) です。

これは、既存のAPI台帳・DEV実装台帳・ABI台帳・参照JSRゲートを元に、**ブラックボックステスト専用の81行の契約台帳を自動生成する仕組み**です。

独自に管理するのはブラックボックス検証に固有の追加項目だけ。候補API名や実装状況を別の場所で重複管理せず、正本から導出できるようにしています。

現時点で生成される台帳の概要は次のとおりです。

- DEV実装 **22/81**、未実装スタブ **59/81**
- ブラックボックス検証状態は全81件が**`BB_UNTESTED`**
- 純正ABI VERIFIED **0/81**
- 純正BIOS JSR許可 **0/81**
- リリース判定 **false**

つまり、**「全81 APIのブラックボックステストに成功」ではなく、「全81 APIの検証状態を正しく追跡できるようになった」**という成果です。

台帳には`BB_CONTRACT_DEFINED`、`BB_DEV_BEHAVIOR_VERIFIED`、`BB_SYNTHETIC_VERIFIED`、`BB_STUB_STOP_VERIFIED`、`BB_BLOCKED_ABI`などを区別する状態モデルが用意されています。検証結果に応じて段階を分けられるものの、今回のマージで自動的に検証済みへ昇格することはありません。

## 3. 共通ランナーは5ケースのPoCまで

続いて [PR #1058](https://github.com/mao2009/oss-pce-cd-bios/pull/1058) では、既存のGeargrafx/IPL/API入口プローブを再利用した**共通ブラックボックステストランナー**が統合されました。

初期構成は、数学`$3F`、RAM`$3E`、デバイス`$2E`、未実装`$02`、実験用バンク切り替え`$3F`の**5ケース**です。

ケースごとにプローブを分離し、cold/warmの観測、スタック・MPR・RAMの確認、タイムアウトや異常判定、1ケースだけの再実行などを備えています。期待値はBIOSの実行結果からコピーせず、数学的な事実やプロジェクト定義の契約から導出します。

ただし、今回のPRには重要な残件があります。

- **新しい共通ランナーと81行台帳の本格的な連動は未完了**
- VRAM、CD、ADPCM、バックアップRAM、IRQなどの観測対象はケースに応じた拡張が必要
- **このPRのHEADでの実コア実行証拠はNOT_RUN**
- マルチバンクケースは意図的に`BLOCKED_EXPERIMENTAL_IMAGE`

したがって、現段階では**ランナーの構造とホストテストが整ったPoC**であり、「5 APIの実コアテストがすべてPASSした」とは言えません。

## 4. CI高速化：実コア分割の仕組みが統合

前回は、stagingの重い`test-real-core`を分割しない限り、外側のジョブを並列化しても大きな短縮が得られないと書きました。

その後、[PR #1052](https://github.com/mao2009/oss-pce-cd-bios/pull/1052) が統合され、**stagingの実コアテストをdirectと4つのshard（rc-0〜rc-3）へ分ける経路**が追加されました。

独立したジョブで実行し、SHA、run ID、固定版ツールチェーン、テスト範囲、成功・失敗の証拠を突き合わせる集計方法です。未実行・欠落・重複・改ざんされた証拠は成功扱いしません。Required CIのテスト群や判定は変更していません。

PRで示された従来の実コア処理時間は約**1,671秒**。分割後の見積りは約**1,181秒＋追加オーバーヘッド**で、約29%の短縮という数字が出ています。

ただしこれは、既存の異なる実測を使った**保守的な推計**です。**分割後のCI実測時間ではありません**。当初目標の60%短縮を達成したとも言えません。

また、[PR #1051](https://github.com/mao2009/oss-pce-cd-bios/pull/1051)ではDEVリリース拒否ゲートを独立ジョブへ抽出、[PR #1060](https://github.com/mao2009/oss-pce-cd-bios/pull/1060)では余分なscope依存辺を整理して計測台帳を整備しました。どちらも既存のRequired判定を維持したままの改善です。

## 5. 未確定ABIと開発の安全性

ほかにも、いくつか重要な調査・基盤PRが統合されています。

[PR #1028](https://github.com/mao2009/oss-pce-cd-bios/pull/1028) は`$47 MA_ATNI`のDEV専用・限定実装ソースを追加しましたが、**DEV台帳・公式カウントの変更は含めていません**。そのため、今回のmain台帳を23/81とは数えず**22/81のまま**とします。

[PR #1029](https://github.com/mao2009/oss-pce-cd-bios/pull/1029) は`$50`のMA_DIV8U/MA_CBASISの契約上の不一致を調査し、仮説モデルを追加しましたが、**`BLOCKED_ABI`を維持**しました。

[PR #1031](https://github.com/mao2009/oss-pce-cd-bios/pull/1031)は`$1D BM_FILES`の契約調査、[PR #1030](https://github.com/mao2009/oss-pce-cd-bios/pull/1030)は`$25/$1C`の観測条件を整備したもので、いずれも真正ABIの実装や商用媒体の実測を行ったという主張ではありません。

[PR #1027](https://github.com/mao2009/oss-pce-cd-bios/pull/1027)は`$4A`の限定観測用アダプターを整理しましたが、**純正BIOSを実行するエンジンは接続せず、参照JSRの恒久ゲートを解除していません**。

[PR #1026](https://github.com/mao2009/oss-pce-cd-bios/pull/1026)は実験媒体の識別方法を調整し、失敗時に拒否する検証は維持。[PR #1032](https://github.com/mao2009/oss-pce-cd-bios/pull/1032)では、将来の正当なDEV進捗を不必要に拒否するテストを修正しています。

独立レビューに使用するモデルが利用できない場合の扱いも、[PR #1063](https://github.com/mao2009/oss-pce-cd-bios/pull/1063) で文書化されました。代替候補も独立・読取り専用レビューの条件を守り、検証できなければBLOCKEDとします。

## 2026年12月3日15時時点の状況

確認したmainは`195175ff`（PR #1029統合後）です。

| 項目 | 状態 |
| --- | ---: |
| 通常DEV台帳の実装件数 | **22 / 81** |
| 未実装スタブ | **59 / 81** |
| ブラックボックス検証台帳 | **81行、全件BB_UNTESTED** |
| 純正System Card ABI VERIFIED | **0 / 81** |
| 参照BIOS JSR許可 | **0 / 81** |
| 正式DEV_CALLABLE承認 | **0** |
| 商用ゲームのタイトル画面 | **未確認（G5_OBSERVED=false）** |
| リリース適格性 | **`release_eligible=false`** |

今回は、コードを増やすだけでなく、**将来のバンク追加を安全に扱うための構造検証、全81候補APIの検証台帳、共通テストランナー、CIの分割実行基盤**が揃ってきた回でした。

もちろん、互換BIOSの完成にはまだ距離があります。現状の土台を使って、各APIの検証を実際の観測結果と対応させていくのが次の課題です。

リポジトリ: https://github.com/mao2009/oss-pce-cd-bios

主要PR: [#1053 マルチバンクリンカー](https://github.com/mao2009/oss-pce-cd-bios/pull/1053) / [#1052 実コアテスト分割](https://github.com/mao2009/oss-pce-cd-bios/pull/1052) / [#1057 ブラックボックス契約台帳](https://github.com/mao2009/oss-pce-cd-bios/pull/1057) / [#1058 共通ランナー](https://github.com/mao2009/oss-pce-cd-bios/pull/1058)

※ 本プロジェクトはNEC・Hudsonなどの権利者とは無関係です。純正BIOSや市販ゲーム由来のバイト列・抽出コード・媒体内容を公開・再配布するものではありません。
