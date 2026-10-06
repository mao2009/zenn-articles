---
title: "WSL2のext4.vhdxを縮小してCドライブの空き容量を取り戻す"
emoji: "💾"
type: "tech"
topics: ["WSL", "Windows", "Linux", "PowerShell"]
published: true
---

WSL2を長く使っていると、いつの間にかWindows側のCドライブを大量に消費していることがあります。

今回、WSL上でWineなどのビルドを繰り返していたところ、Windows側のストレージがほぼいっぱいになりました。

不要になったビルドディレクトリを削除すると、WSL側では空き容量が増えました。しかし、Windows側のCドライブの空き容量はほとんど増えませんでした。

原因は、WSL2がLinuxファイルシステムを保存している仮想ディスク `ext4.vhdx` です。

この記事では、WSL2の不要なファイルを削除したあと、`ext4.vhdx` を縮小してWindows側のストレージを取り戻す方法を紹介します。

## 今回の結果

今回の環境では、作業前のCドライブの空き容量は約 **14.6GB** でした。

WSL内の不要なファイルを削除し、`ext4.vhdx` を最適化したところ、

```text
14.6GB
↓
54.4GB
```

まで増えました。

差分は約 **39.8GB** です。

WSL内でファイルを削除しただけではWindows側へ戻らなかった領域を、VHDXの縮小によって回収できました。

## WSL2のストレージの仕組み

WSL2では、LinuxのファイルシステムがWindows上の仮想ハードディスクに保存されています。

代表的なのが次のファイルです。

```text
ext4.vhdx
```

WSL2から見ると通常のLinuxファイルシステムですが、Windows側では1つのVHDXファイルとして存在しています。

VHDXは必要に応じて拡張されますが、Linux側でファイルを削除したからといって、Windows上のVHDXファイルが同じ分だけ自動的に小さくなるとは限りません。

そのため、

```text
WSL内では空き容量が増えている
```

のに、

```text
Windows側のCドライブは空かない
```

という状態が発生します。

## まずWSL側の使用量を確認する

WSL側のディスク使用量を確認します。

```bash
df -h /
```

例えば、次のように表示されます。

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G  180G  776G  19% /
```

ここで表示される `Size` は、Windows側で実際にその容量を消費しているという意味ではありません。

どこが容量を消費しているか調べる場合は、例えば次のように確認できます。

```bash
du -h --max-depth=1 ~ | sort -h
```

ルート以下を確認する場合は次のようにします。

```bash
sudo du -xhd1 / | sort -h
```

## 不要なファイルを削除する

最適化する前に、WSL内の不要なファイルを削除します。

開発環境では、次のようなものが大きくなりやすいです。

- 古いbuildディレクトリ
- 不要になったclone
- Dockerイメージ
- Dockerコンテナ
- Docker volume
- パッケージキャッシュ
- 一時ファイル

APTのキャッシュなら、次のように削除できます。

```bash
sudo apt clean
```

Dockerを使っている場合は、

```bash
docker system df
```

で使用量を確認できます。

不要なDockerデータを削除する場合は、

```bash
docker system prune
```

も使えます。

ただし、必要なイメージやコンテナを削除しないよう注意してください。

## ext4.vhdxのパスを調べる

次に、縮小対象となる `ext4.vhdx` の場所を調べます。

まず、インストールされているWSLディストリビューションを確認します。

```powershell
wsl --list --verbose
```

例えば、

```text
  NAME      STATE           VERSION
* Ubuntu    Running         2
```

と表示された場合、ディストリビューション名は `Ubuntu` です。

その名前を使って、PowerShellで次を実行します。

```powershell
(Get-ChildItem -Path HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss |
    Where-Object { $_.GetValue("DistributionName") -eq "Ubuntu" }
).GetValue("BasePath") + "\ext4.vhdx"
```

環境によっては、例えば次のようなパスが表示されます。

```text
C:\Users\User\AppData\Local\wsl\{GUID}\ext4.vhdx
```

Microsoft Store経由でインストールしたディストリビューションなどでは、`AppData\Local\Packages` 以下に存在する場合もあります。

複数のディストリビューションを使用している場合は、対象となるディストリビューション名を間違えないようにしてください。

Debianなら、例えば次のようになります。

```powershell
(Get-ChildItem -Path HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss |
    Where-Object { $_.GetValue("DistributionName") -eq "Debian" }
).GetValue("BasePath") + "\ext4.vhdx"
```

## Windows側のVHDXサイズを確認する

パスが分かったら、PowerShellから実サイズを確認できます。

```powershell
Get-Item "C:\path\to\ext4.vhdx" |
    Select-Object FullName, Length
```

GB単位で確認する場合は、次のようにすると分かりやすいです。

```powershell
Get-Item "C:\path\to\ext4.vhdx" |
    Select-Object FullName,
        @{Name="SizeGB";Expression={[math]::Round($_.Length / 1GB, 2)}}
