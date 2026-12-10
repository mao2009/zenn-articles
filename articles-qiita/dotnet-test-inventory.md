---
title: "AI駆動開発で増えすぎたテストを棚卸しする ― .NET業務アプリの検証コストを見直す"
type: tech
topics: ["C#", ".NET", "テスト", "PowerShell", "生成AI"]
published: true
---

## はじめに

C#、.NET、WPFを使用した業務アプリケーションを、複数のAIコーディングエージェントで開発しています。

AIによる開発を安全に進めるため、テストの追加、実DB検証、GUIテスト、独立レビュー、正式統合ゲートなどを整備してきました。

しかし、テスト基盤が肥大化するにつれて、検証環境やテスト実行枠の不足が開発のボトルネックになってきました。

そこで、新しいテストを増やすことよりも、既存テストの棚卸しを優先することを考えています。

今回は、その具体的な方法を整理します。

## 1. テスト件数だけで判断しない

テスト件数が増加しても、検出できる不具合の種類が同じであれば、品質保証上の利益は限定的かもしれません。

まず、以下の情報を収集します。

- テストクラス・テストケース
- 実行時間・初期化時間
- 検証対象となる仕様
- 外部環境への依存
- 成功・失敗・スキップの履歴
- 必須品質ゲートとの関係

テスト件数だけでなく、検証範囲と実行コストを把握します。

## 2. テスト結果から実行時間を集計する

.NETのVSTest環境では、TRX形式でテスト結果を出力できます。

```bash
dotnet test --logger "trx;LogFilePrefix=inventory"
```

TRXには各テストの実行結果や実行時間が記録されます。

PowerShellで実行時間の長いテストを抽出する例です。

```powershell
$results = foreach ($file in Get-ChildItem `
    -Path . -Filter *.trx -Recurse) {

    [xml]$trx = Get-Content $file.FullName -Raw

    $nodes = $trx.SelectNodes(
        "//*[local-name()='UnitTestResult']"
    )

    foreach ($test in $nodes) {
        $duration = [TimeSpan]::Zero

        if ([TimeSpan]::TryParse(
            [string]$test.duration,
            [ref]$duration
        )) {
            [PSCustomObject]@{
                Test = $test.testName
                Outcome = $test.outcome
                Seconds = $duration.TotalSeconds
                Source = $file.FullName
            }
        }
    }
}

$results |
    Sort-Object Seconds -Descending |
    Select-Object -First 30 |
    Format-Table -AutoSize
```

これは棚卸し用の未実行サンプルです。過去の結果を混在させないよう、実際の運用では対象コミットや実行ディレクトリを限定します。実DBやGUIなどを含むテストの起動は、プロジェクトの既存の安全な実行手順に従います。

また、個別テストの実行時間だけでは、ビルド時間、環境構築時間、共有リソースの待機時間などを正確に把握できません。

CI全体の経過時間も別途計測します。

## 3. テストを目的別に分類する

以前の記事で紹介した検証分類を使用します。

| 分類 | 検証目的 |
|---|---|
| Static | 静的検査 |
| Build | ビルド検証 |
| Fast | 高速な基本テスト |
| Related | 変更箇所の検証 |
| Integration | 結合テスト |
| Full | 全体回帰 |
| GuiTargeted | 対象画面のGUI検証 |
| GuiFull | 全GUI検証 |

これらはプロジェクト横断の概念的な分類です。

Autoは検証の自動選択、Allは一括実行、Releaseは品質ゲートとして別に管理します。

## 4. 重複テストを調査する

同じ機能が複数の層で検証されている場合、各テストが独自に保証している内容を確認します。

例えば、数量と単価から金額を計算する処理です。

| テスト | 検証する内容 |
|---|---|
| ユニットテスト | 計算結果・丸め規則・境界値 |
| 実DBテスト | 保存精度・再読込・トランザクション |
| GUIテスト | 入力操作・表示・保存ボタンの動作 |

同じ機能を扱っていても、それぞれ異なる責務を検証していれば、必要なテストです。

一方、GUIを起動しなければ確認できない理由がない計算パターンまでGUIで網羅しているのであれば、より軽量なテスト層への移動を検討できます。

## 5. テストの処置を分類する

| 判定 | 対応 |
|---|---|
| KEEP | 現状維持 |
| OPTIMIZE | 初期化や実行処理の改善 |
| MOVE_LOWER | より軽量なテスト層へ移動 |
| CONSOLIDATE | 重複検証の集約 |
| PERIODIC | 定期検証への移管を提案 |
| INVESTIGATE | 不安定な失敗や目的不明の調査 |
| REMOVE_CANDIDATE | 削除可能性の調査 |

これらは棚卸し段階の判定です。

必須テストの削除や実行条件の変更は、検証範囲への影響を確認し、必要な承認を得てから実施します。

## 6. テストの実行時間と待機時間を分離する

AIエージェントがテスト結果を得るまでには、実際のテスト時間以外にもさまざまな時間が含まれます。

```text
検証全体の経過時間（直列の場合）
  = 実行枠の待機時間
  + ビルド時間
  + 環境初期化時間
  + テスト実行時間
  + 結果回収時間
