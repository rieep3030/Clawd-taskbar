"""Claude Code の hooks から呼ばれ、マスコットの状態ファイルを更新する。

使い方: python hook.py <idle|working|waiting|done>
標準出力には何も出さない（UserPromptSubmit では標準出力が文脈に追加されるため）。
"""

import json
import os
import sys
import time
from pathlib import Path

STATE_FILE = Path(os.environ.get("CLAUDE_PET_STATE", Path.home() / ".claude_pet" / "state.json"))


def main():
    state = sys.argv[1] if len(sys.argv) > 1 else "idle"
    try:
        sys.stdin.read()  # hooks から渡されるJSONは使わないが読み捨てる
    except Exception:
        pass
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps({"state": state, "ts": time.time()}), encoding="utf-8")
        os.replace(tmp, STATE_FILE)
    except OSError:
        pass  # ペット側の失敗で Claude Code を止めない
    sys.exit(0)


if __name__ == "__main__":
    main()
