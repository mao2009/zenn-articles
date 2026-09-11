---
title: "Android版ARMSX3の導入方法と使い方：PS3ファームウェア設定からゲーム起動まで"
published: true
categories: ["Android", "ARMSX3", "PlayStation 3", "エミュレーター"]
custom_url: "armsx3-android-install-guide"
---

Android向けPS3エミュレーター **ARMSX3** の導入方法と、最初にゲームを起動するまでの基本的な使い方をまとめます。

この記事は **2026年9月11日時点** のARMSX3を基準にしています。ARMSX3は現在も更新が速く、UIや初期設定の流れが変わる可能性があります。

GitHub：
https://github.com/ARMSX2/ARMSX3

Releases：
https://github.com/ARMSX2/ARMSX3/releases

RPCS3：
https://github.com/RPCS3/rpcs3

## ARMSX3とは

ARMSX3は、RPCS3をベースにしたAndroid向けPlayStation 3エミュレーターです。

2026年9月11日時点の最新安定版は **0.9.7.3** です。

PS3エミュレーションはPS1やPS2より負荷が大きく、端末性能だけでなくGPUドライバー、ゲーム側の相性、シェーダーコンパイルなどの影響も大きくなります。

そのため、この記事では「すべてのゲームを快適に動かす設定」ではなく、まず正しく導入して起動できる状態を作ることを優先します。

## まず用意するもの

AndroidでARMSX3を使う場合は、次のものを用意します。

- 64bit ARM対応のAndroid端末
- ARMSX3のAPK
- Sony公式のPS3システムソフトウェア `PS3UPDAT.PUP`
- 自分が所有するPS3ソフトから用意したゲームデータ

PS3ファームウェアはARMSX3に同梱されていません。

初期設定画面でも、公式PS3ファームウェアを選択して `dev_flash` へインストールすることが案内されています。

## 1. 自分のAndroidに合うAPKを選ぶ

ARMSX3のAndroid版はGitHub Releasesから入手できます。

https://github.com/ARMSX2/ARMSX3/releases

2026年9月11日時点の最新安定版は **ARMSX3 0.9.7.3** で、Android向けには複数のAPKが用意されています。

```text
ARMSX3-0.9.7.3-a11-armv8.2-sdk30.apk
ARMSX3-0.9.7.3-a13-armv8.2-sdk33.apk
ARMSX3-0.9.7.3-a15-armv8.2-sdk35.apk
ARMSX3-0.9.7.3-legacy-armv8.1-sdk30.apk
```

比較的新しい端末なら、Android 15なら `a15`、Android 13系なら `a13`、Android 11系なら `a11` が候補になります。

通常版が起動しない古めのARM64端末では `legacy` 版を試せます。

ただし、AndroidのバージョンだけでなくSoCのARM命令セット対応状況も関係します。

## 2. APKをインストールする

GitHub Releasesの **Assets** から、自分の端末に合う `.apk` をダウンロードします。

ダウンロードしたAPKをブラウザーやファイル管理アプリから開きます。

Google Play以外からインストールするため、Android側で「この提供元のアプリを許可」などの確認が表示された場合は、APKを開いたアプリにインストール権限を与えます。

## 3. 初回起動のセットアップ

現行ARMSX3には、初回起動時のセットアップウィザードがあります。

ソース上では、次の順番で初期設定が進む構成になっています。

1. Welcome
2. App Data Folder
3. PS3 Firmware
4. Game Folder
5. Apply / Finish

つまり、いきなりゲームを選ぶのではなく、まずアプリデータの保存先、PS3ファームウェア、ゲームフォルダーを決めてからライブラリーへ進みます。

## 4. App Data Folderを選ぶ

初期設定の **App Data Folder** は、ゲーム本体ではなくARMSX3の各種データを保存する場所です。

現行UIでは、ここに次のようなデータが保存されることが説明されています。

- PS3のセーブデータ
- Save State
- 設定
- Shader Cache

ゲーム本体は別途ゲームフォルダーとして追加します。

保存先には内部ストレージやSDカードを選べる構成になっています。

さらにGitHub配布版では **Custom folder** のルートも実装されており、Android 11以降では必要に応じて「すべてのファイルへのアクセス」を許可したうえで、任意フォルダーをPOSIXパスとして利用する仕組みがあります。

Syncthingなどと組み合わせたい場合、ARMSX3ではこのApp Data Folderの設計が特に重要です。

ただし、保存先変更前には既存データのバックアップを取っておく方が安全です。

