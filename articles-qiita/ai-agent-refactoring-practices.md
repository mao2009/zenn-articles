---
title: "AIコーディングエージェントのためのリファクタリング ― 何を直し、何を直さないべきか"
type: tech
topics: ["CSharp", "リファクタリング", "設計", "生成AI", "AIエージェント"]
published: true
---

## はじめに

AIコーディングエージェントを利用した開発では、コードの実装や修正を高速に行えるようになりました。

しかし、大規模なプロジェクトでは、コードを書く時間だけでなく、既存コードの調査、テスト、レビュー、再修正にも時間がかかります。

AIがコードを保守する場合、どのようなリファクタリングが効果的なのでしょうか。

今回は、C#と.NETを例に、AI駆動開発におけるリファクタリングの判断基準を整理します。

## 1. 巨大なクラスの責務を分離する

例えば、以下のようなViewModelを考えます。

```csharp
public class ShippingViewModel
{
    // 検索処理
    // 入力検証
    // データベース更新
    // Excel出力
    // QRコード生成
    // 印刷処理
    // 画面状態管理
}
```

複数の責務が一つのクラスに集中しています。

AIが印刷処理を修正する場合でも、他の処理を含む大きなファイルを調査することになるかもしれません。

また、複数のエージェントが異なる機能を修正する場合にも、同じファイルへの変更が集中します。

例えば、以下のように責務を分離します。

```text
Shipping/
├── ShippingViewModel.cs
├── ShippingQueryService.cs
├── ShippingUpdateService.cs
├── ShippingValidator.cs
├── ShippingExcelExporter.cs
└── ShippingPrintService.cs
```

変更対象が明確になれば、AIに依頼する作業範囲を限定しやすくなります。

ただし、行数だけを基準に分割するのではなく、変更理由や責務を基準に分離することが重要です。

## 2. 過度な抽象化を避ける

責務分離は重要ですが、抽象化を増やせば必ず保守性が向上するわけではありません。

例えば、処理が以下のような経路を通る場合です。

```text
ViewModel
  → UseCase
    → Facade
      → Service
        → Manager
          → Provider
            → Repository
```

各層に明確な責務があれば問題ありません。

しかし、単に次の層へ処理を委譲するだけのクラスが大量に存在すると、AIが処理を追跡するために複数のファイルを参照する必要があります。

抽象化の目的を確認し、不要な中間層があれば整理します。

将来の拡張を想定して抽象化することと、実際に必要な抽象化を行うことは区別した方がよいと思います。

## 3. 副作用を分離する

データの計算とデータベース更新が同じ処理に含まれていると、テストが複雑になります。

例えば、以下のような処理です。

```csharp
public async Task UpdateAsync(Order order)
{
    order.Total = order.Quantity * order.UnitPrice;
    await repository.SaveAsync(order);
}
```

計算処理を独立させます。

```csharp
public static decimal CalculateTotal(
    int quantity,
    decimal unitPrice)
{
    return quantity * unitPrice;
}

public async Task UpdateAsync(Order order)
{
    order.Total = CalculateTotal(
        order.Quantity,
        order.UnitPrice);

    await repository.SaveAsync(order);
}
```

これによって計算処理をデータベースなしで検証できます。

```csharp
[Fact]
public void CalculateTotal_ReturnsExpectedValue()
{
    var result = CalculateTotal(3, 100m);

    Assert.Equal(300m, result);
}
```

上記は副作用の分離を説明するための簡略化した例です。

実際には、業務上の丸め規則、異常値、保存処理なども検証する必要があります。

AIが修正とテストを繰り返す場合、外部環境に依存しない検証を増やすことは有効です。

## 4. 命名とディレクトリ構成を統一する

同様の機能でも、プロジェクト内で命名規則が統一されていない場合があります。

```text
OrderService.cs
ProductManager.cs
CustomerHandler.cs
ShippingLogic.cs
```

実際には同様の責務を持っているにもかかわらず、異なる名称が使われているのであれば、探索が難しくなります。

AIはファイル名やクラス名を利用して関連コードを検索することがあります。

