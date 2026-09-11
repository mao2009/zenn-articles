---
title: "Android版ARMSX1の導入方法と使い方：PS1エミュレーターの初期設定からゲーム起動まで"
published: true
categories: ["Android", "ARMSX1", "PlayStation", "エミュレーター"]
custom_url: "armsx1-android-install-guide"
---

Android向けPS1エミュレーター **ARMSX1** の導入方法と、ゲームを起動するまでの基本的な使い方をまとめます。

この記事の内容は **2026年9月11日時点** のARMSX1を基準にしています。ARMSX1は現在も更新が活発なので、今後UIや設定項目が変わる可能性があります。

公式GitHub：
https://github.com/ARMSX2/ARMSX1

Releases：
https://github.com/ARMSX2/ARMSX1/releases

## ARMSX1とは

ARMSX1は、`psxe`をベースにしたPlayStation（PS1）エミュレーターです。

現在の公式READMEでは、Androidを含む複数のプラットフォームに対応し、AndroidとDesktopが日常的な主要ターゲットとされています。

主な機能として、

- CD-ROMイメージの読み込み
- メモリーカード
- BIOS選択
- PS-X EXEの起動
- スクリーンショット
- VSync
- Fast Forward（早送り）
- FSUIベースの設定画面

などが実装されています。

## まず用意するもの

Androidで使う場合は、次のものを用意します。

- ARM64対応のAndroid端末
- ARMSX1のAPK
- 自分で用意したPS1 BIOS
- 自分が所有しているゲームから作成したディスクイメージ

ARMSX1にPS1 BIOSやゲームデータは付属していません。

BIOSやゲームイメージについては、自分が所有している実機・メディアから用意したものを使います。

## 1. ARMSX1のAPKを入手する

ARMSX1のAndroid版はGitHub Releasesから配布されています。

https://github.com/ARMSX2/ARMSX1/releases

2026年9月11日時点ではNightly Buildが頻繁に公開されており、直近では `ARMSX1 nightly-20260910.7` が公開されています。

Android用ファイルは、例えば次のような名前です。

```text
ARMSX1-nightly-20260910.7-arm64-v8a.apk
```

`arm64-v8a` は64bit ARM向けです。

GitHubのReleasesを開き、最新リリースの **Assets** から `.apk` ファイルをダウンロードします。

## 2. APKをAndroidへインストールする

ダウンロードしたAPKをAndroidのファイル管理アプリなどから開きます。

Google Play以外からAPKをインストールするため、Android側で「この提供元のアプリを許可」などの確認が表示される場合があります。その場合は、APKを開いたブラウザーやファイル管理アプリに対してインストールを許可します。

インストール後、ARMSX1を起動します。

なお、Androidのバージョンやメーカーによって、この許可画面の名称は多少異なります。

## 3. PS1 BIOSを設定する

ARMSX1はBIOSの選択に対応しています。

公式READMEでも **BIOS selection** が機能として明記されており、FSUIの画面からBIOSを指定できます。

ARMSX1を起動したら、BIOSを選択する項目から、自分で用意したPS1 BIOSファイルを指定します。

BIOSが正しく選択されていない場合は、ゲームの起動に失敗する可能性があります。

なお、ARMSX1のコア側ではPS1 BIOSを512KiBとして扱っています。

## 4. ゲームを置いたフォルダーを登録する

Android版ARMSX1は、Androidの **Storage Access Framework（SAF）** を使ってゲームフォルダーを選択します。

これはAndroid標準のフォルダー選択画面を使う方式です。

ゲームライブラリーからゲームフォルダーを追加するとAndroidのフォルダー選択画面が開くので、PS1ゲームを保存しているフォルダーを選択します。

ARMSX1は選択したフォルダーへの読み取り権限を保持するため、通常はアプリを起動するたびに選び直す必要はありません。

Android版の現行ソースでゲームライブラリーの対象になっている拡張子は次の通りです。

```text
.cue
.bin
.iso
.img
.chd
.zip
.exe
.ps-exe
.psexe
```

特にBIN/CUE形式では、`.cue` が存在するフォルダー内の対応する `.bin` を別ゲームとして重複表示しない処理も入っています。

## 5. ゲームを起動する

ゲームフォルダーを登録すると、対応形式のゲームがライブラリーに表示されます。

遊びたいゲームを選択して起動します。

BIN/CUE形式の場合は、基本的に `.cue` 側から起動するのがおすすめです。複数トラックやCD-DAを使うタイトルでは、CUEファイルにトラック構成が記録されているためです。

