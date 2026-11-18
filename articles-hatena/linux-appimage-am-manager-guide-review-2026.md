---
title: "LinuxのAppImageをまとめて管理したい。「AM」の使い方と気になる点"
published: true
draft: false
categories: ["Linux", "AppImage", "OSS", "ソフトウェア"]
custom_url: "linux-appimage-am-manager-guide-review-2026"
---

LinuxでAppImageを使っていると、アプリをダウンロードして実行するだけなら簡単なのに、**数が増えた途端に更新や管理が面倒**になってきます。

そんなAppImageをパッケージマネージャーのように扱えるツールとして、[AM（Application Manager）](https://github.com/ivan-hc/AM) が気になったので、公式情報を調べてみました。

今回は導入方法やコマンドを整理しつつ、実際に使うならどこが便利で、どこに注意したいかをまとめます。なお、**自分のLinux環境でインストール・更新を実測したレビューではなく、公式仕様に基づく使い方と評価**です。

## AppImageは便利だけれど、管理が面倒

AppImageは基本的に、ダウンロードしたファイルへ実行権限を付けて起動するだけです。

```bash
chmod +x example.AppImage
./example.AppImage
```

一つ二つならこれで十分。でも、アプリが増えると保存先の整理、バージョン管理、デスクトップメニューへの登録などを毎回考える必要があります。

AMは、そうした作業をCLIからまとめて扱うためのツールです。

## AMはAppImage専用ではない

ここが最初に少し意外だったところ。

AMはAppImageだけでなく、公式サイトのアーカイブなどから展開する**ポータブルアプリ全般も管理対象**にしています。

ただし、AppImageだけを対象にするオプションがあります。

```bash
am -q --appimages freecad  # AppImage候補を検索
am -ia freecad             # AppImage限定で導入
```

普通の `am -i` はAppImage以外の形式も対象になり得ます。一方 `am -ia` はAppImageに限定します。「AppImageの管理だけに使いたい」場合にも対応できるわけですね。

## 導入はAMとAppManの2種類

公式のインストーラーでは、**システム全体に入れるAM** と、**ユーザー領域で管理するAppMan** を選べます。

```bash
curl -fsSLo AM-INSTALLER \
  https://raw.githubusercontent.com/ivan-hc/AM/main/AM-INSTALLER
less AM-INSTALLER
chmod +x AM-INSTALLER
./AM-INSTALLER
```

取得したスクリプトは実行前に確認しておくのが安心です。対話式の選択画面で `1` がAM、`2` がAppManです。

AMを選んでも、アプリを一般ユーザー領域に入れることはできます。

```bash
am -ia --user freecad
```

最初はこうしたローカルインストールから試すのが良さそうです。AppManを選んだ場合は `am` の代わりに `appman` を使います。

## よく使いそうなコマンド

```bash
am -q --appimages freecad  # 検索
am -a freecad              # 配布元などの情報
am -d freecad              # 導入スクリプトを取得して確認
am -ia --user freecad      # AppImageをローカルに導入
am -f                      # 導入済み一覧
am -u freecad              # 個別更新
am -u --apps               # アプリをまとめて更新
am -r freecad              # 削除（確認あり）
```

`freecad` は例なので、実際には検索結果と配布元を確かめてから使ってください。

すでに手元にあるAppImageなら、`am --launcher /path/to/example.AppImage` でアプリケーションメニューへの登録もできます。

## 便利そうな点と、気になる点

一番の魅力はやはり、**AppImageの管理をバラバラな手作業からまとめられること**。特に、更新対象が増えてから効いてきそうです。

一方で、AMの更新は配布元やアプリごとの更新スクリプトに依存します。`am -u` を実行すれば絶対に全部更新できる、という仕組みではありません。

また、サンドボックス機能はありますが、AMでインストールしただけですべてのアプリが隔離されるわけでもありません。実行するプログラムとインストールスクリプトの出典は確認したいところです。

## まとめ：使い道を限定すれば魅力的

AppImageを数本しか使わないなら、手動管理でも困らないかもしれません。でも、複数のポータブルアプリをまとめて管理したいなら、AMの考え方はかなり合理的だと思います。

個人的には、**AppImage限定の `-ia` と、ユーザー領域に入れる `--user` を組み合わせる**のが好みです。まずは必要なアプリだけを管理対象にして、使い勝手を判断したいですね。

参考：
- [AM公式GitHub](https://github.com/ivan-hc/AM)
- [AM公式サイト](https://am.osowoso.org/)
- [AppImage公式ドキュメント](https://docs.appimage.org/introduction/quickstart.html)
