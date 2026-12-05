---
title: "PCエンジン互換BIOS開発：商用CDでBIOS API入口への到達を観測した"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-11-10"
---

PCエンジンCD-ROM²向けのオープンソース互換BIOSを目指す [oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) の進捗です。

[11月6日の記事](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-11-06)では、複数セクタの合成IPLを読み込み、256KiBのDEVイメージからRAM上で実行する検証について書きました。

今回はもう一歩進み、**手元の商用CDを使ったローカル検証で、IPLからBIOSのAPI入口へ到達する様子を観測**しました。

ただし、**ゲームが起動したわけではありません**。まだAPIの代替実装には到達しておらず、最終的には未実装スタブで停止しています。

## 商用CDの「最初の停止箇所」を越えた

これまでは、合成媒体に合わせたローダーの設定と商用CDの実際のトラック配置が一致せず、IPLの検証段階で停止していました。

[PR #728](https://github.com/mao2009/oss-pce-cd-bios/pull/728) で、ローカルの `./rom/` に置いたCUEを明示的な `--commercial` 指定時だけ検出する仕組みを追加しました。通常のテストやCIで商用媒体を自動探索することはありません。

続く [PR #730](https://github.com/mao2009/oss-pce-cd-bios/pull/730) では、CUEのテキストとBINのファイルサイズだけからデータトラックの `INDEX 01` 位置を求め、開発用ローダーの選択位置に反映できるようにしました。

商用媒体をGitHubやCIへアップロードせず、媒体名・絶対パス・内容・ハッシュ・非公開の位置情報も公開記録へ出さない設計です。

固定版Geargrafxによるローカル観測では、2媒体とも従来のローダーで `PRE_API_BLOCKER_OBSERVED` だったところ、調整したPUBLICローダーでは **`API_ENTRY_CONFIRMED`** を観測しました。

一方は候補スロット `$02` へのJSR、もう一方は複数のAPI呼出しを経てスタブ停止する経路です。これは**どこまで処理が進むかを測れた**という成果であって、呼出し先のABIを実装できたという意味ではありません。

## CD_BASEはまだ「仮説」

スロット `$02` は `CD_BASE` の候補として調査しています。

[PR #731](https://github.com/mao2009/oss-pce-cd-bios/pull/731) と [PR #733](https://github.com/mao2009/oss-pce-cd-bios/pull/733) では、CDアドレスの基準が絶対LBAなのか、トラック開始や `INDEX 00/01` を基準にするのかを区別するためのモデルと、公開可能な観測記録の形式を整備しました。

[PR #736](https://github.com/mao2009/oss-pce-cd-bios/pull/736) では不明な契約や未実装の呼出しを拒否するホスト側の判定も追加しています。

**純正BIOSのスロット `$02` を実行して動作を確認したわけではありません。** アドレスの基準、レジスタやRAMへの副作用、戻り値は依然として未確定です。

## ローダーと安全性の検証も進展

[PR #734](https://github.com/mao2009/oss-pce-cd-bios/pull/734) では、複数セクタIPLをコピーする前に最後の対象セクタを試し読みし、ディスク終端を越える一部のケースを **コピー0バイトの段階で拒否**するよう改善しました。これは媒体の到達可能性を確かめる検査であり、データトラック境界を完全に保証するものではありません。

さらに [PR #732](https://github.com/mao2009/oss-pce-cd-bios/pull/732) で命令・割り込み・MMIOの観測条件を強化し、[PR #738](https://github.com/mao2009/oss-pce-cd-bios/pull/738)、[PR #739](https://github.com/mao2009/oss-pce-cd-bios/pull/739)、[PR #741](https://github.com/mao2009/oss-pce-cd-bios/pull/741) で事前拒否条件を一つの判定にまとめました。

ここでの合成ホストテストのPASSは、**実際に純正BIOSを呼び出してよいという許可ではありません**。参照JSRのゲートは引き続き閉じたままです。

## DEV実装は15件に

11月10日には [PR #748](https://github.com/mao2009/oss-pce-cd-bios/pull/748) で `EX_JOYREP`（スロット `$22`）も `main` に統合されました。

開発用の独自契約では、レジスタ・フラグ・スタック・MPRを保って復帰する小さな処理です。実際のGeargrafxコアによる検証と、意図的に処理を壊した変異テストも加えています。

この結果、2026年11月10日の `main`（`890c149`）では次の状態です。

| 項目 | 状態 |
| --- | ---: |
| DEV用の独自API実装 | **15 / 81** |
| 未実装スタブ | **66 / 81** |
| 純正System CardのABI検証済み | **0 / 81** |
| 参照BIOSの直接JSR実行許可 | **0 / 81** |
| 市販ゲームのタイトル画面到達 | **未達** |
| 配布可能な互換BIOS | **未完成** |

次の目標は、最初に必要となるCD関連APIの契約を安全に確認し、スタブ停止を一つずつ解消することです。21bit LBA対応などの改善案も進んでいますが、未マージの開発成果は現在の `main` の機能として数えません。

**「IPLにすら進めない」状態から「BIOS APIの入口を観測できる」状態へ進んだ**のは、個人的にはかなり大きな前進です。とはいえ、タイトル画面が表示できるところまでは、まだやることがあります。

GitHub: https://github.com/mao2009/oss-pce-cd-bios

実装状況: https://github.com/mao2009/oss-pce-cd-bios/blob/main/docs/status.md

※ 本プロジェクトはNEC・Hudsonなどの各権利者と無関係です。純正BIOS、商用ゲームデータやゲーム由来のコードは配布していません。

## 関連する開発進捗

- [次回の開発進捗：2026-11-16](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-11-16)
