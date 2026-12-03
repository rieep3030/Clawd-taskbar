# Building and using the installer

[日本語](INSTALL.md)

The installer and the app's menus are in Japanese.

## Build (once, on your development PC)

1. Install the following:
   - Python 3.10 or later
   - Inno Setup 6 or 7 (https://jrsoftware.org/isinfo.php )
2. Run `build.bat` in this folder.
3. `output\ClawdTaskbar-Setup-1.1.1.exe` is created.

`build.bat` looks for `ISCC.exe` in the following locations. If you installed it elsewhere, either change the path in `build.bat`, or run `"path to ISCC.exe" installer.iss` directly in this folder.

- `%ProgramFiles(x86)%\Inno Setup 6\` and `%LOCALAPPDATA%\Programs\Inno Setup 6\`
- `%LOCALAPPDATA%\Programs\Inno Setup 7\` and `%ProgramFiles(x86)%\Inno Setup 7\`

When compiling with Inno Setup 7.1.1, `Non-commercial use only` was displayed. If you use it for work, check its license terms.

`build.bat` turns `pet.py` and `clawd_hook.py` into exe files with PyInstaller (https://pyinstaller.org/ ), then builds the installer from `installer.iss` with Inno Setup's `ISCC.exe`.

## What the installer does

| Item | Details |
|---|---|
| Install location | `%LOCALAPPDATA%\Programs\ClawdTaskbar` (per-user, so no administrator rights are needed) |
| Start menu | Adds "Clawd Taskbar" |
| Auto start (optional, on by default) | Creates a shortcut in the Startup folder |
| Hooks registration (optional, on by default) | Adds 5 entries to `%USERPROFILE%\.claude\settings.json` (or under `CLAUDE_CONFIG_DIR` if set). Creates `settings.json.clawd-backup-<date and time>` before adding them |

## Uninstall

Uninstall "Clawd Taskbar" from Settings > Apps > Installed apps.

1. Quits the running mascot.
2. Removes only the hooks that contain `clawd_hook` from settings.json. Other settings and hooks are not changed. A backup is also made before removing them.
3. Deletes the program, the Start menu entry and the auto-start shortcut.
4. Deletes only the files Clawd created in `%USERPROFILE%\.claude_pet` (`state.json`, `state.tmp`, `install.log`). The folder is deleted only if it is then empty; if it contains other files, it is kept (1.1.1 and later).

`settings.json.clawd-backup-*` files are kept, so you can restore your original settings.

## Claude Code integration

- After installing, restart Claude Code (both the terminal version and the desktop app). Sessions that were open before installing sometimes did not react.
- Confirmed with: Claude Code in the terminal, and the Code tab of the desktop app (local).
- Sessions running in the cloud do not read your local `settings.json`, so they do not work with the mascot (Claude Code documentation, https://code.claude.com/docs/en/hooks : "Cloud sessions don't read your local `~/.claude/settings.json`.").
- Whether it works with regular chat and Cowork has not been verified.

## Show and hide

- Left-click the system tray icon to show or hide the mascot. Right-click it for a menu: 表示する (Show), 一時停止（歩かない） (Pause, stop walking), 終了 (Quit).
- Right-click the mascot and choose 「隠す」 (Hide) to hide it. Use the system tray icon to bring it back.
- While a fullscreen app is in front on the same monitor, the mascot hides automatically.

## Troubleshooting

- The result of the hooks registration is logged in English to `%USERPROFILE%\.claude_pet\install.log` (if the path contains Japanese, for example in the user name, that part is garbled with cmd's `type`; open the file in Notepad instead).
- If settings.json cannot be read as JSON, hooks registration stops without changing anything.

## Verification status (on a real Windows 11 PC)

Verified: starting the Python version, building the exe and the installer (Inno Setup 7.1.1), starting from the Start menu, auto start at sign-in, integration with the terminal version and the desktop app (Code tab, local), uninstall, and display with the "Automatically hide the taskbar" setting (does not hide for maximized windows, moves up and down as the taskbar slides in and out, hides for fullscreen games; verified with the Python version), and running `build.bat` all the way through (with Inno Setup 7 installed in its default location, `%LOCALAPPDATA%\Programs\Inno Setup 7\`), and uninstalling after upgrading from 1.1.0 to 1.1.1 (only the files Clawd created in `.claude_pet` are deleted; other files and the folder are kept).

Not yet verified:
- Integration on systems without Git Bash (when hooks run in PowerShell)
