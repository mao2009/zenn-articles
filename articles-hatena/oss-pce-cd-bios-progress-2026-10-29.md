---
title: "PCエンジン互換BIOS開発：DEV実装が14件に。合成CDの検証も前進"
published: true
draft: false
categories: ["開発", "PCエンジン", "レトロゲーム", "OSS"]
custom_url: "oss-pce-cd-bios-progress-2026-10-29"
---

PCエンジンCD-ROM²向けのオープンソース互換BIOSを目指す [oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios) の進捗です。

[10月22日の記事](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-10-22)では、開発用ROMに実装した独自APIが81候補中8件になったことを紹介しました。

その後も開発が進み、**10月29日時点の `main`（`94ef337`）では14件**になりました。残り67件は未実装の停止用スタブです。

ただし、ここでいう「実装」はあくまで**独自に定義したDEV用の処理**です。純正System Cardとの互換性が確認されたAPIが14件ある、という意味ではありません。

## 数値処理からVDC制御まで広がった

前回から増えた6件は次のとおりです。

| API | 開発用ROMでの役割 |
| --- | --- |
| EX_RND | 乱数生成 |
| MA_MUL16S | 符号付き16ビット乗算 |
| MA_SQRT | 整数平方根 |
| MA_SIN / MA_COS | 三角関数（開発用のQ15形式） |
| EX_SETWRT | VDCのVRAM書き込みアドレス（MAWR）設定 |

算術処理だけでなく、VDCに関わる処理も増えました。

とくに [EX_SETWRT（PR #524）](https://github.com/mao2009/oss-pce-cd-bios/pull/524) は、開発用ROMの入口からVDCのMAWRを設定するものです。ホスト側の検査に加え、固定版Geargrafxによる観測や、意図的に壊した処理を検出するテストが組み込まれています。

[MA_SIN / MA_COS（PR #527）](https://github.com/mao2009/oss-pce-cd-bios/pull/527) では、三角関数を実装するだけでなく、値の形式や丸め、レジスタの保存、呼び出し側への副作用も検査対象にしています。

いずれも開発用の規約に基づく実装です。**純正BIOSの呼び出し規約まで一致することは、まだ証明できていません。**

## 合成CDのテスト基盤も進んだ

もう一つの進展は、[PR #556](https://github.com/mao2009/oss-pce-cd-bios/pull/556) で**自作の合成CUE/BINを生成するツールと、独立したホスト側の検証器**を追加したことです。

音声トラックとデータトラックを持つV1/V2の配置を扱い、CUEのトラック境界やプリギャップ、データの整合性をチェックします。検証器は生成器の処理をそのまま呼び出すのではなく、別に解析して期待結果と比較する構成です。

現時点で多FILE構成のV2Mは未対応。さらに、ここで確認したのはホスト側の合成メディア検証であって、**Geargrafx上で新しいCDブート経路が成功した証拠ではありません**。この限界も [PR #559](https://github.com/mao2009/oss-pce-cd-bios/pull/559) で仕様書に反映しました。

CDを読んでRAM上の自作コードを実行する以前のDEV用実験と、純正System Card相当のAPIを経由してCDを起動することも、引き続き区別しています。

## まだ完成BIOSではない

現在の状態を整理すると、こうなります。

| 項目 | 2026年10月29日時点 |
| --- | ---: |
| DEV用の独自実装 | **14 / 81** |
| 未実装スタブ | **67 / 81** |
| 純正BIOSのABI互換性がVERIFIED | **0 / 81** |
| 正式なDEV_CALLABLE承認 | **0** |
| BIOS経由のCD起動の検証実績 | **0** |

配布可能な互換BIOSも、市販CDゲームが動作したという実績もまだありません。リリース判定は引き続きブロックしたままです。

今後は、`CD_RESET` や `CD_READ` といった呼び出し可能なサービス、独自CDのBIOS経由起動、参照ABIの安全な検証へつなげていきます。

実装件数は増えましたが、それ以上に重要なのは、**何を確認できて、何をまだ確認できていないかを切り分けられること**だと考えています。

GitHub: https://github.com/mao2009/oss-pce-cd-bios

進捗・制限事項: https://github.com/mao2009/oss-pce-cd-bios/blob/main/docs/status.md

※ 本プロジェクトはNEC・Hudsonなどの各権利者とは無関係です。純正BIOS、商用ゲームやゲーム由来のデータは配布していません。

## 関連する開発進捗

- [次回の開発進捗：2026-11-06](https://loach12.hatenablog.com/entry/oss-pce-cd-bios-progress-2026-11-06)
