---
title: "Debianで一般ユーザーをsudoグループに追加する方法"
emoji: "🔐"
type: "tech"
topics: ["Debian", "Linux", "sudo"]
published: false
---

Debianで一般ユーザーから`sudo`を使えるようにするには、そのユーザーを`sudo`グループに追加します。

## rootユーザーに切り替える

まず、rootユーザーに切り替えます。

```bash
su -
```

## sudoをインストールする

`sudo`が未導入の場合はインストールします。

```bash
apt update
apt install sudo
```

## ユーザーをsudoグループに追加する

次のコマンドを実行します。

```bash
usermod -aG sudo <ユーザー名>
```

`<ユーザー名>`の部分は、sudoを使えるようにしたい一般ユーザー名に置き換えます。

## 再ログインする

グループ変更を反映するため、一度ログアウトして再ログインします。

その後、次のコマンドで確認します。

```bash
groups
```

一覧に`sudo`が含まれていれば追加されています。

## sudoが使えるか確認する

```bash
sudo whoami
```

次のように表示されれば設定完了です。

```text
root
```

## まとめ

Debianで一般ユーザーにsudo権限を追加する場合は、rootで次のコマンドを実行します。

```bash
apt install sudo
usermod -aG sudo <ユーザー名>
```

その後、一度ログアウトして再ログインすれば`sudo`を利用できるようになります。
