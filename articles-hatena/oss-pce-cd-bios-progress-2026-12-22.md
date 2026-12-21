---
title: "PCエンジン互換BIOS開発：30/81 APIへ。ロゴからIPLへつながった起動経路と真正BIOS観測基盤"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-12-22"
---

[oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) は、PCエンジン／TurboGrafx-CD向けのオリジナルなオープンソースSystem Card互換BIOSを目指す研究開発プロジェクトです。

[前回の12月15日版](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-15)では、DEV独自APIが28/81件になったこと、Bank0の容量制約とGeargrafxの検証基盤の改善を紹介しました。

12月22日版では、**DEV独自APIが30/81件**となっただけでなく、**ロゴ表示からCDのデータトラック選択、PUBLIC IPLローダー、IPL実行後のAPI入口まで、一続きの起動経路が合成媒体で検証できるようになりました**。

その一方で、**市販ゲームのタイトル画面到達、純正BIOSのABI互換性、利用可能なSystem Cardの完成は依然として未達成**です。

> **記事の基準:** 2026年12月22日朝（JST）に確認したmain `9115f723ab8`。マージ済みの成果と未統合PR、合成媒体の検証と市販媒体の観測を区別します。

## 1. 一番の進歩は「起動処理が前につながった」こと

以前の通常DEV ROMは、独自ロゴを描画してもその場で停止し、CDを探してIPLを起動する実用的な経路にはつながっていませんでした。

この期間に、次の変更が段階的に統合されました。

