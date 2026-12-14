---
title: "PCエンジン互換BIOS開発：DEV実装が26/81へ。マルチバンク移設と$4A起動ブロッカー調査"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-12-14"
---

[oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) は、PCエンジンCD-ROM²向けのオリジナルなオープンソースSystem Card互換BIOSを目指すプロジェクトです。

[12月10日の前回記事](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-10)では、通常DEV ROMへのマルチバンク化の統合と、DEV独自APIが23/81件になったことを紹介しました。

今回の進捗（**2026年12月14日12時35分頃JST、main 12c71af5f92f**）は、**通常DEV独自APIが26/81件に増加**したこと、**マルチバンク実験でBank0の空き容量を回復**したこと、そして**純正System Cardの$4Aに対する自然実行の外部観測を深めたこと**が中心です。

ただし「DEV実装」「実験用ROM」「純正BIOSの外部観測」は異なる証拠レベルです。**市販タイトルの起動成功や純正API互換性が確認できたわけではありません**。

## 1. DEV独自APIが23件から26件に増えた

12月10日版から通常DEV ROMの台帳に加わったのは、次の3件です。

| スロット | 追加した処理 | PR |
| --- | --- | --- |
| $2F EX_BGOFF | VDC CRのBG表示ビットを、開発用CR-shadow規約に従ってオフにする | [#1146](https://github.com/mao2009/oss-pce-cd-bios/pull/1146) |
| $30 EX_SPRON | VDC CRのスプライト表示SBビットをオンにする | [#1198](https://github.com/mao2009/oss-pce-cd-bios/pull/1198) |
| $31 EX_SPROFF | 同じSBビットをオフにする | [#1198](https://github.com/mao2009/oss-pce-cd-bios/pull/1198) |

$30/$31は、既存の$2E/$2F/$32と同じDEV専用CR-familyの規約で実装されています。初期化マーカーを確認し、作業RAMのshadowを更新してからVDCレジスタへ反映する方式です。未初期化なら書き込まず拒否し、定義した範囲でA/X/Y/P、MPR、SPを保存します。

[PR #1198](https://github.com/mao2009/oss-pce-cd-bios/pull/1198)ではホストテスト9,268件の合格、固定版Geargrafxでの両スロットの実行、12件の変異体の拒否を報告しています。ただし、**これはプロジェクト独自のDEV仕様に対する検証**です。純正System Cardが同じ副作用や引数規約を持つことは証明していません。

現在の [実装台帳](https://github.com/mao2009/oss-pce-cd-bios/blob/main/spec/dev_implementations.json) とREADMEは、**26/81件がDEV独自実装、55/81件が未実装スタブ**です。全81候補の正式な準備状態は引き続きNOT_READY、Owner承認DEV_CALLABLEも0件です。

## 2. Bank0不足を、コード削減だけでなく配置で解決する

実装の増加と同時に、ROMのBank0容量が重要な制約になっています。

APIテーブルや共通処理を置くBank0には、診断用に確保する$E800-$EFFFなどの予約領域があります。ROM全体は256KiBですが、個々のバンクに自由に処理本体を置けるわけではありません。

前回の通常DEVマルチバンク化では、MA_MUL8U（$3F）をBank1、MA_SIN（$45）をBank3へ移しています。今回は**実験用マルチバンクプロファイル**で、さらに別のAPIを移設しました。

| 対象 | 移設先 | 実験用Bank0の空き |
| --- | --- | --- |
| [#1215](https://github.com/mao2009/oss-pce-cd-bios/pull/1215) MA_DIV16S（$42） | Bank4 | **0 → 203バイト** |
| [#1219](https://github.com/mao2009/oss-pce-cd-bios/pull/1219) MA_SQRT（$44） | Bank5 | **203 → 246バイト** |

この2つの数値は、それぞれのPRで測定された**実験用配置の比較**です。通常DEV ROMの全APIがこれらのバンクへ移動したという意味ではありません。

特に$42は単なるコード移動ではありません。符号付き除算では商・剰余、フラグ、呼出元フレームの書戻し、スタック深さなどを維持する必要があります。[#1215](https://github.com/mao2009/oss-pce-cd-bios/pull/1215)では実コア17ケースの成功と、意図的に旧スタック参照へ戻した変異体の検出を報告しています。ただし測定したI=1/D=1の範囲外、T=1やIRQ再入は未検証です。

[#1219](https://github.com/mao2009/oss-pce-cd-bios/pull/1219)でも、MA_SQRTの実験用Bank5配置と専用dispatcherを追加し、実コア44ケースの検証、低SPとスタック破損の負例確認が行われました。**これも実験用プロファイルの成果**であり、純正BIOSのABI検証ではありません。

また、[PR #1202](https://github.com/mao2009/oss-pce-cd-bios/pull/1202)はバンクをまたぐ共有ルーチンのシンボル解決を追加し、[PR #1182](https://github.com/mao2009/oss-pce-cd-bios/pull/1182)は使用中のすべてのバンクについてSHA-256と生成ROMとの対応を確認するよう強化しました。配置だけでなく、**どのバイトを検証したか追跡できる仕組み**も進んでいます。

## 3. OVERRIDES_HIは追加されたが、容量問題は全面解決ではない

[PR #1206](https://github.com/mao2009/oss-pce-cd-bios/pull/1206)では、新しいDEV API向けにBank0後方のOVERRIDES_HI領域を設けました。

最初の通常イメージでは4,081バイトを利用できる構成でしたが、G5ローダーを含む複数のビルド形態では配置が競合する問題が見つかりました。

そこで[PR #1217](https://github.com/mao2009/oss-pce-cd-bios/pull/1217)は、OVERRIDES_HIの開始位置を**$FF7Aに固定**。共通して利用できる範囲は**$FF7A-$FFF5の124バイト**です。過去の4,081バイトを現在の全ビルド共通容量として扱ってはいけません。

さらに、G5ローダーで不要なDEV本体を明示的に除外する[PR #1218](https://github.com/mao2009/oss-pce-cd-bios/pull/1218)は、記事作成時点で**未マージ**でした。

同様に、$47 MA_ATNIの通常DEV実装[PR #1204](https://github.com/mao2009/oss-pce-cd-bios/pull/1204)と$33 EX_DSPOFFの通常DEV実装[PR #1193](https://github.com/mao2009/oss-pce-cd-bios/pull/1193)も未マージ。$50 MA_DIV8Uは[PR #1212](https://github.com/mao2009/oss-pce-cd-bios/pull/1212)で未リンクの準備段階にあり、容量・契約上のブロッカーが残っています。

そのため、**今回のDEV実装数にこれらを加算して27件やそれ以上とはしません**。

## 4. 実タイトル起動で、最初の停止点$4Aを再確認

マルチバンク化とは別の重要な作業が、**市販タイトル起動時の最初の停止点の特定**です。

[PR #1179](https://github.com/mao2009/oss-pce-cd-bios/pull/1179)では、ローカルの許可済み媒体を、固定版Geargrafxの既存プローブで読み取り専用観測しました。G5の開発・実験用イメージでは、cold/warmともにAPIテーブルから

    $02 → $33 → $4A（未実装スタブで停止）

という経路を確認しました。

ここで観測されたのは**正規のテーブル入口への到達と$4Aスタブでの停止**です。市販ゲームのタイトル画面ではなく、G5_OBSERVEDもfalseのままです。

一方で、[PR #1177](https://github.com/mao2009/oss-pce-cd-bios/pull/1177)と[PR #1188](https://github.com/mao2009/oss-pce-cd-bios/pull/1188)では、**純正System Card BIOSを改変しない自然実行経路**において$4Aへ到達する様子を観測しています。

純正側の観測では、$4A入口から呼出元と対応する継続位置への復帰候補が確認され、SPの復元とMPRの前後一致、A/X/Pの観測値も記録されました。ただし、**命令としてのJSR/RTSの同定や戻り値の意味、成功・失敗条件はまだ確定していません**。

さらに[PR #1208](https://github.com/mao2009/oss-pce-cd-bios/pull/1208)と[PR #1214](https://github.com/mao2009/oss-pce-cd-bios/pull/1214)では、読込み検出器の有効性と対象アドレスの調査を進めました。固定版GeargrafxのブレークポイントAPIは読まれたデータアドレスそのものを渡さないため、対象アドレスでヒットがゼロでも、適切な正例がなければ「読んでいない」とは断定できません。

つまり、**純正$4Aが呼ばれたことと、そのAPI仕様が判明したことは別**です。G5開発イメージの$4A停止も、今回の観測だけでは解消していません。

## 5. 未確定APIを実装したことにしない

本プロジェクトでは、API名だけから挙動を決めないことを重視しています。

[PR #1200](https://github.com/mao2009/oss-pce-cd-bios/pull/1200)は$29 EX_VSYNCの事前契約調査を追加しました。VDCステータス読取りにはIRQ・ラッチへの副作用があり、待機条件や戻り値などの純正ABIが不明なため、**実装しないままBLOCKED_ABIを保持**しています。

[PR #1197](https://github.com/mao2009/oss-pce-cd-bios/pull/1197)は$34 EX_DMAMODの公開ハードウェア事実、DEV独自契約、未知の純正契約を分離しました。実験用Bank2の本体は存在しますが、通常DEV台帳へ昇格したわけではありません。

[PR #1189](https://github.com/mao2009/oss-pce-cd-bios/pull/1189)ではブラックボックステストのケース判定を7状態に整理し、[PR #1201](https://github.com/mao2009/oss-pce-cd-bios/pull/1201)でBLOCKED理由の整合性も強制しました。**ケース単位でPASSしても純正ABI VERIFIEDには自動昇格しない**という境界を保っています。

CIでも[PR #1187](https://github.com/mao2009/oss-pce-cd-bios/pull/1187)・[PR #1199](https://github.com/mao2009/oss-pce-cd-bios/pull/1199)を通じて、タイムアウト時の部分ログを失わず原因調査できるよう改善しました。実行時間の短縮について、新しい達成率は主張しません。

## 12月14日の現在地

| 項目 | 状況 |
| --- | --- |
| 通常DEV独自実装 | **26/81** |
| 未実装スタブ | **55/81** |
| 実験用マルチバンク容量改善 | **$42をBank4、$44をBank5へ移設済み** |
| 純正System Card ABI VERIFIED | **0/81** |
| 参照BIOSへの直接JSR許可 | **0/81** |
| Owner承認DEV_CALLABLE | **0** |
| 実タイトルのタイトル画面 | **未到達（G5_OBSERVED=false）** |
| リリース適格性 | **false** |

今回、実装数が3件増え、Bank0の配置改善も具体的な実測につながりました。しかし最も重要な起動ブロッカーの$4Aは依然として未解決です。

**動作したDEVサービスの数を増やしながら、純正BIOSを真似るための根拠も少しずつ集める**。この二つの進行を分けて管理することが、互換BIOSへの現実的な道筋だと考えています。

リポジトリ: https://github.com/mao2009/oss-pce-cd-bios

主なPR: [#1198 DEV API追加](https://github.com/mao2009/oss-pce-cd-bios/pull/1198) / [#1215 $42移設](https://github.com/mao2009/oss-pce-cd-bios/pull/1215) / [#1219 $44移設](https://github.com/mao2009/oss-pce-cd-bios/pull/1219) / [#1217 OVERRIDES_HI固定](https://github.com/mao2009/oss-pce-cd-bios/pull/1217) / [#1179 G5停止点](https://github.com/mao2009/oss-pce-cd-bios/pull/1179) / [#1188 $4A観測](https://github.com/mao2009/oss-pce-cd-bios/pull/1188)

※ 本プロジェクトは各権利者と無関係です。純正BIOSや市販媒体のバイト列、識別情報、非公開の内容は公開していません。純正BIOSの観測は許可されたローカル・読取り専用の範囲で行っています。
