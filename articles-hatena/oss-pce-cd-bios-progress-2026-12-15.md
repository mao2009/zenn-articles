---
title: "PCエンジン互換BIOS開発：DEV実装が28/81へ。MA_ATNI・EX_DSPOFF統合とGeargrafx検証基盤の改善"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-12-15"
---

PCエンジンCD-ROM²向けのオープンソースSystem Card互換BIOSを目指して、[oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) を開発しています。

[前回の12月14日版](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-12-14)では、DEV独自API **26/81件**、実験用マルチバンクへの`MA_DIV16S`・`MA_SQRT`移設、そして実タイトル起動を止めている`$4A`の調査を紹介しました。

今回の2026年12月15日版では、さらに**DEV独自APIが28/81件**へ増えました。容量制約を抱えた実装をmainへ統合しながら、診断ROMやGeargrafxの検証基盤にも手を入れています。

記事の基準は、確認した`main` **`3be78adc1db2`**（2026年12月15日10:27 JSTのPR #1235統合時点）です。**純正System Card ABIの検証済みは0/81件で、互換BIOSのリリースには至っていません**。

## 1. `$47 MA_ATNI` と `$33 EX_DSPOFF` を通常DEVへ統合

12月15日には、前回の記事では未マージと書いていた2つのPRが統合されました。