## 5. PS3ファームウェアを用意する

次にPS3のシステムソフトウェアをインストールします。

ARMSX3の現行UIでは、公式ファームウェアファイルとして `.PUP` を選択します。

セットアップ画面の説明でも、**official PS3UPDAT.PUP firmware file** を選び、ゲーム起動に必要な `dev_flash` へインストールすると明記されています。

PS3システムソフトウェアはSony公式サポートページから入手します。

https://www.playstation.com/ja-jp/support/hardware/ps3/system-software/

ダウンロードした `PS3UPDAT.PUP` をAndroid端末上の分かりやすい場所へ置いておきます。

## 6. PS3UPDAT.PUPをインストールする

セットアップの **PS3 Firmware** 画面でファームウェアを選択します。

現行ARMSX3では、ファームウェア選択に `.pup` 拡張子が指定されています。

また、セットアップ画面ではフォルダーを選び、その中にある有効なファームウェア候補をアプリ側で列挙する構成になっています。

ファームウェアを選択するとインストール処理が実行されます。

この処理ではPUPの展開とシステムモジュールの配置が行われるため、少し時間がかかる場合があります。

インストール後に `dev_flash` が作成され、PS3のシステムモジュールを利用できる状態になります。

## 7. ゲームフォルダーを追加する

次に **Game Folder** を追加します。

初期設定ではAndroidのフォルダー選択画面からゲームを置いたフォルダーを指定できます。

ARMSX3側ではゲームライブラリー用のフォルダーとApp Data Folderを分けて扱います。

ゲーム本体は容量が大きいため、例えば、

```text
Internal Storage/Emulation/PS3/
```

のような専用フォルダーを作っておくと管理しやすいです。

SDカードを使える端末なら、ゲーム本体をSD側、セーブ・設定類を高速な内部ストレージ側に置く構成も考えられます。

## 8. ゲームライブラリーから起動する

セットアップを完了するとゲームライブラリーへ進みます。

登録したゲームが認識されれば、ライブラリーからタイトルを選択して起動します。

現行ARMSX3のライブラリー側では、ISO、CHD、CSO、ZSO、GZ、BIN、MDF、IMG、NRG、DUMP、ELFなど複数のファイル拡張子を認識するコードが実装されています。

ただし、PS3ソフトの配布・吸い出し形式はタイトルやダンプ方法で異なるため、「拡張子が対応している = どのゲームでもその形式で起動できる」という意味ではありません。

まずはARMSX3 / RPCS3で一般的な構成の自前ダンプを使うのが安全です。

## PKGをインストールする場合

ARMSX3にはパッケージ管理画面もあり、現行ソースでは次の拡張子を扱います。

```text
.pkg
.rap
.edat
```

PSN形式のゲームや追加コンテンツなどではPKGとライセンスファイルが必要になる場合があります。

パッケージ管理画面から対象ファイルを選択してインストールします。

自分が所有しているコンテンツから取得したファイルを使用してください。

## RAPライセンスについて

現行UIには `.rap` ファイルを選択する処理も実装されています。

デジタルコンテンツによってはゲーム本体だけでなくRAPライセンスが必要になります。

PKGだけインストールして起動できない場合は、そのコンテンツがライセンスを必要とするものか確認します。

## Renderer設定はまずデフォルトで試す

PS3エミュレーションではRenderer設定の影響が大きいですが、最初から設定を大量に変更するのはおすすめしません。

ARMSX3の設定画面には `Renderer` タブがあり、現行UIではPS3側の出力解像度を示す **PS3 Output Resolution** などの項目も用意されています。

まずはデフォルト設定でゲームを起動し、問題があるタイトルだけ個別設定を使って調整する方が原因を切り分けやすいです。

## PS3 Output Resolutionとアップスケールは別

現行UIでは `PS3 Output Resolution` の説明として、これは「エミュレートされたPS3がゲームへ報告する映像モード」であり、アップスケール前の出力であることが明記されています。

つまり、PS3 Output Resolutionと内部描画の高解像度化は同じ設定ではありません。

設定を変更する際は、

- PS3本体としてゲームへ報告する解像度
- 実際のレンダリング倍率

を混同しない方がよいです。

## Advanced設定は必要な場合だけ

ARMSX3にはかなり多くのAdvanced設定があります。

例えば現行UIには、

- Accurate Cache Line Stores
- Accurate DFMA
- Accurate RSX Reservation Access
- Accurate SPU Reservations
- SPU Verification
- SPU Float Accuracy

