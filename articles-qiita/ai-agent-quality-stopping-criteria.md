---
title: "AIコーディングエージェントの過剰品質を抑制する ― 完了条件とレビュー基準の設計"
type: tech
topics: ["生成AI", "AIエージェント", "テスト", "コードレビュー", "開発プロセス"]
published: true
---

## はじめに

AIコーディングエージェントに実装、テスト、レビュー、修正を繰り返させていると、必要以上に作業を続けることがあります。

小規模な不具合修正で大規模なリファクタリングを行ったり、軽微なレビュー指摘のために全体回帰を繰り返したりするケースです。

今回は、AIによる過剰品質を抑制するための開発ルールを整理します。

過剰品質とは高品質そのものではなく、必要な品質を満たした後も、追加の利益に見合わないコストを費やす状態を指します。

## 1. Issueの作業範囲を明確にする

AIに不具合修正を依頼するときは、修正内容だけでなく、対象外となる作業も定義します。

例えば、以下のような指示です。

```markdown
## Scope

- Fix the reported display issue.
- Preserve existing behavior outside the issue.
- Add regression tests for the reported defect.

## Out of scope

- Repository-wide refactoring
- Unrelated naming changes
- New dependencies
- Speculative feature additions
```

対象外の改善点が発見された場合は、現在のIssueとは分離します。

1 Issue・1ブランチという運用も、変更範囲の管理に有効です。

ただし、重大なセキュリティ上の問題など、現在の変更の安全性を損なう問題が判明した場合は、別Issue化だけで済ませず統合可否を再評価します。

## 2. Definition of Doneを定義する

AIに作業を継続させる場合は、終了条件が必要です。

```markdown
## Definition of Done

- Acceptance criteria are satisfied.
- Required tests have passed.
- Independent review is complete.
- No unresolved merge blockers remain.
- Required documentation is updated.
- Validation results correspond to the final candidate.

Stop when all required conditions are satisfied.
```

重要なのは、品質向上を無条件に継続することではなく、定義した完了条件を満たすことです。

## 3. レビュー指摘を重大度で分類する

すべてのレビュー指摘を同じように扱うと、軽微な問題でも修正と再検証が繰り返されます。

以下はレビュー基準の一例です。

| 重大度 | 内容 | 対応 |
|---|---|---|
| CRITICAL | データ破損・重大なセキュリティ問題 | 必須修正 |
| MAJOR | 主要機能の不具合・重大な仕様違反 | 必須修正 |
| MEDIUM | 無視できない品質上の問題 | 原則修正 |
| MINOR | 動作への影響が限定的な改善点 | 影響に応じて判断 |
| INFO | 提案・参考情報 | 任意 |

MERGE_BLOCKERは重大度とは別に、統合を妨げるかどうかの判定として管理します。

軽微な指摘でも、受入条件や必須要件に違反している場合は統合を妨げる可能性があります。

逆に、単なる改善提案であれば、現在のIssueで修正する必要はありません。

## 4. レビューの反復を制御する

レビューと修正の反復についても制御します。

例えば、以下のような方針です。

- 修正後は指摘箇所と変更の影響範囲を中心に再レビューする
- 重大な問題が残っている場合は継続する
- 統合を妨げる指摘がなくなったら終了条件を確認する
- 同じ問題が繰り返される場合は原因を再評価する
- 反復上限に達した場合は未解決事項を報告する

反復上限に達したことを理由に、重大な問題を残したまま統合してはいけません。

反復上限は品質ゲートを回避するためではなく、無意味な繰り返しを防止するためのものです。

## 5. テストを段階化する

小さな変更のたびに全体回帰を実行する必要はありません。

以前の記事で紹介した分類を利用します。

| 分類 | 用途 |
|---|---|
| Static | 静的検査 |
| Build | ビルド検証 |
| Fast | 高速な基本テスト |
| Related | 変更箇所の検証 |
| Integration | 結合テスト |
| Full | 全体回帰 |
| GuiTargeted | 対象画面のGUI検証 |
| GuiFull | 全GUI検証 |

Autoは検証の自動選択、Allは一括実行、Releaseは品質ゲートとして別に管理します。

実装中はFastやRelatedを優先し、統合前には必要なFullなどの検証を実施します。影響範囲が不明な場合は安全側に倒します。

## 6. GUIテストの実行条件を定義する

GUIテストはデスクトップ環境や共有リソースを必要とするため、実行コストが高くなる場合があります。

通常の開発では、変更内容とリスクに応じて実行を判断します。

