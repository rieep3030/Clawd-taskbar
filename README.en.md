# Clawd Taskbar — a mascot that walks on your taskbar

[日本語](README.md)

Windows 11 / Python + PySide6. The character is original pixel art (no official images are used).

> **Note**: This is an unofficial fan work based on "Clawd", the mascot of Anthropic's Claude Code. It is not an official Anthropic product. It is not used for any commercial purpose.

The app's menus and the installer are in Japanese. English translations of the menu items are given below.

## Files

| File | Purpose |
|---|---|
| `pet.py` | Main program. Shows a transparent, frameless, always-on-top window on top of the taskbar |
| `sprites.py` | Pixel art definitions (16×12 dots, built from parts) |
| `taskbar_win.py` | Finds the actual position of the taskbar (Windows only; supports the "Automatically hide the taskbar" setting) |
| `hook.py` | For the Python version. Called from Claude Code hooks; updates the state file |
| `clawd_hook.py` | For the installer version. Updates the state file, and registers/removes the hooks in Claude Code's `settings.json` |
| `hooks_settings_example.json` | Example hooks settings (for registering manually with the Python version) |
| `diag_taskbar.py` | For troubleshooting. Prints the taskbar and fullscreen-detection state |
| `build.bat` / `installer.iss` | Build the installer version (exe) |
| `icon.ico` | Icon |

## Running

```
pip install PySide6
python pet.py
```

To start without a console window, use `pythonw pet.py`.

**Note**: If you start it with `python pet.py`, the mascot exits when you close that cmd window. To be able to close cmd, start it with `pythonw` like this:

```
start "" pythonw pet.py
```

To build the installer version (exe), see [INSTALL.en.md](INSTALL.en.md).

## Behavior

| State | Looks |
|---|---|
| Idle | Bobs up and down, blinks now and then |
| Walking | Walks left and right on the taskbar, turning around at the screen edges |
| Sleeping | Sits down with "zzz" after 90 seconds without interaction |
| Click | Shows "!" and jumps |
| Drag | Hangs with arms raised; falls back to the taskbar when released |
| Claude Code working | Shows "..." and steps in place |
| Claude Code waiting for input | Shows "?" and waves |
| Claude Code done | Shows "OK!" and jumps (about 4 seconds) |

The right-click menu offers: 一時停止（歩かない） (Pause, stop walking), 大きさ (Size: 小/中/大/特大 = small/medium/large/extra large), 常に最前面 (Always on top), 隠す（タスクトレイから戻せます） (Hide; restore from the system tray), Claude状態をリセット (Reset Claude state), and 終了 (Quit).

The ground is the bottom edge of Qt's `QScreen.availableGeometry()` (the work area, which excludes the taskbar). With the "Automatically hide the taskbar" setting, the work area does not exclude the taskbar, so the app also checks the top edge of the taskbar that is actually visible and uses whichever is higher (the mascot rides on the taskbar when it slides up, and falls when it slides away).

## Claude Code integration

**Installer version**: If you select 「Claude Code の hooks に登録する」 (Register with Claude Code hooks) during installation, the hooks are registered automatically (and removed automatically on uninstall). Restart Claude Code after installing. See [INSTALL.en.md](INSTALL.en.md) for details.

**Python version (registering manually)**:

1. Put this folder anywhere you like (e.g. `C:/tools/claude_pet`).
2. Add the `hooks` part of `hooks_settings_example.json` to your Claude Code settings file. Change the paths to match where you placed the folder.
3. Use Claude Code while `pet.py` is running.

The state file is `%USERPROFILE%\.claude_pet\state.json`. You can change its location with the `CLAUDE_PET_STATE` environment variable.

### Sources (quoted from the Claude Code documentation, https://code.claude.com/docs/en/hooks)

- Events used:
  - `UserPromptSubmit`: "When a prompt is submitted, before Claude processes it."
  - `PreToolUse`: "Before a tool call executes."
  - `Notification`: "When Claude Code sends a notification"
  - `Stop`: "When Claude finishes responding"
  - `SessionEnd`: "When a session terminates"
- Why `hook.py` prints nothing to stdout: "`UserPromptSubmit` ... Claude Code adds plain-text stdout as context that Claude can see and act on."
- Why `matcher` is omitted: "`"*"`, `""`, or omitted | Match all"

### Not yet verified

- Which shell runs the hook `command` on Windows, and which path separator works (`/` or `\`). If it does not work, first run `python C:/tools/claude_pet/hook.py working` in Command Prompt and check that the state file is updated.

## License

[PolyForm Noncommercial License 1.0.0](LICENSE.md). You may use, modify, and redistribute it for noncommercial purposes only. See the license text for the exact terms.

Required Notice: Copyright 2026 rieep3030 (https://github.com/rieep3030/Clawd-taskbar)

## About this project

This program was created by vibe coding with Claude Code.