などがあります。

これらはゲーム互換性を調整するための項目です。

普段から適当にON/OFFするための設定ではありません。

特定ゲームの不具合を解決する目的で、既知の回避策がある場合だけ変更する方が安全です。

## Save Dataのインポートにも対応

ARMSX3にはPS3セーブデータをインポートする機能があります。

現行UIでは、

- `.zip` からセーブデータをインポート
- `PARAM.SFO` を含む展開済みセーブフォルダーをインポート

する機能があります。

Androidでは他アプリからエミュレーター内部の保存領域へ直接書き込めない場合があるため、ARMSX3内のインポート機能を使う設計になっています。

実機PS3から取得したコピー保護付きセーブは、そのままではゲームが読み込めない場合がある点にも注意が必要です。

## バックアップ機能がある

現行ARMSX3には **Back up app data** / **Restore app data** 機能があります。

バックアップ対象には、

- Save Data
- Trophies
- Licences
- Save States
- Controller Profiles
- Patches
- 各種設定

などが含まれます。

一方、

- インストール済みゲーム
- Firmware
- BIOS

はバックアップに含まれないと説明されています。

端末移行や大きな設定変更の前には、このバックアップ機能を使うと安心です。

## アプリ内アップデートにも対応

ARMSX3には **App updates** 画面があり、

- Check for updates
- Download & install
- Check on launch
- Include nightly versions

といった設定があります。

`Include nightly versions` はデフォルトOFFです。

Nightly版へ切り替えた場合、アプリ内からStableへダウングレードできないこともUI上で説明されており、Stableへ戻す場合はAPKを手動で再インストールする必要があります。

普段使いならStable、最新修正を試したいときだけNightlyという使い分けが無難です。

## 日本語UIもある

現行ARMSX3には日本語ローカライズファイルが含まれており、**Settings → App → Language** から言語を変更できる構成になっています。

設定は即時反映されます。

ただし、日本語翻訳には機械翻訳由来の不自然な表現が一部残っています。

設定項目の意味が分かりにくい場合は英語表示へ戻して確認した方が分かりやすいことがあります。

## 0.9.7.3について

2026年9月7日に公開された0.9.7.3は小規模な修正版で、公式リリースノートでは **Ratchet & Clank Future: A Crack in Time** のクラッシュやGPUエラー修正が中心です。

このようにARMSX3はタイトル個別の問題も短い間隔で修正されています。

以前あるゲームがクラッシュした場合でも、新しいバージョンでは状況が変わっている可能性があります。

## うまく動かない場合の確認順

まず次の順番で確認するのがおすすめです。

1. 自分の端末に合うAPKを使っているか
2. PS3UPDAT.PUPを正しくインストールしたか
3. ゲームデータが正常か
4. デフォルト設定で起動するか
5. 端末の空き容量が十分か
6. App Data Folderへ正常に書き込めているか
7. 最新Stableで改善していないか
8. タイトル固有の既知設定がある場合だけ個別設定を変更する

PS3エミュレーションはシェーダーコンパイルやPPU/SPUコンパイルで初回起動に時間がかかることがあります。

「数秒止まった = フリーズ」と決めつけず、初回だけ処理に時間がかかっていないかも確認した方がよいです。

## まとめ

Android版ARMSX3の基本的な導入手順は、

1. GitHub Releasesから端末に合うAPKを選ぶ
2. APKをインストールする
3. App Data Folderを選ぶ
4. Sony公式の `PS3UPDAT.PUP` をインストールする
5. 自分で用意したゲームフォルダーを追加する
6. まずデフォルト設定で起動する
7. 問題があるゲームだけ個別設定で調整する

という流れです。

ARMSX3はまだ発展途上ですが、初期設定、データ保存先、ファームウェア管理、PKG、ライセンス、バックアップ、アップデートなどAndroidアプリとしての機能もかなり整ってきています。

特にApp Data Folderを選べる点は、バックアップや端末移行を重視する人にとって面白い部分です。

## 参考リンク

- ARMSX3 GitHub  
  https://github.com/ARMSX2/ARMSX3
- ARMSX3 Releases  
  https://github.com/ARMSX2/ARMSX3/releases
- RPCS3 GitHub  
  https://github.com/RPCS3/rpcs3
- PS3システムソフトウェア（Sony公式）  
  https://www.playstation.com/ja-jp/support/hardware/ps3/system-software/
