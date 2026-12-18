---
title: ".NETパッケージをNuGetにAPI経由でアップロードする方法"
emoji: "🚀"
type: "tech"
topics: ["nuget", "dotnet", "api", "package-management", "ci-cd", "publish", "github-actions", "secrets"]
published: true
---

.NETで開発したライブラリやツールをNuGetパッケージとして公開する際、毎回手動でアップロードするのは手間がかかります。

特にOSS開発では、バージョンの更新やテスト、パッケージの公開をCI/CDで自動化することで、リリース作業の負担を軽減できます。

ただし、パッケージをアップロードできることと、安全にリリースを運用できることは別の問題です。

この記事では、`dotnet nuget push` とAPIキーを使用した基本的な公開方法から、GitHub Actionsによる自動化、公開時に発生するエラーへの対処まで解説します。

## この記事を読むとできるようになること

- NuGet.orgのAPIキーを取得する
- .NETプロジェクトをNuGetパッケージとして公開する
- GitHub Actionsで公開処理を自動化する
- 公開時のエラーに対処する

## パッケージ公開の全体像

```mermaid
graph TD
    A["ビルド・テスト"] --> B["パッケージの生成"]
    B --> C["ID・バージョン・収録ファイルの確認"]
    C --> D["NuGet.orgへの公開"]
    D --> E["公開結果・インストールの確認"]
```

`dotnet pack` はパッケージを生成するコマンドであり、`dotnet nuget push` は生成済みのパッケージを公開するコマンドです。

この2つを分けて考えることで、公開前にパッケージの内容を確認できます。

## 事前準備

以下の環境を用意します。

- .NET SDK
- パッケージ化する.NETプロジェクト
- NuGet.orgのアカウント

NuGet.orgは、.NET向けのライブラリやツールを配布するための公開パッケージリポジトリです。

利用者はNuGet.orgに公開されたパッケージを.NET CLIやVisual Studioなどから取得できます。

## Step 1: NuGet APIキーの取得