| スロット | 追加されたDEV独自実装 | 統合PR |
| --- | --- | --- |
| `$47 MA_ATNI` | 開発用の限定した数値演算契約 | [#1204](https://github.com/mao2009/oss-pce-cd-bios/pull/1204) |
| `$33 EX_DSPOFF` | VDCのCR-shadowを使った表示制御 | [#1193](https://github.com/mao2009/oss-pce-cd-bios/pull/1193) |

両方とも、Bank0後方の`OVERRIDES_HI`領域を使う実装です。ここは共通ビルドで配置を固定した`$FF7A-$FFF5`の領域で、通常DEV ROMに新しい処理本体を収めるために整備した場所です。

`EX_DSPOFF`は、初期化マーカーを確認し、CR-low shadowを更新してからVDC R05へ反映する、プロジェクト独自のCR-family契約に従います。未初期化の状態なら書込みを拒否します。[#1193](https://github.com/mao2009/oss-pce-cd-bios/pull/1193)の実コア証跡では**8ケースの実行と6件の変異体の拒否**が記録されています。

`MA_ATNI`も、公開APIテーブル経由の呼出しや境界条件を中心とした開発用の実コア検証を進めたうえで統合されました。いずれも**純正BIOSが同じ引数・戻り値・副作用を持つと証明したものではありません**。

台帳`spec/dev_implementations.json`とREADMEで確認した現在値は次のとおりです。

- **DEV独自実装：28/81件**（前回26件から+2）
- **未実装スタブ：53/81件**（前回55件から−2）
- **Owner承認DEV_CALLABLE：0件**
- **純正ABI VERIFIED：0/81件**

実装数が増えても、全81候補の準備状態`NOT_READY`と互換性の判定は変わりません。

## 2. G5で不要なDEV本体を除外し、診断ROMを修正

新しい処理本体を追加するときに厄介なのが、**通常DEV ROMとG5などの実験・診断ビルドが、必ずしも同じ配置を必要としない**ことです。

[PR #1218](https://github.com/mao2009/oss-pce-cd-bios/pull/1218)では、G5ローダーが利用しない新規DEV API本体を明示的に除外するビルド契約を統合しました。通常DEVは実装を保持し、G5は必要な入口と実験用本体をそれぞれの構成に従って配置します。これにより、`OVERRIDES_HI`がG5ローダーのコードと衝突する容量問題を切り分けました。

続く[#1228](https://github.com/mao2009/oss-pce-cd-bios/pull/1228)では、`cdread`・`startup`・`reset_entry`の診断ROMについて、`OVERRIDES_HI`を単なる未使用`$FF`パディングと誤認して拒否する検証を修正しています。

新しい判定では、`$FF7A`より前は従来どおり`$FF`を要求し、`$FF7A-$FFF5`は**検証済みの通常DEV ROMとバイト単位で完全一致**することを要求します。

「新しいAPIを入れるために検証を緩める」のではなく、**許可すべき正確な領域だけを識別して検証する**形です。ROM全体256KiB、`$E800-$EFFF`の予約やジャンプテーブルの制約は維持されています。

## 3. GeargrafxのMCP・実行証跡も修正

最近の作業では、ROM本体と同じくらい「検証ツールが本当に測れているか」が重要になっています。

[PR #1223](https://github.com/mao2009/oss-pce-cd-bios/pull/1223)では、固定版Geargrafxとリリース1.8.10の差分を調査し、CD読み込み、IPL、IRQ、RUN入力、マルチバンクなど**14領域のA/Bで同じ振る舞い**が確認されました。今回の対象で既存ブロッカーが解消したわけではないため、**正式検証用の固定版は変更していません**。

この調査では、MCP用の検証コードが実際のGeargrafxサーバーとは異なる引数名を使っていたことも判明しました。[PR #1226](https://github.com/mao2009/oss-pce-cd-bios/pull/1226)で`set_trace_log`・`read_memory`・`write_memory`などの引数を実サーバーの契約に合わせています。PR内で確認した実接続は`initialize`と`tools/list`までで、**当該PRではチェックポイント全体を実行済みとは主張していません**。

さらに[PR #1227](https://github.com/mao2009/oss-pce-cd-bios/pull/1227)では、実コアの証跡が「設定ファイルに書かれた版」ではなく、**実際に実行されたバイナリと、その生成時の来歴**を照合する仕組みを追加しました。

固定版であることをうたう設定値だけでは、別のコアが実行された可能性を除外できません。生成物のSHA-256や来歴が食い違えば、正式証跡として扱わない方針です。

## 4. `MA_SQRT`の通常DEV Bank5移設は、まだDraft

実験用Bank5への`$44 MA_SQRT`移設自体は前回記事の[#1219](https://github.com/mao2009/oss-pce-cd-bios/pull/1219)で統合済みです。しかし、**通常DEVのBank5配置**を目指す[#1233](https://github.com/mao2009/oss-pce-cd-bios/pull/1233)は、今回確認時点ではDraftです。

このPRでは、呼出元のSPが`$09`未満なら処理を拒否するガードを加えました。ガードを含めた最新のPR報告では、Bank0の空きが**46バイト**、移設による純増は**28バイト**です。以前の「51バイト、43バイト増」はガード追加前の計測なので区別しています。

残る論点は、既存APIの呼出元SP下限の扱い、変更後の既定イメージSHAに対する個別承認、必要な検証とレビューなどです。**mainに統合された容量改善としては数えません**。

同じく`$50 MA_DIV8U`の[#1212](https://github.com/mao2009/oss-pce-cd-bios/pull/1212)も、未リンクの準備段階です。容量だけでなく`MA_DIV8U`と`MA_CBASIS`の仕様衝突もあり、実装済みAPI数には含めていません。

また、実行証跡の来歴検証をさらに厳格化する[#1231](https://github.com/mao2009/oss-pce-cd-bios/pull/1231)と、MCPのリセット後にトレースを再開する[#1232](https://github.com/mao2009/oss-pce-cd-bios/pull/1232)も、この時点では**未マージのPR**です。PR上のテスト結果とmainで利用できる機能は分けて扱います。

## 5. GitHub Sponsorsの案内も追加

[PR #1235](https://github.com/mao2009/oss-pce-cd-bios/pull/1235)では、`.github/FUNDING.yml`にGitHub Sponsorsの設定を追加し、日英READMEに支援案内を掲載しました。

研究・開発や検証環境を維持するための支援窓口の案内です。**設定が統合されたことと、実際に支援金の受付や入金が確認されたことは別**なので、今回の記事では設定と案内の追加のみを成果として記録します。

## 12月15日時点の現在地

| 指標 | 状態 |
| --- | --- |
| main HEAD | `3be78adc1db2` |
| 通常DEV独自実装 | **28 / 81** |
| 未実装スタブ | **53 / 81** |
| 純正System Card ABI VERIFIED | **0 / 81** |
| 純正BIOSへの直接JSR許可 | **0 / 81** |
| Owner承認DEV_CALLABLE | **0** |
| 市販タイトル画面 | **未到達（`G5_OBSERVED=false`）** |
| リリース適格性 | **`release_eligible=false`** |

実タイトルを使ったG5の最初の停止点は、前回までに確認した**`$02 → $33 → $4A`、`$4A`未実装スタブで停止**という状態です。今回の統合によって、純正`$4A`の契約が確定したり、タイトル画面が表示されたりした証拠はありません。

それでも、既存APIの容量制約に向き合いながら**2つのDEV実装をmainへ取り込めたこと**、そして**実際のエミュレータと証跡の対応を確認する基盤が進んだこと**は、確かな前進だと思っています。

今後も、開発用サービスの動作確認と純正BIOSの互換性検証を混同せず、実測できた範囲だけを積み上げていきます。

リポジトリ: https://github.com/mao2009/oss-pce-cd-bios

主なPR: [#1204 MA_ATNI](https://github.com/mao2009/oss-pce-cd-bios/pull/1204) / [#1193 EX_DSPOFF](https://github.com/mao2009/oss-pce-cd-bios/pull/1193) / [#1218 G5ビルド分離](https://github.com/mao2009/oss-pce-cd-bios/pull/1218) / [#1227 来歴検証](https://github.com/mao2009/oss-pce-cd-bios/pull/1227) / [#1233 MA_SQRT通常DEV移設Draft](https://github.com/mao2009/oss-pce-cd-bios/pull/1233)

この記事が参考になったり、PCエンジン互換BIOSの開発に興味を持っていただけたら、[⭐ GitHubでスターを付けていただけると](https://github.com/mao2009/oss-pce-cd-bios)励みになります。

※ 本プロジェクトは各権利者と無関係です。純正BIOSのコードや市販媒体の内容は配布していません。純正BIOSの観測は許可されたローカル・読取り専用の範囲で行っています。
