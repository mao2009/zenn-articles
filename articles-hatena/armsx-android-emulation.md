---
title: "AndroidのPS1・PS2・PS3エミュレーター ARMSX1 / ARMSX2 / ARMSX3が面白い"
published: true
categories: ["Android", "エミュレーター", "PlayStation", "Syncthing"]
custom_url: "armsx-android-emulation"
---

Androidでゲームをエミュレーションする環境が、ここ最近また面白くなってきています。

今回取り上げたいのは、ARMSX1、ARMSX2、ARMSX3の3つです。

名前の通り、

- ARMSX1：PlayStation
- ARMSX2：PlayStation 2
- ARMSX3：PlayStation 3

を対象にしたエミュレーターです。

まず公式のリンクはこちら。

- ARMSX1 GitHub
  https://github.com/ARMSX2/ARMSX1
- ARMSX2 公式サイト
  [https://armsx2.net/](https://armsx2.net/)
- ARMSX2 GitHub
  https://github.com/ARMSX2/ARMSX2
- ARMSX3 GitHub
  https://github.com/ARMSX2/ARMSX3
- ARMSX GitHub Organization
  https://github.com/ARMSX2

特にARMSX2とARMSX3は最近の開発速度がかなり速く、「少し前に試したときの印象」がすぐ古くなってしまうくらい更新されています。

一方でARMSX1も開発が活発で、PS1からPS3まで同じARMSX系のエミュレーターで揃えられるようになってきました。

## ARMSX2はかなりの速度で更新されている

ARMSX2はPCSX2をベースに、ARM64向けに開発されているPS2エミュレーターです。

Androidだけでなく、Linux ARM64、Windows on ARM、macOS、iOSなども対象になっています。

公式サイト：
[https://armsx2.net/](https://armsx2.net/)

GitHub：
https://github.com/ARMSX2/ARMSX2

リリース一覧：
https://github.com/ARMSX2/ARMSX2/releases

最近は更新頻度が非常に高く、正式リリースだけでなくNightly Buildもかなり頻繁に公開されています。

実際、GitHubのReleasesを見ていると、数日どころか連日のようにNightly Buildが公開される時期もあります。

「AndroidのPS2エミュレーターは以前試したけれど、いまいちだった」という人も、一度改めて試してみる価値はあると思います。

## ARMSX3も急速に進化中

ARMSX3はPS3エミュレーターRPCS3をベースにしたAndroid向けのプロジェクトです。

GitHub：
https://github.com/ARMSX2/ARMSX3

リリース一覧：
https://github.com/ARMSX2/ARMSX3/releases

RPCS3：
https://github.com/RPCS3/rpcs3

まだARMSX2ほど「普通に使うエミュレーター」という段階ではありませんが、こちらも更新速度がかなり速いです。

2026年8月に0.1が公開されてから更新が続き、9月上旬には0.9.7系まで進んでいます。

PS3となると要求性能も高く、すべてのゲームを快適に動かせるというものではありません。

それでも、「AndroidスマートフォンでPS3を動かす」という、少し前ならかなり無茶に思えたことが現実的なところまで来ているのは面白いところです。

現時点では実用性だけを求めるより、開発の進化そのものを楽しむエミュレーターという印象があります。

## そしてARMSX1

ARMSX1はPS1向けのエミュレーターです。

GitHub：
https://github.com/ARMSX2/ARMSX1

ARMSX2、ARMSX3と比べると目立ちにくい存在ですが、こちらも開発は活発です。

BIN/CUEやISOだけでなくCHDにも対応し、メモリーカード、早送り、スクリーンショットなど、PS1エミュレーターとして必要な機能も実装されています。

PS1にはDuckStationという非常に強力な定番エミュレーターがあります。

そのため「PS1を遊ぶためにARMSX1へ乗り換える必要があるのか？」というと、現時点では必ずしもそうではないと思います。

それでもARMSX1、ARMSX2、ARMSX3とシリーズが揃ってきたことで、今後どのように発展していくのか気になる存在です。

## 個人的に重要なのが「アプリ外部にデータを置ける」こと

そして、自分がARMSXシリーズでかなり気に入っているのが、Androidアプリ内部だけにデータを閉じ込めなくて済むことです。

最近のAndroidはScoped Storageの影響もあり、アプリによってはセーブデータや設定ファイルが、

`Android/data/...`

などの触りにくい場所へ保存されます。

普通にスマートフォン1台だけで使うなら、それでも大きな問題にはなりません。

しかし、複数端末を使ったり、バックアップを取ったりしたい場合には面倒です。

ARMSX系では、アプリデータの保存先として外部のフォルダーを指定できる仕組みがあります。

例えば、

`Internal Storage/Emulation/ARMSX2/`

のような、自分で管理できる場所へデータをまとめて置けます。

これが地味ですが非常に便利です。

## Syncthingとの相性がいい

外部フォルダーへデータを置ける最大のメリットのひとつが、Syncthingなどの同期ソフトを使いやすいことです。

Syncthing：
[https://syncthing.net/](https://syncthing.net/)

GitHub：
https://github.com/syncthing/syncthing

例えば、

スマートフォン
↓
Syncthing
↓
PCやNAS

という形でセーブデータを同期できます。

ゲーム本体まで全部同期すると容量が大きくなるので、メモリーカードやセーブデータ、設定など必要なものだけを同期するのが良さそうです。

Android内部のアクセスしにくいアプリ専用領域ではなく、普通のフォルダーとして管理できるため、Syncthingの同期対象にも指定しやすくなります。

これは端末の故障対策としても便利です。

スマートフォンを買い替えたときも、同期していたフォルダーを戻して、新しい端末のARMSXから同じ場所を指定する、という構成を作りやすくなります。

## 「エミュレーターの性能」以外も結構重要

エミュレーターというと、

「どのゲームが動くか」

「FPSがどれくらい出るか」

「どちらのエミュレーターの方が速いか」

といった部分ばかり比較されがちです。

もちろん、それらも重要です。

ただ、実際に長期間使うことを考えると、

セーブデータをどこへ置けるか。

バックアップしやすいか。

端末を交換したときに移行しやすいか。

複数の端末間でデータを同期できるか。

こうした部分もかなり重要だと思っています。

特にSyncthingを使ってPCやNASとデータを同期している人にとって、「アプリデータの保存場所を自分で決められる」というのはかなり大きなメリットです。

## 今後が楽しみなARMSXシリーズ

ARMSX2はすでにかなり実用的なところまで来ています。

ARMSX3はまだ発展途上ですが、その分、アップデートを追いかける楽しさがあります。

ARMSX1も活発に開発されており、PS1、PS2、PS3をカバーするシリーズになってきました。

特に最近のARMSX2とARMSX3は更新速度が速いため、以前試してうまく動かなかったゲームも、しばらくしてからもう一度試すと状況が変わっている可能性があります。

自分としては性能向上だけでなく、アプリ外部へデータを配置できる設計も気に入っています。

Android、PC、NASなどをSyncthingでつないでいる人には、この点だけでも一度試してみてほしいエミュレーターです。

今後しばらく、ARMSX1 / ARMSX2 / ARMSX3の更新を追ってみようと思います。
