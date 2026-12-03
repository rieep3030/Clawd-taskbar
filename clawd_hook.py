"""Clawd taskbar 用の Claude Code hook（インストーラー版）。

使い方:
  clawd_hook.exe <idle|working|waiting|done>   状態ファイルを更新する（hooks から呼ばれる）
  clawd_hook.exe register                      ユーザー設定の settings.json に hooks を追記する
  clawd_hook.exe unregister                    自分が追記した hooks だけを取り除く

標準ライブラリのみ使用（PyInstaller で小さく exe 化するため）。
標準出力には何も出さない（UserPromptSubmit では標準出力が Claude の文脈に追加されるため）。
register / unregister の結果は %USERPROFILE%\\.claude_pet\\install.log に記録する。
"""

import json
import os
import shutil
import sys
import time
from pathlib import Path

PET_DIR = Path.home() / ".claude_pet"
STATE_FILE = Path(os.environ.get("CLAUDE_PET_STATE", PET_DIR / "state.json"))
# Claude Code のユーザー設定（CLAUDE_CONFIG_DIR があればそちらを使う）
_CONFIG_DIR = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
SETTINGS_FILE = Path(os.environ.get("CLAWD_SETTINGS_FILE", _CONFIG_DIR / "settings.json"))
LOG_FILE = PET_DIR / "install.log"
MARKER = "clawd_hook"  # この文字列を含む command を「自分が追記したもの」とみなす

# イベント名 -> 書き込む状態
EVENTS = {
    "UserPromptSubmit": "working",
    "PreToolUse": "working",
    "Notification": "waiting",
    "Stop": "done",
    "SessionEnd": "idle",
}
STATES = ("idle", "working", "waiting", "done")


def log(msg):
    try:
        PET_DIR.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except OSError:
        pass


def write_state(state):
    try:
        if sys.stdin is not None:
            sys.stdin.read()  # hooks から渡される JSON は使わないが読み捨てる
    except Exception:
        pass
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps({"state": state, "ts": time.time()}), encoding="utf-8")
        os.replace(tmp, STATE_FILE)
    except OSError:
        pass  # ペット側の失敗で Claude Code を止めない
    return 0


def hook_command(state):
    """settings.json に書く command 文字列。"""
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).resolve().as_posix()
        return f'"{exe}" {state}'
    script = Path(__file__).resolve().as_posix()
    return f'"{Path(sys.executable).resolve().as_posix()}" "{script}" {state}'


def is_ours(hook):
    return isinstance(hook, dict) and MARKER in str(hook.get("command", ""))


def load_settings():
    """(dict, 既存ファイルがあったか) を返す。JSON が壊れていれば ValueError。"""
    if not SETTINGS_FILE.exists():
        return {}, False
    text = SETTINGS_FILE.read_text(encoding="utf-8-sig")
    if not text.strip():
        return {}, True
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("top level of settings.json is not a JSON object")
    return data, True


def backup():
    base = SETTINGS_FILE.name + ".clawd-backup-" + time.strftime("%Y%m%d-%H%M%S")
    dst = SETTINGS_FILE.with_name(base)
    n = 1
    while dst.exists():  # 既存のバックアップは上書きしない
        dst = SETTINGS_FILE.with_name(f"{base}-{n}")
        n += 1
    shutil.copy2(SETTINGS_FILE, dst)
    log(f"backup: {dst}")


def save_settings(data):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS_FILE.with_name(SETTINGS_FILE.name + ".clawd-tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, SETTINGS_FILE)


def strip_ours(data):
    """自分が追記した hook だけを取り除く。取り除いた件数を返す。"""
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return 0
    removed = 0
    for event in list(hooks.keys()):
        groups = hooks[event]
        if not isinstance(groups, list):
            continue
        new_groups = []
        for g in groups:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                kept = [h for h in g["hooks"] if not is_ours(h)]
                removed += len(g["hooks"]) - len(kept)
                if not kept and len(g["hooks"]) > 0:
                    continue  # 自分の hook だけだったグループは消す
                g = dict(g, hooks=kept)
            new_groups.append(g)
        if new_groups:
            hooks[event] = new_groups
        else:
            del hooks[event]
    if not hooks:
        del data["hooks"]
    return removed


def register():
    try:
        data, existed = load_settings()
    except (OSError, ValueError) as e:
        log(f"register: aborted, could not read settings.json (no changes made): {e}")
        return 2
    if existed:
        backup()
    strip_ours(data)  # 再インストール時に重複させない
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        log("register: aborted, \"hooks\" in settings.json is not a JSON object (no changes made)")
        return 2
    for event, state in EVENTS.items():
        hooks.setdefault(event, []).append(
            {"hooks": [{"type": "command", "command": hook_command(state)}]}
        )
    save_settings(data)
    log(f"register: added {len(EVENTS)} hooks to {SETTINGS_FILE}")
    return 0


def unregister():
    try:
        data, existed = load_settings()
    except (OSError, ValueError) as e:
        log(f"unregister: aborted, could not read settings.json (no changes made): {e}")
        return 2
    if not existed:
        log("unregister: settings.json not found, nothing to do")
        return 0
    probe = json.loads(json.dumps(data))
    if strip_ours(probe) == 0:
        log("unregister: no clawd hooks found, nothing to do")
        return 0
    backup()
    n = strip_ours(data)
    save_settings(data)
    log(f"unregister: removed {n} hooks from {SETTINGS_FILE}")
    return 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "idle"
    if cmd == "register":
        return register()
    if cmd == "unregister":
        return unregister()
    return write_state(cmd if cmd in STATES else "idle")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