```

並列実行の場合は、重複時間を二重計上せず、実際の経過時間と各工程のリソース消費を別に記録します。

テスト自体が高速でも、実行枠の待機時間が長ければ開発効率は改善されません。

テストランナーでは、各工程の開始・終了時刻を個別に記録することが重要です。

## 7. 環境障害を製品の不具合と区別する

| 判定 | 意味 |
|---|---|
| PASSED | 検証成功 |
| FAILED | 検証失敗（原因は要調査） |
| BUSY | 実行枠を取得できない |
| BLOCKED_ENVIRONMENT | 環境条件が不足 |
| NOT_RUN | 未実行 |

必要なデータベースやGUI環境が存在しない状態で、製品コードを何度も修正しても問題は解決しません。

再試行回数を制御し、環境の復旧条件を記録します。

## 8. AIにテスト棚卸しの方針を与える

AGENTS.mdや個別の実行プロンプトに、以下のような方針を記載する方法があります。

```markdown
## Test Inventory Policy

- Identify the purpose of each test.
- Measure setup and execution costs separately.
- Identify overlapping verification responsibilities.
- Prefer lower-cost verification when equivalent.
- Investigate flaky tests before modifying them.
- Do not delete tests only because they are slow.
- Do not weaken assertions to reduce execution time.
- Do not change mandatory quality gates without approval.
- Report proposed changes before implementation.
```

AIにテストの高速化を依頼するだけでは、検証の省略や過剰な基盤変更につながる可能性があります。

まずは調査と改善候補の提示を行わせることが重要です。

## 9. 改善効果を評価する

| 指標 | 評価目的 |
|---|---|
| テスト実行時間 | 検証処理の高速化 |
| 排他待機時間 | リソース競合の削減 |
| 環境ブロック率 | 実行環境の安定性 |
| Issue完了時間 | 開発全体の効率 |
| 検証範囲 | 品質保証の維持 |
| 統合後の不具合 | 実際の品質への影響 |

高速化によってテストの検証能力が低下していないかも確認します。

## まとめ

AI駆動開発では、テストの追加だけでなく、既存テストの整理も重要になります。

新しい基盤を追加し続ける前に、現在の検証が何を保証し、どれだけのコストを必要としているのかを確認します。

テストを減らすことが目的ではありません。必要な品質を、適切な方法とコストで保証することが目的です。

本記事は、現在進めているテスト基盤の見直しに関する方針と実装例です。棚卸しや改善による効果がすべて実証済みという意味ではありません。

## 関連記事

- [.NETプロジェクトでCI・テストを段階化する](https://qiita.com/items/ddfc65735cb063a4636e)
- [PowerShellでGUIテストを非同期キュー化する](https://qiita.com/items/d7fc8c8d4fb92fcc68ee)
- [AIコーディングエージェントの過剰品質を抑制する](https://qiita.com/items/50f03d6bf3c0c8aaaa5a)