責務に対応する命名規則が統一されていれば、関連コードを発見しやすくなる可能性があります。

ただし、公開APIなどの名称変更には互換性への影響があるため、無条件に変更するべきではありません。

## 5. ドキュメントの重複を整理する

AIコーディングエージェント向けの指示が複数箇所に存在すると、更新漏れによって矛盾が生じることがあります。

例えば、以下のように役割を明確にします。

```text
AGENTS.md             AIエージェントの作業ルール
docs/architecture.md  アーキテクチャ
docs/testing.md       テスト実行方針
docs/specifications/  機能仕様
docs/adr/             設計上の意思決定
```

同じ内容をすべてのファイルに記載するのではなく、正本を決め、必要に応じて参照します。

AIが古い指示に従って作業することを防ぐためにも、コードと同様にドキュメントの整合性を維持することが重要です。

## 6. リファクタリングの優先順位を決める

すべてのコードを整理する必要はありません。

以下のような判断基準が考えられます。

| 状況 | 優先度 |
|---|---|
| 頻繁に変更される巨大クラス | 高 |
| 複数エージェントで変更が競合する箇所 | 高 |
| テストが困難な副作用の多い処理 | 高 |
| 繰り返し修正漏れが発生する重複コード | 高 |
| 処理の追跡を困難にする不要な抽象化 | 中〜高 |
| 古い命名規則が残っているコード | 影響次第 |
| 長期間変更されていない安定したコード | 低 |
| 見た目だけが気になるコード | 低 |

リファクタリングによる改善効果が大きい箇所から着手します。

## 7. AI向けのリファクタリング方針を定義する

AGENTS.mdなどに、リファクタリングの実行方針を記載する方法があります。

以下は方針の一例です。

```markdown
## Refactoring policy

- Prefer localized and behavior-preserving changes.
- Refactor when it reduces future modification costs.
- Avoid unnecessary abstractions.
- Keep dependencies and side effects explicit.
- Separate refactoring from behavior changes.
- Add characterization tests when necessary.
- Avoid unrelated repository-wide modifications.
- Run the required regression tests before integration.
```

特に、不具合修正と無関係な大規模リファクタリングを同時に実施しないことが重要です。

変更理由を分離することで、レビューや不具合発生時の原因調査も容易になります。

## 8. リファクタリングの効果を測定する

AIによる保守性の改善を評価するため、以下のような指標を計測することを考えています。

| 指標 | 計測方法の例 |
|---|---|
| 探索範囲 | AIが参照したファイル数 |
| トークン消費量 | モデルの利用量ログ |
| 作業時間 | Issue着手から検証完了まで |
| 修正反復回数 | 再修正・再レビューの回数 |
| マージ競合 | 統合時に発生した競合件数 |
| 回帰不具合 | テストやレビューで検出した問題 |

比較する場合は、モデルや実行環境、タスクの難易度なども可能な限り揃える必要があります。

コードの行数が減ったことだけを改善の根拠にするのではなく、実際の開発効率や品質への影響を評価したいところです。

## まとめ

AIがコードを保守する場合でも、リファクタリングは必要だと考えています。

しかし、すべてのコードを綺麗にすることが目的ではありません。

変更頻度が高く、AIの探索コストが大きく、テストや並列開発の妨げになっている箇所を優先して改善することが重要です。

逆に、安定していて変更頻度の低いコードについては、無理に手を加える必要はありません。

AI時代のリファクタリングでは、設計の美しさだけでなく、変更コスト、検証コスト、AIの利用量を意識するべきだと考えています。

## 関連記事

- [AIコーディングエージェントの過剰品質を抑制する ― 完了条件とレビュー基準の設計](https://qiita.com/items/50f03d6bf3c0c8aaaa5a)
- [.NETプロジェクトでCI・テストを段階化する ― Fast・Related・Fullの使い分け](https://qiita.com/items/ddfc65735cb063a4636e)
- [設計書だけでは守れないので、C#のアーキテクチャルールをコンパイル時にチェックするAnalyzerを作った](https://qiita.com/items/99d77cae0b08037aa44d)
