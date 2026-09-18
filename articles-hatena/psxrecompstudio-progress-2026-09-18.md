---
title: "PSXRecompStudio開発進捗：GPUと実行環境の実装が進行中"
published: true
categories: ["開発", "C#", "C++", "PlayStation", "OSS"]
custom_url: "psxrecompstudio-progress-2026-09-18"
---

PS1向け再コンパイル環境として開発している **PSXRecompStudio** の進捗です。

GitHub:

https://github.com/mao2009/PSXRecompStudio

最近は、これまで中心だった解析・再コンパイル基盤から一歩進み、**実際に生成したコードを動かすためのRuntime実装**が本格化してきました。

## 実行可能な成果物生成へ前進

現在は、

```text
PS1ゲーム
↓
解析
↓
Recompile
↓
Build
↓
実行可能な成果物
```

という流れを一本につなげる作業を進めています。

これまでは解析やコード生成の内部検証が中心でしたが、生成したコードを正式な成果物としてビルド・実行するための基盤も整ってきました。

まだ一般ユーザーがゲームを投入してそのまま変換できる段階ではありませんが、ゴールはかなり明確になってきています。

## GPU Runtimeを実装中

現在はPS1 GPUの基礎部分も実装しています。

主に、

- GP0 / GP1 / GPUREAD / GPUSTAT
- GPU内部状態
- 1024×512×16bit VRAM
- CPU → VRAM転送
- VRAM → CPU転送
- GPU MMIO
- MemoryBusとの接続

などが入っています。

GPU関連だけで50テストが追加され、全体では1700件を超えるテストが通る状態になっています。

ただし、まだポリゴン描画そのものは未実装です。

現在は、

```text
GPUレジスタ
↓
VRAM
↓
転送
↓
DMA / IRQ
↓
Rasterizer
↓
画面出力
```

という順番で段階的に作っています。

## 周辺機能も整備中

GPU以外にも、PS1 Runtimeに必要な機能を並行して進めています。

現在は、

- 入力抽象化とキー・ゲームパッドのマッピング
- PS1メモリーカード
- DMA
- Timer
- Interrupt
- Hardware Registerの状態保持
- 構造化されたエラー・診断情報

などを整備しています。

特に再コンパイル方式では、実行区間をまたいでもRAMだけでなくハードウェアレジスタの状態を正しく引き継ぐ必要があるため、そのあたりの仕組みも強化しています。

## 解析ツールから実行環境へ

最近のPSXRecompStudioは、

```text
Disc
Analysis
MIPS
CFG
IR
Recompiler
Generated Host
Memory
MMIO
DMA
Interrupt
Timer
GPU
Input
Memory Card
```

と、Runtimeに必要な部品がかなり増えてきました。

まだ実ゲームを普通に遊べる状態ではありませんが、以前の「PS1を解析するツール」という段階から、**再コンパイルしたPS1ゲームを実際に動かす環境**へ移り始めています。

当面の目標はGUIの完成ではなく、まずCLIでもいいので、

```text
ゲームを入力
↓
解析
↓
Recompile
↓
Build
↓
実行可能な成果物を生成
```

までを一本につなげることです。

まずは1タイトルでも、再コンパイル済み成果物として実際に起動できるところまで持っていきたいと思っています。
