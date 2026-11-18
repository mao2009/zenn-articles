---
title: "LinuxのAppImageをAMで管理する：導入・検索・更新・削除のコマンド集"
type: tech
topics: [Linux, AppImage, CLI, パッケージ管理]
published: true
---

AppImageはファイルをダウンロードして実行できる便利な形式ですが、数が増えると更新や配置の管理が面倒です。

[AM（Application Manager）](https://github.com/ivan-hc/AM) は、AppImageなどのポータブルアプリを検索・インストール・更新・削除するCLIです。**AM自体はAppImage専用ではありません**が、`-ia` オプションを使えばAppImageに限定してインストールできます。

> 本記事は2026年11月時点の公式資料に基づく手順整理です。実機でのインストール・更新成功を検証したものではありません。

## 1. AMを導入する

公式の `AM-INSTALLER` を取得します。実行前にスクリプト内容を確認してください。

```bash
curl -fsSLo AM-INSTALLER \
  https://raw.githubusercontent.com/ivan-hc/AM/main/AM-INSTALLER
less AM-INSTALLER
chmod +x AM-INSTALLER
./AM-INSTALLER
```

選択肢は以下のとおりです。

- `1`: **AM**。システム全体とユーザー領域の両方を扱える
- `2`: **AppMan**。一般ユーザーの領域だけで管理する

以下はAMの例です。AppManならコマンド名を `appman` に置き換えます。

## 2. AppImageを探す・インストールする

```bash
# AppImage候補だけを検索する
am -q --appimages freecad

# 配布元情報を確認
am -a freecad

# 導入スクリプトを取得して確認
am -d freecad

# AppImage限定でユーザー領域にインストール
am -ia --user freecad
```

`freecad` は例です。インストール前に、実際の候補と配布元を確認してください。初回のローカルインストールでは格納先の指定が求められる場合があります。

```bash
am -i freecad    # AppImage以外のポータブル形式も対象
am -ia freecad   # AppImage限定
```

## 3. インストール済みアプリを確認する

```bash
am -f
am -f --byname
```

`-f` は導入済みアプリの一覧をサイズ付きで表示します。

## 4. 更新する

```bash
am -u freecad   # 個別アプリを更新
am -u --apps    # 管理対象アプリだけまとめて更新
am -u           # AM本体も含めて更新
```

更新はアプリの `AM-updater` や上流の配布方法に依存します。**すべてのAppImageで更新が保証されるわけではありません**。

## 5. アンインストールする

```bash
am -r freecad
```

`-r` は削除前に確認します。確認なしの `-R` もありますが、通常は `-r` の方が安全です。

## 6. 既にあるAppImageをメニューに登録する

```bash
am --launcher /path/to/example.AppImage
```

これは既存のAppImageをデスクトップメニューなどへ統合する機能です。**登録しただけで自動更新できるとは限りません**。公式は、更新を重視する場合は `-ia` や `-e` の利用を推奨しています。

## 注意点・評価

- メリット：AppImageの検索・導入・更新・削除をまとめられる。ローカル配置もできる
- 注意点：AMはAppImage専用ではない。更新スクリプトや配布元を信頼できるか確認が必要
- セキュリティ：導入しただけではサンドボックス化されない。隔離実行には個別の設定が必要

**AppImage中心なら `am -q --appimages` と `am -ia --user` を基本にする**、という使い方が分かりやすそうです。

### 参考

- [AM公式README（導入・全オプション）](https://github.com/ivan-hc/AM)
- [AppImage公式Quickstart](https://docs.appimage.org/introduction/quickstart.html)