| 変更内容 | GUIテストの判断例 |
|---|---|
| 内部計算処理 | 原則不要 |
| データアクセス層 | 影響範囲に応じて判断 |
| 軽微な文言変更 | 原則オプション |
| 保存操作・画面遷移 | 高リスクなら必須 |
| 複雑なGUI操作の変更 | 原則必須 |
| 正式リリース | 必要なGUI回帰を実施 |

GUIテストを実行しなかった場合は、GUI_NOT_RUNとして扱います。

GUI_VALIDATEDとは明確に区別します。

## 7. 環境障害で無意味な再試行をしない

AIエージェントが同一条件でテストを繰り返すことを防止します。

例えば、以下の状態です。

| 状態 | 対応 |
|---|---|
| PASSED | 検証成功 |
| FAILED | 原因調査と必要な修正 |
| QUEUED | 結果待ち。独立した作業は継続可能 |
| NOT_RUN | 未実行として記録 |
| BLOCKED_ENVIRONMENT | 環境障害を記録して停止 |
| BLOCKED_REQUIREMENT | 仕様判断を要求 |

環境障害が解消されていない場合、同じテストを繰り返しても意味がありません。

再試行は環境条件の変化や、原因に対応した修正がある場合に行います。一時的な障害が疑われる場合は、回数や時間に上限を設けます。

必須条件の未達による停止と、完了条件を満たした停止は明確に区別します。

## 8. AGENTS.mdに過剰品質の抑制方針を記載する

以下はAIコーディングエージェント向けの方針例です。

```markdown
## Quality and Scope Policy

- Implement only the approved requirements.
- Prefer minimal, localized changes.
- Preserve behavior outside the approved scope.
- Avoid speculative features and abstractions.
- Keep unrelated improvements out of scope.
- Use staged tests during implementation.
- Run all required integration gates.
- Resolve all merge-blocking findings.
- Do not lower severity to bypass quality gates.
- Do not repeatedly retry unchanged environmental failures.
- Stop when the Definition of Done is satisfied.
- Report residual risks and unexecuted checks.
```

このような方針を定義することで、AIに品質の追求と作業の終了を両立させやすくなります。

## 9. プロジェクト全体の効率を評価する

個別のIssueの品質だけでなく、プロジェクト全体の開発効率も評価します。

例えば、以下の指標です。

- Issueの完了までに必要な時間
- トークン消費量
- レビューと修正の反復回数
- 全体回帰テストの実行回数
- 変更範囲の大きさ
- 完了したIssue数
- 統合後の不具合発生率

単にレビュー回数やテスト回数を削減するだけでは、改善したとは判断できません。

変更のリスクや難易度、モデル、実行環境などの条件も考慮し、品質を維持しながら開発コストを削減できているかを確認します。

## まとめ

AIコーディングエージェントの過剰品質を抑制するためには、以下の設計が重要です。

- 作業範囲を限定する
- 完了条件を定義する
- レビュー指摘を分類する
- テストを段階化する
- リスクに応じてGUIテストを実行する
- 無意味な再試行を防ぐ
- 必須の品質ゲートは維持する

AIに品質を向上させる指示を与えるだけでは、開発全体が最適化されるとは限りません。

必要な品質に到達した時点で作業を終了できる仕組みも必要です。

過剰品質の抑制は品質保証の放棄ではありません。

品質保証に使用するリソースを適切に配分するための設計です。

※本記事は開発経験に基づく実践方針の紹介です。記載した方針例や分類はプロジェクトごとに調整する必要があります。コスト削減率を定量的に実証したものではありません。

## 関連記事

- [AI駆動開発で増えすぎたテストを棚卸しする ― .NET業務アプリの検証コストを見直す](https://qiita.com/items/9bd9cd742c89c926b6cd)

- [AIコーディングエージェントのためのリファクタリング ― 何を直し、何を直さないべきか](https://qiita.com/items/1b07d1c67a09d8e5a55d)
- [.NETプロジェクトでCI・テストを段階化する ― Fast・Related・Fullの使い分け](https://qiita.com/items/ddfc65735cb063a4636e)
- [PowerShellでGUIテストを非同期キュー化してAIエージェントの待機時間を減らす](https://qiita.com/items/d7fc8c8d4fb92fcc68ee)
- [設計書だけでは守れないので、C#のアーキテクチャルールをコンパイル時にチェックするAnalyzerを作った](https://qiita.com/items/99d77cae0b08037aa44d)