```

## Cドライブの空き容量を記録しておく

最適化前後を比較するため、Windows側の空き容量も確認しておきます。

```powershell
Get-PSDrive C
```

今回の環境では、最適化前は約 **14.6GB** でした。

## WSLを完全に停止する

VHDXを操作する前にWSLを停止します。

```powershell
wsl --shutdown
```

WSL上でエディタやターミナル、Dockerなどを使用している場合は、必要な作業を保存してから実行してください。

VHDXを直接操作するので、重要な環境で作業する場合は事前にバックアップを取っておくと安全です。

## diskpartでext4.vhdxを縮小する

管理者権限でPowerShellまたはWindows Terminalを起動し、次を実行します。

```powershell
diskpart
```

続いて、先ほど調べたVHDXを選択します。

```text
select vdisk file="C:\path\to\ext4.vhdx"
```

VHDXを読み取り専用でアタッチします。

```text
attach vdisk readonly
```

そして、次を実行します。

```text
compact vdisk
```

完了したら切り離します。

```text
detach vdisk
```

最後に `diskpart` を終了します。

```text
exit
```

まとめると、次の流れです。

```text
select vdisk file="C:\path\to\ext4.vhdx"
attach vdisk readonly
compact vdisk
detach vdisk
exit
```

`compact vdisk` は、動的拡張VHD/VHDXの物理ファイルサイズを削減するためのコマンドです。

## 最適化後の空き容量を確認する

最適化後、再度Cドライブの空き容量を確認します。

```powershell
Get-PSDrive C
```

今回の環境では、

```text
最適化前: 14.6GB
最適化後: 54.4GB
```

となりました。

約 **39.8GB** の空き容量を取り戻すことができました。

VHDX自体のサイズも、次のコマンドで前後比較できます。

```powershell
Get-Item "C:\path\to\ext4.vhdx" |
    Select-Object FullName,
        @{Name="SizeGB";Expression={[math]::Round($_.Length / 1GB, 2)}}
```

## Hyper-VのOptimize-VHDを使う方法

Hyper-VのPowerShellモジュールが利用できる環境では、`Optimize-VHD` を使用する方法もあります。

```powershell
Optimize-VHD -Path "C:\path\to\ext4.vhdx" -Mode Full
```

ただし、Hyper-V PowerShellモジュールが必要になるため、すべてのWSL環境でそのまま利用できるとは限りません。

そのため、この記事では `diskpart` の `compact vdisk` を使用しています。

## sparseVhdについて

WSLには、VHDをsparseとして扱うための設定もあります。

Windowsのユーザーディレクトリにある `.wslconfig` へ、次のような設定を追加できます。

```ini
[experimental]
sparseVhd=true
```

変更後は、

```powershell
wsl --shutdown
```

してからWSLを再起動します。

ただし、`sparseVhd=true` を設定しただけで、すでに巨大化している既存の `ext4.vhdx` がその場で小さくなるわけではありません。

すでに肥大化しているVHDXでは、今回のように別途縮小処理が必要になる場合があります。

## 「1TB使っている」とは限らない

WSL2で、

```bash
df -h
```

を実行すると、

```text
/dev/sdd  1007G
```

のように表示されることがあります。

これは1TBの物理ディスクがWSL専用に存在している、あるいはCドライブを1TB消費している、という意味ではありません。

WSL2から見えている仮想ディスクの論理的なサイズです。

実際にWindows側で消費している容量は、`ext4.vhdx` の実ファイルサイズを確認する必要があります。

## まとめ

WSL2でファイルを大量に削除してもWindows側の容量が戻らない場合、次のような状態になっている可能性があります。

```text
WSL内でファイル削除
        ↓
Linux側では空き容量になる
        ↓
ext4.vhdxの物理サイズは大きいまま
        ↓
Windows側の空き容量が増えない
```

その場合は、

```text
不要ファイルを削除
↓
ext4.vhdxのパスを取得
↓
最適化前の容量を記録
↓
wsl --shutdown
↓
diskpartでcompact vdisk
↓
最適化後の容量を確認
```

という流れで整理できます。

今回の環境では、Cドライブの空き容量が、

```text
14.6GB → 54.4GB
```

となり、約 **39.8GB** を取り戻せました。

特にWSL上でWineやLinuxカーネル、LLVMなどの大きなプロジェクトを頻繁にビルドしている場合、ビルドディレクトリだけで数十GB以上になることがあります。

「ファイルを消したはずなのにCドライブが空かない」という場合は、WSL内の `df` だけでなく、Windows側の `ext4.vhdx` のサイズも確認してみると原因を見つけやすくなります。

## 参考

- [WSL のディスク領域を管理する方法 - Microsoft Learn](https://learn.microsoft.com/windows/wsl/disk-space)
- [compact vdisk - Microsoft Learn](https://learn.microsoft.com/windows-server/administration/windows-commands/compact-vdisk)
- [WSL での詳細設定の構成 - Microsoft Learn](https://learn.microsoft.com/windows/wsl/wsl-config)
