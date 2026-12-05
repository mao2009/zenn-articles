---
title: "OSSの英語ドキュメントをSSOTにして、翻訳の陳腐化をCIで検出する"
emoji: "🌐"
type: "tech"
topics: ["githubactions", "documentation", "oss", "powershell", "ci"]
published: true
---

OSSを日本語と英語の両方で公開していると、READMEや設計ドキュメントの翻訳を用意したくなることがあります。

しかし、ドキュメントが増えてくると次の問題が発生します。

- 英語版を更新したのに日本語版を更新し忘れる
- どちらが正しい情報なのか分からなくなる
- 翻訳側だけ内容が変わり、設計上のSSOTが曖昧になる
- 古い翻訳をAIや開発者が正しい仕様として読んでしまう

私が開発している **PSXRecompStudio** でも、READMEやCPU仕様、アーキテクチャドキュメントの英語化を進める中で、この問題が現実的になってきました。

@[card](https://github.com/mao2009/PSXRecompStudio)

そこで、英語ドキュメントを **Canonical（正本） / SSOT** として明示し、日本語版などの翻訳が古くなっていないかをGitHub Actionsで検出する仕組みを追加しました。

この記事では、その考え方と実装を紹介します。

## なぜ翻訳ドキュメントにSSOTが必要なのか

例えば、次の2つのREADMEがあるとします。

```text
README.md
README.ja.md
```

両方を同じ重要度で管理すると、一見分かりやすそうですが、更新時に問題が起きます。

README.mdだけを更新した場合、README.ja.mdは古い情報になります。

逆にREADME.ja.mdだけに新しい説明を追加すると、今度は英語版と日本語版のどちらが正しいのか分からなくなります。

そのためPSXRecompStudioでは、維持するドキュメントについて、

**英語版をCanonical / SSOTとし、翻訳版はCanonicalに従属する**

というルールにしました。

翻訳版は便利な入口ではありますが、仕様や設計判断の最終的な参照先ではありません。

## Canonicalと翻訳の対応関係をJSONで管理する

まず、どのファイルがCanonicalで、どのファイルが翻訳なのかを機械的に扱えるようにします。

PSXRecompStudioでは `config/docs/translations.json` を用意しました。

```json
{
  "version": 1,
  "pairs": [
    {
      "canonical": "README.md",
      "translation": "README.ja.md",
      "language": "ja",
      "canonicalMarker": "[English README (Canonical / SSOT)](README.md)"
    }
  ]
}
```

ここでは、

- `README.md` がCanonical
- `README.ja.md` が日本語翻訳
- 翻訳側にはCanonicalへのリンクを必須とする

という関係を定義しています。

対応関係をコードに直接書かずJSONへ分離したことで、対象ドキュメントが増えた場合も設定を追加するだけで済みます。

## 翻訳側からCanonicalを明示する

翻訳版には、どのファイルが正本なのかを明示するリンクを入れます。

例えばREADME.ja.mdなら、次のような形です。

```markdown
[English README (Canonical / SSOT)](README.md)
```

単なるリンクではなく、

**この翻訳が何を元にしているのか**

を明示するためのマーカーとして利用します。

CIでは、このマーカーが翻訳ファイルに存在しているかも確認します。

## PowerShellで翻訳関係をチェックする

チェック処理はPowerShellで実装しました。

大まかな処理は次の通りです。

1. `translations.json` を読み込む
2. Canonicalファイルが存在するか確認する
3. 翻訳ファイルが存在するか確認する
4. 翻訳側にCanonicalマーカーがあるか確認する
5. Git履歴から両ファイルの最終更新日時を取得する
6. Canonicalの方が新しければ警告する

例えば、ファイルの存在確認は次のようにできます。

```powershell
if (-not (Test-Path $canonical)) {
    Write-Error "Canonical document is missing: $canonical"
    $hasStructuralError = $true
}

if (-not (Test-Path $translation)) {
    Write-Error "Registered translation is missing: $translation"
    $hasStructuralError = $true
}
```

翻訳側にCanonicalへの参照があるかも確認します。

```powershell
$translationContent = Get-Content $translation -Raw

if (-not $translationContent.Contains($marker)) {
    Write-Error "Translation does not contain its required Canonical marker"
    $hasStructuralError = $true
}
```

このような構造上の問題は、CIを失敗させます。

## Git履歴から翻訳の鮮度を確認する

今回の仕組みで重要なのが、単純なファイル比較ではなく **Git履歴を使って翻訳の鮮度を確認する** 点です。

最後に変更されたコミットを取得します。

```powershell
$canonicalCommit = git log -1 --format=%H -- $canonical
$translationCommit = git log -1 --format=%H -- $translation
```

さらに最終更新時刻も取得します。

```powershell
$canonicalTime = [DateTimeOffset]::FromUnixTimeSeconds(
    [int64](git log -1 --format=%ct -- $canonical)
)

$translationTime = [DateTimeOffset]::FromUnixTimeSeconds(
    [int64](git log -1 --format=%ct -- $translation)
)
```

Canonicalの方が新しい場合は、翻訳が古い可能性があります。

```powershell
if ($canonicalTime -gt $translationTime) {
    Write-Warning "Translation may be stale"
}
```

これにより、README.mdを更新したあとREADME.ja.mdを更新し忘れた、といった状態をCI上で発見できます。

## 「古い可能性」と「内容が違う」は別物

ここで重要なのは、Canonicalの更新日時が新しいからといって、翻訳内容が必ず古いとは限らないことです。

例えば、英語版の誤字だけを直した場合、日本語版を更新する必要はありません。

そのためPSXRecompStudioでは、翻訳の鮮度チェックを **エラーではなくWarning** としています。

```text
Translation may be stale
```

という情報を出し、人間が確認します。

一方で、

- Canonicalファイルが存在しない
- 翻訳ファイルが存在しない
- Canonicalへの必須リンクがない

といった構造的な問題はCIエラーにしています。

つまり、

**機械的に確定できる問題はCIで止め、意味の判断が必要なものは人間へ渡す**

という分け方です。

## GitHub Actionsで自動実行する

このチェックをGitHub Actionsから実行します。

```yaml
name: Documentation Translation Check

on:
  pull_request:
    branches: [main]
    paths:
      - 'README*.md'
      - 'docs/**'
      - 'config/docs/translations.json'
      - 'scripts/ci/check-documentation-translations.ps1'

jobs:
  translation-relationships:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout full history
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Check translation relationships and freshness
        shell: pwsh
        run: ./scripts/ci/check-documentation-translations.ps1
```

ポイントは `fetch-depth: 0` です。

今回のチェックでは `git log` を使って各ファイルの最終更新コミットを取得するため、浅いcloneでは正しい履歴を取得できない可能性があります。

そのためCIではGit履歴全体を取得しています。

## ドキュメント自体にもCanonicalのルールを書く

CIだけでルールを持っていると、初めてリポジトリを見る人には意図が分かりません。

そのためPSXRecompStudioでは、ドキュメントの案内ページにも、

- 英語をCanonical languageとする
- 翻訳はCanonicalに従属する
- 翻訳の鮮度チェックは意味的な差異を断定しない

といった方針を書いています。

CIはルールを強制する仕組みですが、ルールそのものの意図は人間が読めるドキュメントにも残すようにしています。

## なぜ自動翻訳までしないのか

Canonicalが更新されたら、自動的に日本語版も翻訳し直す仕組みにすることもできます。

しかし今回はそこまで行っていません。

理由は、ドキュメントの更新内容によっては翻訳不要の場合もあり、自動翻訳した文章をそのままマージしてよいとは限らないためです。

特に設計ドキュメントでは、用語の選択や既存ドキュメントとの整合性も重要になります。

そのため現状では、

```text
Canonicalが更新された
        ↓
CIが翻訳の古さを警告
        ↓
人間が差分を確認
        ↓
必要なら翻訳を更新
```

という流れにしています。

## PSXRecompStudioでの英語化

今回この仕組みを入れた背景には、PSXRecompStudioのドキュメント英語化があります。

PSXRecompStudioでは、PlayStationのMIPS R3000Aを扱うため、

- CPU仕様
- レジスタセット
- 命令フォーマット
- 命令セット
- 例外処理
- COP0
- メモリマップ
- パイプラインとDelay Slot
- CPUテスト仕様

など、多数の技術ドキュメントを管理しています。

海外の開発者やAI開発エージェントからも参照しやすくするため、維持対象のドキュメントは英語をCanonicalとする方向へ整理しました。

ドキュメントが数個なら手動でも管理できますが、数が増えるほど「どちらが正本か」「翻訳が追従しているか」を仕組みで管理する意味が大きくなります。

## まとめ

多言語ドキュメントを用意する場合、単純に翻訳ファイルを増やすだけでは、時間が経つほど内容がずれていきます。

今回PSXRecompStudioでは、

- 英語ドキュメントをCanonical / SSOTにする
- 翻訳との対応関係をJSONで管理する
- 翻訳側からCanonicalを明示する
- Git履歴から更新順を確認する
- 構造的な問題はCIエラーにする
- 翻訳の古さはWarningとして人間に確認させる

という仕組みにしました。

翻訳内容そのものをCIが理解する必要はありません。

まずは **「どちらが正しいのか」と「確認が必要そうな状態」を機械的に管理する** だけでも、多言語ドキュメントの運用はかなり安定します。

@[card](https://github.com/mao2009/PSXRecompStudio)

最後まで読んでいただきありがとうございました。

## 関連記事

- [AI時代のリファクタリング ― AIが保守するコードにも綺麗な設計は必要なのか？](https://zenn.dev/loach/articles/refactoring-in-ai-era)
- [AI駆動開発時代のCI・テスト設計 ― 全テストを毎回実行することをやめる](https://zenn.dev/loach/articles/ai-ci-staged-testing)
