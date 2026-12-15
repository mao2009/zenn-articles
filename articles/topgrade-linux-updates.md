---
title: "Topgradeが便利 ― Linuxの複数のパッケージマネージャーを1コマンドで更新する"
emoji: "🔄"
type: "tech"
topics: ["linux", "rust", "oss", "cli", "topgrade"]
published: true
---

## パッケージマネージャーが増えると更新が面倒になる

Linuxを使っていると、OSのパッケージマネージャーだけでソフトウェアを管理するとは限りません。

ディストリビューションのAPTやDNFに加えて、Flatpak、Rustのツール、PythonのCLIツールなど、用途に応じて別の仕組みを利用することがあります。

それぞれに便利なところがありますが、更新するときは少し面倒です。

| 管理対象 | 更新コマンドの例 |
|---|---|
| Debian / Ubuntu系のOSパッケージ | `sudo apt update && sudo apt upgrade` |
| Fedora系のOSパッケージ | `sudo dnf upgrade` |
| Flatpakアプリ | `flatpak update` |
| Rustのツールチェーン | `rustup update` |
| pipxで導入したツール | `pipx upgrade-all` |

これらは各環境に応じた例で、すべてのコマンドを同じPCで実行するという意味ではありません。

パッケージマネージャーが増えるほど、どれを更新したか覚えておく手間が増えます。

そこで便利なのがTopgradeです。

## Topgradeとは

[Topgrade](https://github.com/topgrade-rs/topgrade)は、環境に存在する対応ツールを検出し、それぞれの更新コマンドを実行するRust製のOSSです。

Linuxだけでなく、macOSやWindowsなどにも対応しています。

使い方は非常にシンプルです。

```bash
topgrade
```

普段の更新時に覚えておくコマンドが一つで済む。この手軽さが気に入っています。

## パッケージマネージャーを置き換えるわけではない

Topgradeは独自のパッケージリポジトリを提供するものではありません。

既存のパッケージマネージャーやツールの更新機能を呼び出す、更新処理の取りまとめ役です。

```mermaid
flowchart TD
    A[topgrade] --> B[OSのパッケージマネージャー]
    A --> C[Flatpakなど]
    A --> D[開発ツールチェーン]
    A --> E[対応するその他のツール]
```

既存の仕組みを使い続けながら、日常の更新操作をまとめられます。

もちろん、すべてのソフトウェアが必ず更新されるわけではありません。利用中のTopgradeのバージョン、環境、設定、各ツールの対応状況によって実行内容は変わります。

## インストール

公式の配布バイナリは[GitHub Releases](https://github.com/topgrade-rs/topgrade/releases)から入手できます。

Rustの開発環境がある場合は、Cargoから導入する方法もあります。

```bash
cargo install topgrade --locked
```

Homebrewを利用している場合は次の方法もあります。

```bash
brew install topgrade
```

Nobaraでは公式READMEに次の導入方法が案内されています。

```bash
sudo dnf install topgrade
```

ディストリビューションによって提供状況や導入方法が異なるため、利用環境に合わせて[公式README](https://github.com/topgrade-rs/topgrade#installation)を確認してください。

## 初回は更新内容を確認する

いきなり更新するのが不安な場合は、dry-runで予定される処理を確認できます。

```bash
topgrade --dry-run
```

dry-runは更新予定の確認用です。設定ファイルの生成や環境の検出処理など、一切の副作用がないことを保証するサンドボックスではありません。

実際の更新では、通常ユーザーとして次のコマンドを実行します。

```bash
topgrade
```

必要な処理ではsudoなどによる権限昇格が行われます。

## 設定も変更できる

Linuxでは通常、`~/.config/topgrade.toml`に設定ファイルが作成されます。XDG_CONFIG_HOMEを設定している場合はそのディレクトリが使われます。

```bash
topgrade --edit-config
```

例えば、OSの更新を別途管理する場合は、既存の設定の[misc]セクションに次の項目を設定できます。

```toml
[misc]
disable = ["system"]
```

設定例の詳細は[config.example.toml](https://github.com/topgrade-rs/topgrade/blob/main/config.example.toml)を参照してください。

## 便利だからこそ更新内容は確認する

Topgradeを利用しても、更新による互換性の問題がなくなるわけではありません。

特に開発環境では、コンパイラやライブラリの更新がビルド結果に影響することがあります。バージョンを固定しているプロジェクトでは、その固定方針を維持する必要があります。

また、本番サーバーの更新はメンテナンス計画やバックアップ、復旧手順に従うべきです。

個人のLinux環境の日常的な更新を簡単にすることと、管理された環境を無条件に一括更新することは別の話です。

## まとめ

Topgradeの魅力は、複数のパッケージマネージャーを使う環境でも、更新時の入口を一つにできることです。

```bash
topgrade
```

新しいパッケージマネージャーが増えても、対応している範囲では更新手順を個別に覚える必要がなくなります。

Linuxを普段使いしていて、複数の方法でソフトウェアを導入している人にとって、便利なツールだと思います。

## 参考資料

- [Topgrade公式リポジトリ](https://github.com/topgrade-rs/topgrade)
- [公式設定例](https://github.com/topgrade-rs/topgrade/blob/main/config.example.toml)

## 関連記事

- [AppImageをAMで管理する記事](https://zenn.dev/loach/articles/appimage-am-guide-review-2026)