[NuGet.org](https://www.nuget.org/) にログインし、APIキーを取得します。

1. 画面右上のユーザー名をクリックする
2. `API Keys` を選択する
3. `Create` をクリックする
4. APIキーの名前、有効期限、権限、対象パッケージを設定する
5. APIキーを生成して安全な場所に保管する

APIキーを作成する際は、以下の点に注意してください。

| 設定項目 | 推奨設定 |
| --- | --- |
| Key Name | プロジェクトや用途が分かる名前 |
| 有効期限 | 必要以上に長くしない |
| 権限 | 公開に必要な権限のみ |
| 対象パッケージ | 対象のPackage IDに限定 |

すべてのパッケージを操作できるAPIキーを複数のプロジェクトで使い回すよりも、プロジェクトごとに権限を限定したキーを発行することを推奨します。

:::message alert
APIキーはソースコードやGitリポジトリに直接記述しないでください。漏洩した場合は、速やかに無効化してください。
:::

## Step 2: NuGetパッケージの生成

以下のコマンドで、Release構成のパッケージを生成します。対象のプロジェクトディレクトリで実行してください。

```bash
dotnet pack --configuration Release --output ./out
```

生成されるファイルの例は以下のとおりです。

```text
out/
└── YourPackage.1.0.0.nupkg
```

公開前には、少なくとも以下の項目を確認しておきます。

- Package ID
- バージョン
- 対象フレームワーク
- 依存パッケージ
- ライセンス
- パッケージに含まれるファイル

`.nupkg` はZIP形式のファイルなので、アーカイブ管理ツールなどで内容を確認できます。

例えばLinuxでは、以下のコマンドで収録ファイルを確認できます。

```bash
unzip -l ./out/YourPackage.1.0.0.nupkg
```

Roslyn Analyzerの場合は、AnalyzerのDLLが適切なディレクトリに含まれているかなど、通常のクラスライブラリとは異なる確認も必要になります。

## Step 3: NuGet.orgへのプッシュ

`dotnet nuget push` コマンドを使用してパッケージを公開します。

以下はBashを使用する場合の例です。APIキーを対話的に入力することで、キーそのものがシェルのコマンド履歴に残ることを避けます。

```bash
read -rs -p "NuGet API Key: " NUGET_API_KEY
printf '\n'

dotnet nuget push ./out/YourPackage.1.0.0.nupkg \
  --api-key "$NUGET_API_KEY" \
  --source https://api.nuget.org/v3/index.json

unset NUGET_API_KEY
```

APIキーはコマンドの実行中にプロセス引数として参照される可能性があるため、信頼できる環境で実行してください。

### よく使うオプション

| オプション | 説明 |
| --- | --- |
| `--api-key` | APIキーの指定 |
| `--source` | 公開先の指定 |
| `--skip-duplicate` | HTTP 409競合を警告として扱う |
| `--timeout` | タイムアウト時間の指定 |
| `--force-english-output` | 出力を英語にする |
| `--no-symbols` | シンボルパッケージの公開を省略する |

シンボルパッケージも公開したい場合は、プロジェクトファイルに以下の設定を追加できます。

```xml
<PropertyGroup>
  <IncludeSymbols>true</IncludeSymbols>
  <SymbolPackageFormat>snupkg</SymbolPackageFormat>
</PropertyGroup>
```

## GitHub Actionsによる公開の自動化

手動でパッケージを公開する方法でも問題ありませんが、継続的に開発するOSSではCI/CDによる自動化が便利です。

### GitHub Actions Secretsの設定

GitHubリポジトリの以下の画面を開きます。

1. `Settings`
2. `Secrets and variables` → `Actions`
3. `New repository secret`

以下の内容を登録します。

| 項目 | 設定値 |
| --- | --- |
| Name | `NUGET_API_KEY` |
| Secret | NuGet.orgで発行したAPIキー |

### ワークフローの作成

以下は、Gitタグのプッシュを契機として、ビルド・テスト・パッケージ生成・公開を行うワークフローの例です。

```yaml:.github/workflows/publish-nuget.yml
name: Publish NuGet Package

on:
  push:
    tags:
      - 'v*'

permissions:
  contents: read

jobs:
  publish:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v6
        with:
          persist-credentials: false

      - name: Setup .NET
        uses: actions/setup-dotnet@v6
        with:
          dotnet-version: '10.0.x'

      - name: Determine version
        env:
          TAG: ${{ github.ref_name }}
        run: |
          if [[ ! "$TAG" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
            echo "Invalid release tag"
            exit 1
          fi
          echo "VERSION=${TAG#v}" >> "$GITHUB_ENV"

      - name: Build
        run: >
          dotnet build YourSolution.sln
          --configuration Release
          -p:Version="$VERSION"

      - name: Test
        run: >
          dotnet test YourSolution.sln
          --configuration Release
          --no-build

      - name: Pack
        run: >
          dotnet pack src/YourPackage/YourPackage.csproj
          --configuration Release
          --no-build
          --output ./out
          -p:Version="$VERSION"
          -p:PackageVersion="$VERSION"

      - name: Verify package
        run: |
          test -f "out/YourPackage.$VERSION.nupkg"
          unzip -l "out/YourPackage.$VERSION.nupkg"

      - name: Publish
        env:
          NUGET_API_KEY: ${{ secrets.NUGET_API_KEY }}
        run: >
          dotnet nuget push
          "out/YourPackage.$VERSION.nupkg"
          --api-key "$NUGET_API_KEY"
          --source https://api.nuget.org/v3/index.json
```

ソリューション名、プロジェクトのパス、Package ID、.NET SDKのバージョンは実際のプロジェクトに合わせて変更してください。

また、この例では公開対象のプロジェクトがソリューションのビルドに含まれていることを前提としています。パッケージ内容の検査や、別のプロジェクトからインストールして利用できるかのテストは、必要に応じて公開前の検証工程に追加してください。

### リリースの実行

例えば、公開を承認したコミットに対して以下のタグを作成します。

```bash
git tag v1.0.0
git push origin v1.0.0
```

GitHub Actionsが起動し、ビルドとテストが成功した場合にパッケージが公開されます。

通常のコミットごとに公開するのではなく、リリースタグを契機にすることで、開発中の変更と正式なリリースを分離できます。公開権限を持つ人だけがリリースタグを作成できるよう、タグの保護ルールなども検討してください。

## --skip-duplicate は常に必要なのか

CI/CDのサンプルでは、以下のオプションを見かけることがあります。

```bash
--skip-duplicate
```

既に公開されているPackage IDとバージョンの組み合わせに対するHTTP 409を、エラーではなく警告として扱うオプションです。

ワークフローを再実行する場合には便利ですが、注意点もあります。

例えば、コードを修正したにもかかわらず、バージョン番号を更新し忘れたとします。

このとき `--skip-duplicate` を指定していると、新しいパッケージが公開されていなくても処理が成功する可能性があります。

**CIの成功と、意図したパッケージが公開されたことは同義ではありません。**

そのため、通常のリリースでは競合をエラーとして検出し、同一成果物の再送を許容したい場合に限って使用するという運用も有効です。

## よくあるエラーと対処方法

| エラー・症状 | 確認する内容 |
| --- | --- |
| HTTP 400 | パッケージの形式や検証エラー |
| HTTP 403 | APIキーの有効期限、権限、Package IDの所有権 |
| HTTP 409 | 同じID・バージョンが公開済みではないか |
| ファイルが見つからない | `dotnet pack` の出力先 |
| タイムアウト | ネットワークや公開先の稼働状況 |
| 公開後に検索で見つからない | NuGet.org側での検証・インデックス処理の状況 |

NuGet.orgでは、公開済みのPackage IDとバージョンの組み合わせを上書きできません。

不具合を修正した場合は、新しいバージョンとして公開する必要があります。

また、誤って公開したパッケージを非表示にするUnlist機能もありますが、パッケージそのものを完全に削除する操作ではない点に注意してください。

## 長期APIキーを保存しないTrusted Publishing

GitHub ActionsからNuGet.orgへ公開する方法として、Trusted Publishingも利用できます。

OIDCを使用してワークフローを認証し、公開時に短期間だけ有効なAPIキーを取得する方式です。

| | APIキー方式 | Trusted Publishing |
| --- | --- | --- |
| 認証情報 | 事前発行したAPIキー | 一時的なAPIキー |
| GitHub Secretsへの長期キー保存 | 必要 | 不要 |
| キーの更新管理 | 必要 | 長期キーの更新は不要 |
| 初期設定 | 比較的簡単 | 信頼ポリシーの設定が必要 |

既存プロジェクトではAPIキー方式を利用できますが、新規にCI/CDを構築する場合はTrusted Publishingも検討する価値があります。

詳細は[公式ドキュメント](https://learn.microsoft.com/en-us/nuget/nuget-org/trusted-publishing)を参照してください。

## まとめ

`dotnet nuget push` を使用することで、NuGetパッケージの公開を自動化できます。

ただし、自動化すること自体が目的ではありません。

- テストに成功したコードを公開する
- パッケージの内容を確認する
- バージョンとGitタグの整合性を保つ
- APIキーの権限を必要最小限にする
- 意図したバージョンが公開されたことを確認する

これらをリリース手順に組み込むことで、公開作業の効率化だけでなく、リリースの品質向上にもつながります。

## 参考資料

- [NuGetパッケージの公開方法](https://learn.microsoft.com/ja-jp/nuget/nuget-org/publish-a-package)
- [dotnet nuget pushコマンド](https://learn.microsoft.com/ja-jp/dotnet/core/tools/dotnet-nuget-push)
- [Scoped API Keys](https://learn.microsoft.com/en-us/nuget/nuget-org/scoped-api-keys)
- [NuGetシンボルパッケージ](https://learn.microsoft.com/en-us/nuget/create-packages/symbol-packages-snupkg)
- [Trusted Publishing](https://learn.microsoft.com/en-us/nuget/nuget-org/trusted-publishing)
- [GitHub Actions Secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)
