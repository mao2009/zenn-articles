---
title: "Topgradeの使い方 ― LinuxのAPT・DNF・Flatpakなどの更新をまとめる"
type: tech
topics: ["Linux", "Rust", "CLI", "パッケージ管理", "Topgrade"]
published: true
---

## Topgradeとは

Linuxでは、OSのパッケージ、Flatpak、開発用CLIなどを異なる仕組みで管理することがあります。

更新方法が増えると、それぞれのコマンドを実行する手間も増えます。

[Topgrade](https://github.com/topgrade-rs/topgrade)は、対応するツールを検出し、各ツールの更新処理を呼び出すRust製のOSSです。既存のパッケージマネージャーを置き換えるものではありません。

## 1. インストール

公式の配布バイナリは[Releases](https://github.com/topgrade-rs/topgrade/releases)にあります。

Cargoを利用する場合：

```bash
cargo install topgrade --locked
```

Homebrewを利用する場合：

```bash
brew install topgrade
```

Nobaraで提供されているパッケージを利用する場合：

```bash
sudo dnf install topgrade
```

上記は選択肢です。利用環境に合う方法を一つ選びます。他のディストリビューションの導入方法は[公式README](https://github.com/topgrade-rs/topgrade#installation)を確認してください。

## 2. 更新する

まずバージョンと使用可能なオプションを確認します。

```bash
topgrade --version
topgrade --help
```

実行予定の更新を確認します。

```bash
topgrade --dry-run
```

dry-runでも環境の検出などは行われるため、副作用を完全に隔離する機能ではありません。

実際に更新する場合は通常ユーザーで実行します。

```bash
topgrade
```

必要な操作ではsudoなどが利用されます。

## 3. どのような更新をまとめられるか

| 管理対象 | 個別の更新コマンドの例 |
|---|---|
| Debian系のOSパッケージ | `sudo apt update && sudo apt upgrade` |
| Fedora系のOSパッケージ | `sudo dnf upgrade` |
| Flatpak | `flatpak update` |
| Rustツールチェーン | `rustup update` |
| pipxのツール | `pipx upgrade-all` |

対応する更新ステップはTopgradeのバージョンや環境、設定によって異なります。表は各ツールの代表的な更新操作であり、Topgradeが常にこの文字列どおりに実行するという意味ではありません。

## 4. 必要に応じて設定する

設定を編集するには次のコマンドを使用できます。

```bash
topgrade --edit-config
```

Linuxの既定の設定ファイルは通常`~/.config/topgrade.toml`です。XDG_CONFIG_HOMEを使用する環境ではその指定先が基準になります。

OSの更新を別管理にする例：

```toml
[misc]
disable = ["system"]
```

既存の[misc]セクションに項目を追加・変更します。同じセクションを重複して定義しないようにします。

一時的にステップを除外する場合：

```bash
topgrade --disable system
```

スキップされた処理の理由も表示したい場合：

```bash
topgrade --show-skipped
```

詳細は[公式設定例](https://github.com/topgrade-rs/topgrade/blob/main/config.example.toml)を参照してください。

## 5. 更新後の注意点

- 更新の失敗やスキップを成功とみなさず、結果を確認する
- バージョン固定が必要な開発ツールは既存の管理方針を維持する
- 重要なデータや設定は更新前にバックアップする
- 本番環境での無条件の一括更新は避け、既存の変更管理に従う

## まとめ

複数のパッケージマネージャーを使用していても、日常的な更新の入口を`topgrade`にまとめられます。

更新するためのコマンドをいくつも覚えておく必要がなくなるのが便利です。

本記事のコマンド例は公式ドキュメントとソースコードに基づく説明です。すべての環境で実行検証したものではありません。

## 関連記事

- [AppImageをAMで管理する記事](https://qiita.com/items/01853c9b1ad051a6f1ba)
