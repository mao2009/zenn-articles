---
title: "AIに「出来ない」を実装する ― プロンプトに頼らないコーディング制約"
emoji: "🔒"
type: "tech"
topics: ["ai", "csharp", "roslyn", "architecture", "oss"]
published: true
---

AIにコードを書かせる機会が増えました。私もOSS開発でAIを活用しています。

その中で気になっているのは、**AIにルールを守るよう「教える」ことと、ルールを破ったコードを「通さない」ことは違う**という点です。

例えばAIに次のような指示を与えたとします。

- Domain層からInfrastructure層を直接参照しない
- 純粋であるべき処理に副作用を混ぜない
- 許可されていない依存関係を追加しない
- 既存のアーキテクチャを維持する

`AGENTS.md`やプロンプトに書くことは有用です。しかし、AIはいつでも完全に守ってくれるわけではありません。

## プロンプトは制約ではない

例えば、Domain層に次のコードが生成されたとします。

```csharp
namespace MyApp.Domain;

public class OrderService
{
    private readonly Infrastructure.OrderRepository _repository;
}
```

参照先の型が存在すれば、C#コンパイラはアーキテクチャ上の違反を通常は判断しません。実装として動くことと、設計として許されることは別です。

レビューだけに頼ると、忙しいときや変更が大量にあるときに見落とす可能性があります。人間が書いてもAIが書いても、それは同じです。

## 「守れ」と言うのではなく、検証する

私が目指すのは次のような構成です。

```text
AI / 開発者がコードを変更
           |
           v
   Compiler + Analyzer
           |
      ルール違反？
       /      \
     No        Yes
     |          |
   採用候補   診断エラー
                |
                v
             コード修正
```

AI自身が「自分はルールを守った」と判断するのではありません。プロジェクトが独立した検証方法を持ちます。

C#ならRoslyn Analyzerを利用して、依存関係や特定のコードパターンを診断できます。診断をエラーとして扱えば、違反したままのビルドを失敗させられます。

## 3つのOSSに共通する考え方

### ArchitectureAnalyzer ― アーキテクチャをコンパイル可能な契約にする

[ArchitectureAnalyzer](https://github.com/mao2009/ArchitectureAnalyzer) は、JSONで宣言したアーキテクチャ契約をRoslyn Analyzerで検証するOSSです。

レイヤー間の依存関係、禁止API、依存グラフなどの制約をチェックできます。

設計書に「Domain層から外側の層へ依存してはいけない」と書くだけでは、コードと設計書が徐々に離れていくことがあります。ルールを機械的な診断にすることで、そのズレを検出しやすくします。

### PureSharp ― コードの性質を検証する

[PureSharp](https://github.com/mao2009/PureSharp) は、C#に関数型プログラミングに関連する制約を導入するOSSです。

```csharp
[PureMethod]
public static int Add(int a, int b) => a + b;
```

`[PureMethod]`を付けたメソッドについて、サポートする範囲の副作用を診断します。また、アンダースコアで始まるローカル変数の再代入禁止や、FluentIfの終了条件なども扱います。

```csharp
var _value = Calculate();
// _value = 100; // 再代入を診断
```

ただし、あらゆるC#コードの純粋性を形式的に証明するものではありません。検査対象を定義したうえで、その契約を検証する道具です。

### PolicySharp ― 明示的に許可したことだけを通す

[PolicySharp](https://github.com/mao2009/PolicySharp) は、許可リストを中心としたポリシーエンジンです。

禁止リスト方式は、禁止事項として列挙されていない新しいAPIや依存関係を見逃す可能性があります。そこで、未定義・曖昧なアクセスも拒否する「default-deny」を基本にします。

```text
明示的に許可 → ALLOW
明示的に禁止 → DENY
未定義・曖昧 → DENY
```

たとえば、Domain層が利用できる名前空間を宣言します。

```json
{
  "version": 1,
  "mode": "default-deny",
  "scopes": [
    {
      "id": "domain",
      "match": { "namespace": "MyApp.Domain.**" },
      "allow": {
        "namespaces": [
          "System",
          "MyApp.Domain.**"
        ]
      }
    }
  ]
}
```

ここで示したのはポリシーの考え方を表す例です。実際の適用範囲は各バージョンの実装とドキュメントに従います。

## AIがルールを書き換えたら？

実は、Analyzerを導入するだけでは不十分です。

```text
AIが禁止APIを使う
       ↓
Analyzerがエラー
       ↓
AIがポリシー設定を緩める
       ↓
ビルド成功
```

これでは意味がありません。

制約を守って実装する権限と、**制約そのものを変更する権限**は分離する必要があります。ポリシーファイル、プロジェクト設定、Analyzer参照の変更は、別の承認やCI検証の対象にするべきです。

また、Analyzer自体に検出限界があります。ビルドやCIを通さない変更を防げるわけでもありません。「絶対に不可能にする」というより、**制約を無視した変更を通常の開発フローで通りにくくする**考え方です。

## AIの自由度と、変更を受け入れる条件は分ける

AIには自由に解決方法を考えてほしい。一方で、プロジェクトが維持してきた設計まで自由に変更してよいとは思いません。

AIに自由にコードを提案させることと、それを受け入れることは別です。

許可された範囲であれば、どのように実装してもよい。許可範囲を変える必要があるなら、それを設計上の意思決定として扱う。

私はこの切り分けが、AIを使った継続的なソフトウェア開発には重要だと考えています。

## おわりに

プロンプトは意図を伝えるものです。Analyzerは検証可能なルールへの違反を検出します。CIと承認フローは、その検証を飛ばしたり、制約を勝手に弱めたりしないために使います。

**AIに「出来ない」を覚えさせるのではなく、開発環境に「出来ない」を実装する。**

そのための試みとして、ArchitectureAnalyzer、PureSharp、PolicySharpを開発しています。

## 関連記事

- [設計書だけでは守れないので、C#のアーキテクチャルールをコンパイル時にチェックするAnalyzerを作った](https://zenn.dev/loach/articles/architecture-analyzer)
- [AI駆動開発時代の過剰品質 ― AIに「十分なところで止める」ことを教える](https://zenn.dev/loach/articles/ai-development-when-to-stop)
- [AI駆動開発時代のCI・テスト設計 ― 全テストを毎回実行することをやめる](https://zenn.dev/loach/articles/ai-ci-staged-testing)
