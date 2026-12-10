---
title: ".NETプロジェクトでCI・テストを段階化する ― Fast・Related・Fullの使い分け"
type: tech
topics: ["CSharp", "dotnet", "テスト", "xUnit", "CI"]
published: true
---

## はじめに

.NETの業務システム開発でAIコーディングエージェントを使っていると、小さな修正のたびに全体回帰を実行することが開発速度のボトルネックになります。

複数のエージェントが同時にビルドやテストを実行すれば、CPUやディスクI/O、共有データベースなどの競合も起こります。

今回は、実装中のフィードバックを短くしつつ、統合前の品質基準を維持するためのテスト段階化を紹介します。

## 検証の分類

以下はプロジェクトを横断して使える検証分類です。すべてのプロジェクトに同名のコマンドがあるという意味ではありません。

| 分類 | 目的 |
|---|---|
| Static | 静的検査・構造検証 |
| Build | コンパイル・ビルド検証 |
| Fast | 高速な基本テスト |
| Related | 変更箇所に関連するテスト |
| Integration | 結合テスト |
| Full | 全体回帰テスト |
| GuiTargeted | 対象画面のGUIテスト |
| GuiFull | 全GUIテスト |

実行制御と品質判定は別に定義します。

| 項目 | 位置づけ |
|---|---|
| Auto | 変更内容に応じた検証の自動選択 |
| All | 必要な全検証の一括実行 |
| Release | リリース可否を判断する品質ゲート |

実装中はFastとRelatedを優先し、変更内容によってIntegrationやGuiTargetedを追加します。統合前には必要なFullやGuiFullを実行します。

## xUnitで分類を付ける例

テストの分類をTraitで管理する方法があります。次は実装例であり、特定の業務システムのソースコードではありません。

```csharp
using Xunit;

public class CalculationTests
{
    [Fact]
    [Trait("Category", "Fast")]
    [Trait("Area", "Calculation")]
    public void Add_returns_expected_value()
    {
        Assert.Equal(3, 1 + 2);
    }
}
```

VSTestを使用する一般的なxUnitプロジェクトでは、次のようにフィルターを指定できます。

```bash
# Fast
dotnet test --filter "Category=Fast"

# Related: 計算処理に関連するテスト
dotnet test --filter "Area=Calculation"

# Integration
dotnet test --filter "Category=Integration"

# Full: 対象ソリューションの全テスト
dotnet test
```

実際のプロジェクトでは、対象ソリューション、構成、テストアダプター、実行環境に合わせて調整してください。GUIや実DBを使う検証は別プロジェクトや専用ランナーに分離する方法もあります。

## Autoモードで検証を選択する

変更ファイルのパスや依存関係を利用して、必要な検証を選択します。

| 変更内容 | 選択する検証の例 |
|---|---|
| 計算処理 | Fast・Related |
| データアクセス層 | Fast・Related・Integration |
| ViewModel・画面 | Fast・Related・GuiTargeted |
| 共通ライブラリ | Fullと影響範囲に応じた追加検証 |
| 影響範囲が不明 | Fullと必要な追加検証 |

これは選択ルールの例です。関連テストの対応表が古くなると必要な検証が漏れるため、不明な場合は広い範囲にフォールバックします。

フィルターに一致するテストが0件の場合も、無条件に成功扱いしない設計が必要です。

## CIの段階化と並列化

段階化は実行する範囲とタイミングの最適化で、並列化は独立した処理を同時に実行する最適化です。

GitHub Actionsでは、例えばBuildやFastを初期段階に配置し、その後で必要な検証を実行する構成が考えられます。

独立した検証は並列化できますが、同じデータベースやGUIセッションを共有する処理については、専用環境や排他制御が必要です。

PRの必須チェックでは、テスト選択結果と実際の実行結果を照合し、必要な検証が未実行なら成功扱いしないようにします。

## AGENTS.mdでAIエージェントに指示する

テストの実行ルールをAGENTS.mdなどに記載することで、AIエージェントが無条件に重い全体回帰を繰り返すことを抑制できます。

```markdown
## Test execution policy

- During implementation, prefer Fast and Related tests.
- Add Integration or GuiTargeted when relevant.
- Do not run Full after every minor change.
- Run required Full and GuiFull checks before integration.
- Escalate to broader tests when impact is uncertain.
- Do not treat unexecuted tests as passed.
- Avoid concurrent resource-intensive tests.
- Record the commit SHA and actual test results.
```

## 効果を測定する

改善前後では、少なくとも以下を分けて測定します。

- 小規模な変更から結果を得るまでの時間
- 全体回帰そのものの実行時間
- CI全体の経過時間
- 実行したテスト件数と検証範囲
- 同時実行時のリソース競合

例えば全体回帰の代わりにRelatedを実行して時間が短縮された場合、それは開発中のフィードバックの改善です。同じテストを高速化したわけではありません。

比較するコミット、環境、対象範囲を記録し、品質の低下と高速化を混同しないようにします。

## まとめ

テストを段階化することで、実装中は必要な範囲の検証に集中し、統合前には必要な品質ゲートを維持できます。

重要なのは、テストの分類、実行制御、並列化、品質判定を区別することです。

AI駆動開発では実装と修正の回数が増えるため、テストを実行する範囲とタイミングの設計も重要になってきます。

テストを減らすのではなく、必要なタイミングで必要なテストを実行することを目指しています。

## 関連記事

- [AI駆動開発で増えすぎたテストを棚卸しする ― .NET業務アプリの検証コストを見直す](https://qiita.com/items/9bd9cd742c89c926b6cd)

- [PowerShellでGUIテストを非同期キュー化してAIエージェントの待機時間を減らす](https://qiita.com/items/d7fc8c8d4fb92fcc68ee)
- [AIコーディングエージェントの過剰品質を抑制する ― 完了条件とレビュー基準の設計](https://qiita.com/items/50f03d6bf3c0c8aaaa5a)
- [AIコーディングエージェントのためのリファクタリング ― 何を直し、何を直さないべきか](https://qiita.com/items/1b07d1c67a09d8e5a55d)