| 段階 | 統合した機能 | 主なPR |
| --- | --- | --- |
| 表示 | オリジナル画像をVDCのタイル、パレット、BATへ変換し、通常DEV起動時に表示 | [#1258](https://github.com/mao2009/oss-pce-cd-bios/pull/1258) / [#1269](https://github.com/mao2009/oss-pce-cd-bios/pull/1269) |
| CDへの遷移 | ロゴ表示後にメディア状態を確認し、合成ディスクなら診断ローダーへ進む | [#1275](https://github.com/mao2009/oss-pce-cd-bios/pull/1275) |
| データトラックの選択 | ゲスト側からREAD TOCを発行し、最初のDATAトラックのINDEX 01を求める | [#1280](https://github.com/mao2009/oss-pce-cd-bios/pull/1280) |
| IPLの読込み | 選んだINDEX 01からPUBLIC IPLローダーへ接続し、INFO/BODYを検証してIPLJMPへ制御を渡す | [#1281](https://github.com/mao2009/oss-pce-cd-bios/pull/1281) |
| IPL後のAPI入口 | 合成IPLからAPIテーブルを呼び、戻り／未実装停止を判定 | [#1282](https://github.com/mao2009/oss-pce-cd-bios/pull/1282) |

`#1280`が重要なのは、それまで合成ディスクを判定するために使っていた「LBA 0に独自マジックがあること」を、一般的なCDのデータトラック選択と分離した点です。

CDの最初のトラックが音声トラックでも、ゲストから`READ TOC`を発行し、DATAトラックの開始MSFを`INDEX 01`のLBAへ換算できます。合成媒体のテストでは、AUDIO→DATA構成やプリギャップを含む条件も扱っています。

**ただし、データトラックが見つかったことは、正しいIPLを読み込めたことではありません。** 当初の経路では、データトラックを選んだ後も診断用`PCEX`ヘッダーの検査で止まっていました。

`#1281`で既存のPUBLIC IPLローダーを接続し、INFOセクター検証、BODY転送、MPR設定、IPLJMPへの制御移譲を合成媒体で検証しました。ローダーでエラーが起きた場合は停止し、部分的なBODYデータがRAMに残っても不正なアドレスへの制御移譲をしない設計です。

さらに`#1282`では、**合成IPLから`$1E EX_GETVER`を呼んで復帰できる**ことを正例として確認。一方、`$02 CD_BASE`、`$4A KEY_BIOS/EX_MEMOPEN`、`$1D BM_FILES`は、合成IPLから呼ぶと未実装スタブで停止する現状をテストに固定しています。

この一連の検証は、固定版Geargrafxでの**合成媒体・合成IPLの起動経路**に対するものです。市販ゲームがこの先へ進むことを保証しません。

## 2. 市販媒体でもデータトラック選択までは観測。ただしゲーム起動ではない

[PR #1277](https://github.com/mao2009/oss-pce-cd-bios/pull/1277)では、ロゴ後の旧メディア判定経路を、無媒体・合成媒体・読み取り専用の市販媒体で観測しました。

旧経路では市販媒体に独自のLBA 0マジックが存在しないため停止しました。その後の[PR #1280](https://github.com/mao2009/oss-pce-cd-bios/pull/1280)では、許可されたローカル市販媒体2件で、**最初のDATAトラック（トラック2、非ゼロのINDEX 01）を選べた**ことが報告されています。ただし当時は診断`PCEX`ヘッダー判定で拒否されました。

[PR #1281](https://github.com/mao2009/oss-pce-cd-bios/pull/1281)以降に合成媒体でのIPL接続は成功しましたが、**市販タイトルのIPLから先を実証したという新しい結果は含まれていません**。

以前のG5実験で観測した`$02 → $33 → $4A`の`$4A`スタブ停止も、互換性の解消として扱える段階ではありません。

**現在地は「起動の配線が前進した」であり、「市販ゲームが起動した」ではない**、という区別が大切です。

## 3. DEV独自APIは28/81件から30/81件へ

現在の[実装台帳](https://github.com/mao2009/oss-pce-cd-bios/blob/main/spec/dev_implementations.json)とREADMEでは、**30/81件がDEV独自実装、51/81件が未実装スタブ**です。

今回新たに通常DEVへ登録された2件は次のとおりです。

| API | 今回の内容 | PR |
| --- | --- | --- |
| `$34 EX_DMAMOD` | VDC DMA制御に関するプロジェクト独自のDEV契約に従う本体をリンク | [#1236](https://github.com/mao2009/oss-pce-cd-bios/pull/1236) |
| `$50 MA_DIV8U / MA_CBASIS` | WRAM上の`AL/BL → CL/DL`形式によるDEV用8bit除算を実装 | [#1260](https://github.com/mao2009/oss-pce-cd-bios/pull/1260) |

`$34`の本体はBank0下側の`OVERRIDES`に収まり、公開APIテーブル`$E09C`から呼べることを確認しています。PRでは5件の実コアテストが報告されました。

`$50`は、準備段階にあったA/X引数の案をそのまま採用したものではありません。**WRAM上の引数と結果を使うDEV独自契約**として整理し、0除算・境界値・割込みフラグやスタックの保存条件を検査しています。純正のスロット名称・呼出し規約が確定したという意味ではありません。

いずれも、**純正System Card APIとして検証済みには昇格していません**。全81候補は`NOT_READY`のままです。

## 4. 通常DEVのマルチバンク化も前進

既存のAPIを増やしていくうえで、Bank0の容量不足は避けて通れません。この期間には、既存処理の移設が通常DEV構成にも広がりました。

- [#1233](https://github.com/mao2009/oss-pce-cd-bios/pull/1233)：`$44 MA_SQRT`を通常DEVのBank5へ移設。
- [#1254](https://github.com/mao2009/oss-pce-cd-bios/pull/1254)：`$42 MA_DIV16S`を通常DEVのBank4へ移設。
- [#1241](https://github.com/mao2009/oss-pce-cd-bios/pull/1241)：`$41 MA_MUL16U`と`$4F MA_MUL16S`を通常DEVのBank6へ移設。
- [#1267](https://github.com/mao2009/oss-pce-cd-bios/pull/1267)：API本体とは別に、ロゴのような処理とデータを収める`code_data`バンク役割を明文化。

バンクをまたいで呼ぶと、ディスパッチャーが追加のスタックを使います。そのため**単に本体を移すだけではなく、呼出元SPの下限、MPR6の復元、復帰先、フラグ、IRQ/NMI条件**まで検討・検証する必要があります。

これは「コードを小さくした」という話よりも、**ROMの配置自由度を高めながら既存の呼出し契約をどう守るか**という設計課題です。

## 5. 純正BIOSの観測基盤は統合したが、真正実行はまだ無効

もう一つの大きな進捗が、**純正System Cardの挙動を、推測でなく観測するための土台**です。

従来の自然実行観測に加えて、[PR #1284](https://github.com/mao2009/oss-pce-cd-bios/pull/1284)では、API入口だけでなく`RETURN`候補や読込み観測の補助レコードも保存するようにしました。`$02`、`$1D`、`$4A`について、許可された媒体を用いた読み取り専用の自然実行で、呼出元との対応が取れる復帰候補を観測しています。

ただし、**復帰先との相関があることと、対象APIのRTS命令や完全なABIが証明されたことは別**です。繰り返し現れたレジスタ値も、意味や条件が未解明なら定数仕様として採用しません。

さらに[PR #1285](https://github.com/mao2009/oss-pce-cd-bios/pull/1285)以降、`$4A`・`$02`・`$1D`の観測アダプター、実行回数・命令数・経過時間の制限、保存領域保護、実行分離、観測レコードの検証が順次追加されました。

[PR #1303](https://github.com/mao2009/oss-pce-cd-bios/pull/1303)でネイティブの実行レコードを扱うアダプターを整え、[PR #1308](https://github.com/mao2009/oss-pce-cd-bios/pull/1308)で許可・実行境界へ接続しています。固定版Geargrafxと**合成BIOS/CDを使う統合テスト**も報告されています。

ここで強調したいのは、**これらは観測インフラの統合であり、純正BIOSへの真正呼出しを有効にしたわけではない**という点です。承認に関する仕組みは実装されましたが、現行ゲートでは`GENUINE_EXECUTION_DISABLED`、参照JSRは`BLOCKED`、`DEV_CALLABLE=0`を維持しています。

[PR #1310](https://github.com/mao2009/oss-pce-cd-bios/pull/1310)も、12月22日朝の確認では未統合です。許可境界を強化したことを、ABI検証の達成数へ加算することはしません。

## 6. Nightlyビルドを追加。ただし安定版の配布ではない

[PR #1272](https://github.com/mao2009/oss-pce-cd-bios/pull/1272)では、**実験用DEV BIOSのNightlyワークフロー**を追加しました。

通常DEV ROMをビルド・検証し、独立したNightly成果物として扱います。一方、`multibank-experimental`の成果物は検証用に生成しても一般公開する設計ではありません。リリースゲートが`BLOCKED`であることもチェック対象です。

定期ビルドがあることは、完成した互換BIOSを配布できることとは違います。

[Nightly BIOSのワークフロー](https://github.com/mao2009/oss-pce-cd-bios/actions/workflows/nightly-bios.yml)

## 2026年12月22日朝の現在地

| 指標 | 状態 |
| --- | --- |
| 確認したmain | `9115f723ab8` |
| 通常DEV独自実装 | **30/81件**（前回28件） |
| 未実装スタブ | **51/81件**（前回53件） |
| ロゴ → TOC → PUBLIC IPL → API入口 | **合成媒体で検証済み** |
| 市販タイトル画面 | **未到達（`G5_OBSERVED=false`）** |
| 純正ABI VERIFIED | **0/81件** |
| 参照BIOSへの直接JSR許可 | **0/81件** |
| Owner承認DEV_CALLABLE | **0件** |
| リリース適格性 | **`release_eligible=false`** |

この一週間の大きな成果は、実装数よりも**起動処理の実行経路が具体的な形になったこと**だと思います。

一方で、互換BIOSを完成させるためには、純正APIの入力・出力・副作用・タイミングなどを根拠付きで確定し、実タイトルが必要とする処理を実装しなければなりません。まだその距離は長いですが、合成媒体の成功と市販媒体の未達成を混同せず、前に進めていきます。

リポジトリ: https://github.com/mao2009/oss-pce-cd-bios

この記事が参考になったり、開発に興味を持っていただけたら、[⭐ GitHubでスターを付けていただけると励みになります](https://github.com/mao2009/oss-pce-cd-bios)。

※ 本プロジェクトは各権利者と無関係です。純正BIOSや市販媒体の内容・識別情報を公開していません。市販媒体に関する観測は許可されたローカルの読み取り専用範囲です。