ARMSX1はCHDにも対応しています。複数のBIN/CUEファイルを整理したい場合、CHDで管理する方法もあります。

## CPU設定はまず「cached」のままでいい

ARMSX1には現在、次の2つのCPU実行エンジンがあります。

- `cached`
- `interpreter`

公式READMEでは **`cached` がデフォルト**です。

`cached` はデコード済みの命令ハンドラーをキャッシュして実行する方式で、通常はこちらを使えばよいでしょう。

`interpreter` はリファレンス実装として残されており、主に診断・比較用途です。

ゲームで不具合が出た場合に原因の切り分けとして `interpreter` を試すのはありですが、最初から変更する必要はありません。

なお、どちらもホストCPU向けのネイティブコードを生成するJIT方式ではありません。

## GPU設定もまずデフォルトから

ARMSX1の描画には現在、次の2つの表示モードがあります。

- `SDL software`
- `SDL accelerated`

**`SDL software` がデフォルト**です。

`SDL accelerated` は変更されたVRAMの走査線をSDLテクスチャへアップロードして表示を高速化するモードですが、PS1の描画そのものをPCやスマートフォンのGPUで置き換える「ハードウェアレンダリング」ではありません。

PS1側のラスタライズ結果はどちらでも同じになるよう設計されています。

まず `SDL software` のまま動作を確認し、表示性能を試したい場合に `SDL accelerated` を使ってみるのが分かりやすいと思います。

利用できるaccelerated rendererがない場合は、software renderingへフォールバックします。

## VSyncとFast Forward

ARMSX1は、

- VSync
- Fast Forward

にも対応しています。

Fast Forwardはゲーム進行を早めたい場面で便利です。

一方、VSyncは画面のティアリングを抑えられる反面、端末やゲームとの組み合わせによって体感が変わります。まずデフォルト設定で確認して、必要に応じて変更するのが無難です。

## メモリーカードについて

ARMSX1はメモリーカードに対応しています。

ただし、ゲームフォルダーをAndroidのSAFで自由に指定できることと、メモリーカードの保存先を自由な外部フォルダーへ変更できることは別です。

現行READMEでは設定ファイルはSDLのPreference Path、通常 `SDL_GetPrefPath("nanodata", "armsx")` 以下の `settings.toml` に保存されるとされています。

そのため、ARMSX1については「ゲームフォルダーを外部ストレージから選べる」ことは確認できますが、メモリーカードを任意のSyncthingフォルダーへ直接指定できる、とはこの記事では扱いません。

## Nightly Buildについて

2026年9月時点ではARMSX1のNightly Buildがかなり頻繁に更新されています。

そのため、あるゲームが現在のビルドでうまく動かなくても、数日後のNightlyで状況が変わる可能性があります。

一方でNightlyは開発途中のビルドでもあります。

安定して動いている環境では、必ずしも毎回更新する必要はありません。問題があるゲームを試したい場合や、新しい修正を確認したい場合に更新する、という使い方でもよいと思います。

## うまく動かないときに確認すること

まず確認したいのは次のあたりです。

- BIOSを正しく選択しているか
- BIN/CUEならCUEファイルから起動しているか
- ゲームイメージが破損していないか
- 最新のNightlyで改善していないか
- CPUを `interpreter` にすると挙動が変わるか
- GPUを `SDL software` に戻すと改善するか

特に設定を大量に変更してしまうと原因が分かりにくくなります。

最初はデフォルト設定のまま試し、不具合がある項目だけ一つずつ変更する方が切り分けしやすいです。

## まとめ

Android版ARMSX1の基本的な流れは、

1. GitHub ReleasesからARM64版APKを入れる
2. 自分で用意したPS1 BIOSを設定する
3. Androidのフォルダー選択画面からゲームフォルダーを追加する
4. ライブラリーからゲームを起動する
5. 最初はCPU `cached`、GPU `SDL software` のデフォルトで試す

となります。

PS1にはDuckStationという非常に完成度の高い定番もありますが、ARMSX1はARMSX2・ARMSX3と同じシリーズとして開発されている点が面白いところです。

更新速度も速いので、今後の変化を追ってみたいと思います。

## 参考リンク

- ARMSX1 GitHub  
  https://github.com/ARMSX2/ARMSX1
- ARMSX1 Releases  
  https://github.com/ARMSX2/ARMSX1/releases
- ARMSX GitHub Organization  
  https://github.com/ARMSX2
