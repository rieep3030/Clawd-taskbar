# インストーラーの作り方と使い方

## ビルド（開発する PC で1回だけ）

1. 次の2つを入れておきます。
   - Python 3.10 以降
   - Inno Setup 6（https://jrsoftware.org/isinfo.php ）
2. このフォルダで `build.bat` を実行します。
3. `output\ClawdTaskbar-Setup-0.2.0.exe` ができます。

`build.bat` は、PyInstaller（https://pyinstaller.org/ ）で `pet.py` と `clawd_hook.py` を exe にしたあと、Inno Setup の `ISCC.exe` で `installer.iss` からインストーラーを作ります。

## インストールで行うこと

| 項目 | 内容 |
|---|---|
| インストール先 | `%LOCALAPPDATA%\Programs\ClawdTaskbar`（ユーザー単位なので管理者権限は不要） |
| スタートメニュー | 「Clawd Taskbar」を登録 |
| 自動実行（選択式・既定でオン） | スタートアップフォルダにショートカットを作成 |
| hooks 登録（選択式・既定でオン） | `%USERPROFILE%\.claude\settings.json` に5件追記（`CLAUDE_CONFIG_DIR` があればその下）。追記の前に `settings.json.clawd-backup-日時` を作成 |

## アンインストール

「設定 ＞ アプリ ＞ インストールされているアプリ」から「Clawd Taskbar」をアンインストールします。

1. 起動中のマスコットを終了します。
2. settings.json から、`clawd_hook` を含む hooks だけを取り除きます。ほかの設定や hooks は変更しません。取り除く前にもバックアップを作ります。
3. 本体、スタートメニュー、自動実行のショートカットを削除します。
4. `%USERPROFILE%\.claude_pet`（状態ファイルとログ）を削除します。

`settings.json.clawd-backup-*` は、元の設定を戻せるように削除せずに残します。

## 表示・非表示

- タスクトレイのアイコンを左クリックすると、表示と非表示が切り替わります。右クリックするとメニューが出ます（表示する／一時停止／終了）。
- マスコットを右クリックし「隠す」を選ぶと非表示になります。戻すときはタスクトレイから操作します。
- 同じモニターで全画面のアプリが前面にあるあいだは、自動で隠れます。

## 未確認の点

- Windows 実機でのビルド、インストール、アンインストール（作成はクラウド上の Linux で行いました。Python の部分は Linux 上でテスト済みです）
- hooks の command（`"C:/.../clawd_hook.exe" working` という形式）が Windows の Claude Code から実行されるか
- タスクバーを自動的に隠す設定にしている場合、最大化したウィンドウでも全画面と判定されて隠れる可能性
- hooks 登録の結果は `%USERPROFILE%\.claude_pet\install.log` に記録されます。settings.json が JSON として読めない場合は、何も変更せずに中止します。
