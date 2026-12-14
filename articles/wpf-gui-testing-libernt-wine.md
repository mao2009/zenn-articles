---
title: "WPFのGUIテストをLiberNTとWineで代替しようとして失敗した話"
emoji: "🧪"
type: "tech"
topics: ["wpf","dotnet","wine","テスト","ai"]
published: true
---

**結論：** WPFアプリの起動成功とGUIテストの成功は別です。今回はWindowsでのGUI検証を維持し、不要なテスト実行を減らす方針に切り替えました。

## 背景
.NET 10 / WPF の業務アプリを複数のAIエージェントで開発すると、GUIテスト用のWindows環境が共有資源になります。そこで、軽量なWindows互換環境とLinux上のWineを代替候補として検討しました。

LiberNTはQEMU上で軽量なWindows互換環境として検証した候補で、WineはLinux上でWindowsアプリを動かすための互換レイヤーです。Codeer.Friendlyは.NETのGUI操作を自動化するライブラリです。

## 検証結果
今回の検証メモを整理すると、次のようになります。個々のビルド番号や再現ログはここでは公開していないため、一般的な互換性一覧ではありません。

| 項目 | LiberNT | Wine 10 | Wine 11 |
|---|---|---|---|
| .NET 10 Console | 起動失敗 | 起動成功 | 起動成功 |
| WPF | 未検証 | 起動成功 | 起動失敗 |
| Codeer.Friendly | 未検証 | 通信失敗 | 未検証 |

## LiberNT
QEMU上でネイティブWin32アプリは起動できましたが、自己完結型.NETアプリの起動で問題が発生しました。検証メモには 0x8007007F と KERNEL32 の CopyContext に関する調査が残っています。自己完結型配布でもOSのAPIへの依存はなくなりません。なお、これだけでLiberNTの全バージョンが.NET非対応だとは断定できません。

## Linux + Wine
Ubuntu / WSL2、Xvfb、Openboxを用いた検証では、Wine 10でWPFアプリの起動まで進みました。しかしCodeer.Friendlyによる操作は Communication with the application failed で失敗しました。Wine 11ではWPF起動時に UriFormatException が観測されました。例外の根本原因やバージョン間の差の詳細は未確定です。

## 起動成功とGUIテスト成功は別
必要なのは画面の表示だけではありません。対象プロセスへの接続、プロセス間通信、ウィンドウ操作、フォーカス、入力、終了処理まで安定して動く必要があります。代替環境の不具合と製品の不具合を区別できなければ、回帰テストの信頼性も下がります。

## 方針転換
今回は代替環境の採用を見送り、Windows環境を維持することにしました。通常開発ではGUIテストを原則オプションとし、GUI固有の高リスク変更には対象テストを要求します。定期回帰や正式リリース前にはGUI検証を実施し、未実施の結果を成功扱いしません。

例えば、業務ロジックの変更はまず非GUIテストで確認し、フォーカスや入力操作の変更には対象GUIテストを実施します。これはテスト選択の例であり、削減効果の実測ではありません。

環境の軽量化だけではなく、テストの必要性と実行頻度を見直すことも重要です。削減効果の定量評価は今後の課題です。

## 関連記事
- [CI・テストの段階化](https://zenn.dev/loach/articles/ai-ci-staged-testing)
- [GUIテストの非同期キュー化](https://zenn.dev/loach/articles/ai-gui-test-async-queue)
- [AI開発の終了条件](https://zenn.dev/loach/articles/ai-development-when-to-stop)
