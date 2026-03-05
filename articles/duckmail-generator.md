---
title: "DuckDuckGo Email Protectionで「自分から新規メール」を送るための宛先作成を自動化してみた"
emoji: "✨"
type: "tech" # tech: 技術記事 / idea: アイデア
topics: ["duckduckgo", "javascript", "privacy", "webtool"]
published: true
---

@[card](https://mao2009.github.io/Duckmail-Generator/)

## はじめに

皆さんは、DuckDuckGoが提供している無料のメール保護サービス「**Email Protection**（`@duck.com`）」を使っていますか？

@[card](https://duckduckgo.com/email/)

自分の本当のメールアドレスを隠したまま、トラッカーを除去して転送してくれる非常に強力なプライバシーツールです。

しかし、このサービスを使いこなそうとすると直面する「**あるある**」な悩みがあります。それは、**「自分から新しくメールを送りたいとき、宛先アドレスの作成がとにかく面倒」** という問題です。

今回は、そんな宛先作成の手間を解消するために作成したツール「**Duckmail-Generator**」を紹介します。

## 設定のゴール

- 送信先アドレスと自分のDuckアドレスから、**正しいフォーマットの転送用アドレス**を自動生成する
- 手動での文字列置換（`@` を `_at_` に変えるなど）によるミスをゼロにする
- ブラウザ上で完結し、プライバシーを完全に守った状態で宛先を準備する

※本ツールは**宛先アドレスを生成する補助ツール**であり、メールの送信自体を自動化するものではありません。生成したアドレスを使って、普段お使いのメーラーから送信する必要があります。

## Duckmail-Generatorの仕組み

DuckDuckGoの仕様では、自分から新規でメールを送る（またはスレッドを開始する）場合、宛先を以下のような特殊な形式にする必要があります。

`送信先ユーザー名_at_ドメイン名_自分のDuckユーザー名@duck.com`

例えば、`target@example.com` に `user@duck.com` から送りたい場合は、宛先を `target_at_example.com_user@duck.com` に書き換える必要があります。

### なぜこのツールが必要なのか（盲点）

DuckDuckGoのシステムは、**「受信したメールにそのまま返信する場合」**は自動的に匿名化された経路で返信を行ってくれます。しかし、自分から新規でメールを送る場合には、この複雑なフォーマットを手動で作らなければなりません。

特に長いアドレスや複雑なドメインの場合、手動での書き換え（`@` を `_at_` にする等）はミスが起きやすく、せっかくの匿名機能が正しく動作しない原因にもなります。

「Duckmail-Generator」は、この変換作業のみに特化したツールです。

### 実装のポイント（Vanilla JS + Jest）

このツールは、外部ライブラリに依存しない純粋なJavaScript（Vanilla JS）で実装されています。

generator.js
```javascript
export const generateDuckAddress = (recipientEmail, userDuckAddress) => {
    if (!recipientEmail || !userDuckAddress) return '';

    const [recipientUser, recipientDomain] = recipientEmail.split('@');
    const [userDuckName] = userDuckAddress.split('@');

    return `${recipientUser}_at_${recipientDomain}_${userDuckName}@duck.com`;
};
```

**重要**なのは、ロジックをDOM操作から切り離している点です。これにより、Jestを用いたユニットテストが容易になり、変換ロジックの正確性を担保しています。

## 使い方

使い方は非常にシンプルです。

1.  **Recipient Email**: 送り先のメールアドレスを入力
2.  **Your Duck Address**: 自分の `@duck.com` アドレスを入力
3.  **Generate**: ボタンを押すと、転送用アドレスが生成されます
4.  **送信**: 生成されたアドレスをコピーし、お使いのメーラーの宛先に貼り付けて送信します。

## 終わりに

DuckDuckGo Email Protectionは素晴らしいサービスですが、新規送信時の宛先作成が少し高いハードルでした。このツールを使うことで、ミスなくスムーズに「匿名での新規メール送信」の準備ができるようになるはずです。

オープンソースで公開していますので、ソースコードに興味がある方はぜひ覗いてみてください。

@[card](https://github.com/mao2009/Duckmail-Generator)

この記事が皆さんのプライバシー保護と快適なメールライフのお役に立てれば幸いです。
最後まで読んでいただきありがとうございました。
