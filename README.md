# Clawd Taskbar — タスクバーの上を歩くマスコット

[English](README.en.md)

Windows 11 / Python + PySide6。キャラクターは自作のドット絵です（公式の画像は使っていません）。

> **注記**：本プロジェクトは、Anthropic の Claude Code のマスコット「Clawd」を題材にした非公式の二次創作です。Anthropic による公式のものではありません。商業利用は一切していません。

## ファイル

| ファイル | 役割 |
|---|---|
| `pet.py` | 本体。透過・枠なし・常に最前面のウィンドウで、タスクバーの上に表示する |
| `sprites.py` | ドット絵の定義（16×12ドット、部品の組み合わせ） |
| `taskbar_win.py` | タスクバーの実際の位置を調べる（Windows のみ。「タスクバーを自動的に隠す」設定への対応） |
| `hook.py` | Python 版用。Claude Code の hooks から呼ぶスクリプト。状態ファイルを更新する |
| `clawd_hook.py` | インストーラー版用。状態ファイルの更新と、Claude Code の `settings.json` への hooks の登録・削除を行う |
| `hooks_settings_example.json` | hooks の設定例（Python 版で手動登録する場合） |
| `diag_taskbar.py` | 調査用。タスクバーと全画面判定の状態を表示する |
| `build.bat` / `installer.iss` | インストーラー版（exe）のビルド |
| `icon.ico` | アイコン |

## 起動

```
pip install PySide6
python pet.py
```

コンソールを出さずに起動したい場合は `pythonw pet.py` を使ってください。

**注意**：`python pet.py` で起動すると、起動した cmd を閉じたときにマスコットも終了します。cmd を閉じたい場合は、次のように `pythonw` で起動してください。

```
start "" pythonw pet.py
```

インストーラー版（exe）の作り方は [INSTALL.md](INSTALL.md) を参照してください。

## 動き

| 状態 | 見た目 |
|---|---|
| 待機 | 上下に揺れる・ときどきまばたき |
| 歩行 | タスクバーの上を左右に歩く。画面の端で折り返す |
| 睡眠 | 90秒間操作がないと座って「zzz」 |
| クリック | 「!」を出して跳ねる |
| ドラッグ | 腕を上げてぶら下がる。離すとタスクバーまで落下する |
| Claude Code 処理中 | 「...」を出して足踏みする |
| Claude Code 入力待ち | 「?」を出して手を振る |
| Claude Code 完了 | 「OK!」を出して跳ねる（約4秒） |

右クリックメニューでは、一時停止・大きさ（小／中／大／特大）・常に最前面・隠す・Claude状態のリセット・終了を選べます。

地面は、Qt の `QScreen.availableGeometry()`（タスクバーを除いた作業領域）の下端です。「タスクバーを自動的に隠す」設定では作業領域にタスクバーが含まれないため、実際に見えているタスクバーの上端も調べ、高い方を地面にします（タスクバーが出るとその上に乗り、引っ込むと落ちます）。

## Claude Code との連動

**インストーラー版**：インストール時に「Claude Code の hooks に登録する」を選ぶと、自動で登録されます（アンインストール時に自動で取り除かれます）。インストール後は Claude Code を起動し直してください。詳しくは [INSTALL.md](INSTALL.md) を参照してください。

**Python 版（手動で登録する場合）**：

1. このフォルダを任意の場所に置きます（例：`C:/tools/claude_pet`）。
2. `hooks_settings_example.json` の `hooks` の部分を Claude Code の設定ファイルに追記します。パスは実際の配置場所に合わせて書き換えてください。
3. `pet.py` を起動した状態で Claude Code を使います。

状態ファイルは `%USERPROFILE%\.claude_pet\state.json` です。場所は環境変数 `CLAUDE_PET_STATE` で変更できます。

### 根拠（Claude Code 公式ドキュメント https://code.claude.com/docs/en/hooks より引用）

- 使用しているイベント：
  - `UserPromptSubmit`："When a prompt is submitted, before Claude processes it."
  - `PreToolUse`："Before a tool call executes."
  - `Notification`："When Claude Code sends a notification"
  - `Stop`："When Claude finishes responding"
  - `SessionEnd`："When a session terminates"
- `hook.py` が標準出力に何も出さない理由："`UserPromptSubmit` ... Claude Code adds plain-text stdout as context that Claude can see and act on."
- `matcher` を省略している理由："`"*"`, `""`, or omitted | Match all"

### 未確認の点

- Windows で hooks の `command` を実行するシェルの種類と、パスの書き方（`/` と `\` のどちらが通るか）。うまく動かない場合は、まずコマンドプロンプトで `python C:/tools/claude_pet/hook.py working` を実行し、状態ファイルが更新されるか確認してください。

## ライセンス

[PolyForm Noncommercial License 1.0.0](LICENSE.md)。非商用の目的に限り、利用・改変・再配布ができます。条件の詳細は本文を参照してください。

Required Notice: Copyright 2026 rieep3030 (https://github.com/rieep3030/Clawd-taskbar)

## 制作について

このプログラムは、Claude Code を使ったバイブコーディングで作成しました。
