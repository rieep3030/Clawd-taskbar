# インストーラーの作り方と使い方

[English](INSTALL.en.md)

## ビルド（開発する PC で1回だけ）

1. 次の2つを入れておきます。
   - Python 3.10 以降
   - Inno Setup 6 または 7（https://jrsoftware.org/isinfo.php ）
2. このフォルダで `build.bat` を実行します。
3. `output\ClawdTaskbar-Setup-1.1.1.exe` ができます。

`build.bat` は `ISCC.exe` を次の場所から探します。ほかの場所に入れた場合は `build.bat` のパスを書き換えるか、`"ISCC.exe のパス" installer.iss` をこのフォルダで直接実行してください。

- `%ProgramFiles(x86)%\Inno Setup 6\` と `%LOCALAPPDATA%\Programs\Inno Setup 6\`
- `%LOCALAPPDATA%\Programs\Inno Setup 7\` と `%ProgramFiles(x86)%\Inno Setup 7\`

Inno Setup 7.1.1 でのコンパイル時に `Non-commercial use only` と表示されました。業務で使う場合はライセンス条件を確認してください。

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
4. `%USERPROFILE%\.claude_pet` の中の、Clawd が作ったファイル（`state.json`・`state.tmp`・`install.log`）だけを削除します。フォルダは空になった場合だけ削除し、ほかのファイルがあれば残します（1.1.1 以降）。

`settings.json.clawd-backup-*` は、元の設定を戻せるように削除せずに残します。

## Claude Code との連動

- インストール後は、Claude Code（ターミナル版・デスクトップアプリとも）を起動し直してください。インストール前から開いていたセッションでは連動しないことがありました。
- 確認できた環境：ターミナル版 Claude Code、デスクトップアプリの Code タブ（ローカル）。
- クラウドで動くセッションは手元の `settings.json` を読まないため連動しません（公式ドキュメント https://code.claude.com/docs/en/hooks ："Cloud sessions don't read your local `~/.claude/settings.json`."）。
- 通常のチャットと Cowork で連動するかは未確認です。

## 表示・非表示

- タスクトレイのアイコンを左クリックすると、表示と非表示が切り替わります。右クリックするとメニューが出ます（表示する／一時停止／終了）。
- マスコットを右クリックし「隠す」を選ぶと非表示になります。戻すときはタスクトレイから操作します。
- 同じモニターで全画面のアプリが前面にあるあいだは、自動で隠れます。

## うまく動かないとき

- hooks 登録の結果は `%USERPROFILE%\.claude_pet\install.log` に英語で記録されます（ユーザー名などパスに日本語が含まれる場合、cmd の `type` ではその部分が文字化けします。その場合はメモ帳で開いてください）。
- settings.json が JSON として読めない場合、hooks 登録は何も変更せずに中止します。

## 確認状況（Windows 11 実機）

確認済み：Python 版の起動、exe とインストーラーのビルド（Inno Setup 7.1.1）、スタートメニューからの起動、サインイン時の自動起動、ターミナル版とデスクトップアプリ（Code タブ・ローカル）での連動、アンインストール、タスクバーを自動的に隠す設定での表示（最大化したウィンドウでは隠れない・タスクバーの出入りに合わせて上下する・フルスクリーンのゲームでは隠れる。Python 版で確認）、`build.bat` の通しでの実行（Inno Setup 7 を既定の `%LOCALAPPDATA%\Programs\Inno Setup 7\` に入れた場合）、1.1.0 から 1.1.1 への上書きインストール後のアンインストール（`.claude_pet` の中の Clawd が作ったファイルだけが消え、ほかのファイルとフォルダは残る）。

未確認：
- Git Bash がない環境（hooks が PowerShell で実行される場合）での連動
