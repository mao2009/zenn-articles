---
title: "PCエンジン互換BIOS開発：81候補APIの検証基盤を拡充、15件のテストPRを統合"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-12-01"
---

PCエンジンCD-ROM²向けのオープンソース互換BIOSを目指して、[oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) を開発しています。

[11月30日の進捗記事](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-11-30)では、純正BIOSの受動観測やRUNボタン入力の実験設計、CIの効率化について紹介しました。

12月1日は、方向性の少し違う大きな進展がありました。**候補API全81スロットを横断する、ホスト側の検証・回帰テストの整備**です。番号でいえば、[PR #991](https://github.com/mao2009/oss-pce-cd-bios/pull/991) から [PR #1005](https://github.com/mao2009/oss-pce-cd-bios/pull/1005) までの**15件がすべてmainに統合**されました。

これは15件のBIOS APIを実装したという意味ではありません。大半は**自作の合成データや既存のモデルを検査するホスト専用テスト**で、純正BIOSの実行やゲーム互換性を証明するものではない点を最初に明記しておきます。

## まず「81スロットの状態」を正しく数える

互換BIOSの開発では、候補APIの名前・番号・実装の有無・検証済みかどうかが、それぞれ異なる意味を持ちます。

[PR #992](https://github.com/mao2009/oss-pce-cd-bios/pull/992) では、API台帳や参照BIOS実行ゲートの整合性を確かめるホストテストを追加しました。[PR #997](https://github.com/mao2009/oss-pce-cd-bios/pull/997) では、CD、ADPCM、バックアップRAM、EX、数学、拡張APIといった領域を横断し、**候補81件の対応表とテストの存在**を点検する仕組みも追加しています。

ここで興味深かったのは、レビューを通じて**「現在18実装・63スタブ」という数値を永遠に固定するテストは正しくない**と整理されたことです。

現在の状態を観測・表示することと、将来の正当なDEV実装追加を拒否することは別です。修正後のテストでは、台帳の構造や承認関係、安全ゲートの整合性を検査し、**19件目の正当なDEV実装を許容しながら、根拠のないVERIFIED昇格やリリース許可を拒否する**方向へ改善しています。

## CD・ADPCM・バックアップRAMを合成条件で検査

今回統合された主なテスト群は、次のような内容です。

| 領域 | 追加したホスト検証 | 主なPR |
| --- | --- | --- |
| CD系API | トラック番号・LBAの境界、異常な型、媒体なし・不明媒体の判定 | [#1005](https://github.com/mao2009/oss-pce-cd-bios/pull/1005) |
| ADPCM | 未確定契約の保持、異常条件と拒否判定、未実装APIのゼロ状態 | [#999](https://github.com/mao2009/oss-pce-cd-bios/pull/999)、[#1004](https://github.com/mao2009/oss-pce-cd-bios/pull/1004) |
| バックアップRAM | フォーマット・削除・容量・ファイル名・不正入力の安全なモデル判定 | [#1001](https://github.com/mao2009/oss-pce-cd-bios/pull/1001)、[#1003](https://github.com/mao2009/oss-pce-cd-bios/pull/1003) |
| 画面・入力系 | DEV実装と未実装の区別、入力値の範囲、VDCアドレスの条件 | [#998](https://github.com/mao2009/oss-pce-cd-bios/pull/998) |
| 数学API | 乗除算、ゼロ除算、平方根・三角関数の境界と数学的な性質 | [#1002](https://github.com/mao2009/oss-pce-cd-bios/pull/1002)、[#1004](https://github.com/mao2009/oss-pce-cd-bios/pull/1004) |
| メモリ転送 | TII/TIN/TDD/TIA/TAI、MPRとスタック、領域の重なりや危険なアクセスの拒否 | [#995](https://github.com/mao2009/oss-pce-cd-bios/pull/995) |

たとえばバックアップRAMでは、**消去や書き込みに関わる処理を、曖昧な真偽値で許可しない**という合成モデルの安全条件を確認しています。実際の保存データを書き換えたわけではありません。

数学APIでは、単に既存の実装結果を再利用するのではなく、整数演算や数学上の性質を使った別の確認方法を用意しています。ただし、**数学的に正しい値が出ることと、純正System CardのABIや丸め方まで一致することは別問題**です。

## 「誤ったPASS」を見逃さないテスト

テスト項目を増やすだけでなく、**そもそも判定器が甘すぎないか**も確認しました。

[PR #996](https://github.com/mao2009/oss-pce-cd-bios/pull/996) では、成功したかのように偽装した観測値、空のログ、途中で打ち切られた結果、破損した値などに対して、誤ってPASSを返さないことを検査しています。

[PR #994](https://github.com/mao2009/oss-pce-cd-bios/pull/994) では、同じ合成入力を繰り返したときに同じ判定が出るか、異常系の後に状態をリセットできるか、cold/warmの記録を正しく別々に比較できるかを点検しています。

[PR #991](https://github.com/mao2009/oss-pce-cd-bios/pull/991) は合成fixtureのJSON形式と主張の整合性を確認するもので、[PR #993](https://github.com/mao2009/oss-pce-cd-bios/pull/993) は参照JSR・未実装時の停止・禁止領域などの安全条件が勝手に緩まないことを検査するものです。

どれも重要なのは、**検証できていないことを成功扱いしない**という姿勢です。UNKNOWN・BLOCKED・NOT_RUNは、そのまま区別して保持します。

## 開発用ROMの再現性やコード容量も改善

15件の横断テストとは別に、[PR #988](https://github.com/mao2009/oss-pce-cd-bios/pull/988)・[#989](https://github.com/mao2009/oss-pce-cd-bios/pull/989)・[#990](https://github.com/mao2009/oss-pce-cd-bios/pull/990) では、`$1E`、`$02`、`$33` のDEV用処理や境界条件を、ホスト側で再確認できる回帰テストが統合されました。

さらに、実験用ROMの限られた領域を少しでも活用するため、[PR #934](https://github.com/mao2009/oss-pce-cd-bios/pull/934) の`MA_SIN`処理8バイト削減や、[PR #936](https://github.com/mao2009/oss-pce-cd-bios/pull/936) の算術・乱数処理4バイト削減もマージされています。動作の同等性とROMハッシュの更新をテストで確認したうえでの変更です。

HuC6280向けの小さなROMでは、このような数バイトの差も無視できません。一方で、サイズ削減だけで互換性が高まるわけではありません。

## 新しいDEV APIのPRと、現在のmainを混同しない

12月1日には、`EX_IRQOFF`、`MA_ATNI`、`EX_DMAMOD`、`EX_SETRCR`、`EX_SETRED`、`EX_SETDMA`、`MA_DIV8U` など、追加のDEV用実装PRも登場しました。

ただし、**今回の記事の確認時点では未マージ**です。個々のブランチのテスト結果を、そのままmainの機能として数えることはしません。これらが将来取り込まれた場合も、**DEV専用の独自規約**と純正System Cardの真正ABIは区別する必要があります。

## 2026年12月1日の状況

今回の確認対象は、12月1日18時頃の `main` `9c052176`（PR #1002統合後）です。

| 項目 | 状態 |
| --- | ---: |
| 通常DEV ROMの独自API実装 | **18 / 81** |
| 未実装スタブ | **63 / 81** |
| 純正BIOS ABI検証済み | **0 / 81** |
| 純正BIOSの直接JSR許可 | **0 / 81** |
| 正式なDEV_CALLABLE承認 | **0** |
| 商用ゲームのタイトル画面到達 | **未確認（G5_OBSERVED=false）** |
| リリース判定 | **`release_eligible=false`** |

今回はAPIが15件増えたわけでも、ゲームが起動するようになったわけでもありません。

それでも、**将来のAPI実装を安全に増やしていくためのテストの土台が、まとまった形で整ってきた**のは確かな進捗です。実装済み・未実装・未観測・検証済みという状態を混ぜずに扱えることが、このプロジェクトの今後を支えると思っています。

リポジトリ: https://github.com/mao2009/oss-pce-cd-bios

主要PR: [#991 fixture](https://github.com/mao2009/oss-pce-cd-bios/pull/991) / [#992 台帳](https://github.com/mao2009/oss-pce-cd-bios/pull/992) / [#995 転送・スタック](https://github.com/mao2009/oss-pce-cd-bios/pull/995) / [#997 81スロット](https://github.com/mao2009/oss-pce-cd-bios/pull/997) / [#1002 数学](https://github.com/mao2009/oss-pce-cd-bios/pull/1002)

※ 本プロジェクトはNEC・Hudson等の各権利者とは無関係です。純正BIOS・商用ゲームのデータや抽出コードを配布していません。

## 関連する開発進捗

- [次回の開発進捗：2026-12-02](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-02)
