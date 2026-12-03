"""タスクバーの上を歩くデスクトップマスコット（Windows 11 / PySide6）。

起動:  python pet.py
Claude Code連動: hook.py が書き込む状態ファイルを監視する（README参照）。
"""

import json
import math
import os
import random
import sys
import time
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QApplication, QMenu, QWidget

import sprites

STATE_FILE = Path(os.environ.get("CLAUDE_PET_STATE", Path.home() / ".claude_pet" / "state.json"))
TICK_MS = 33            # 約30fps
GRAVITY = 0.9           # px/tick^2
WALK_SPEED = 1.5        # px/tick
STALE_SEC = 600         # この秒数更新がなければ「作業中」を解除する
SLEEP_AFTER_SEC = 90    # 放置でこの秒数経つと寝る
BUBBLE_ROWS = 9         # 吹き出し用の上部余白（ドット数）


class Pet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool  # タスクバーにボタンを出さない
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        self.scale = 4
        self.paused = False
        self.frame = 0

        # 物理状態（ウィンドウ左上座標）
        self.x = 0.0
        self.y = 0.0
        self.vy = 0.0
        self.dir = 1  # 1=右, -1=左

        # 行動: idle / walk / fall / drag / sleep
        self.action = "idle"
        self.action_until = time.time() + 2
        self.last_interaction = time.time()
        self.react_until = 0.0  # クリック反応の表示期限

        # Claude Code 状態: idle / working / waiting / done
        self.claude = "idle"
        self.claude_ts = 0.0
        self.state_mtime = 0.0

        self._press_pos = None
        self._drag_offset = QPoint()
        self._moved = False

        self._apply_size()
        ground = self._ground_y()
        area = self._area()
        self.x = area.left() + area.width() * 0.7
        self.y = ground

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(TICK_MS)

        self.state_timer = QTimer(self)
        self.state_timer.timeout.connect(self.poll_claude_state)
        self.state_timer.start(300)

        self._sync_pos()

    # ---------- 画面・サイズ ----------
    def _apply_size(self):
        s = self.scale
        self.setFixedSize(sprites.W * s, (sprites.H + BUBBLE_ROWS) * s)

    def _area(self) -> QRect:
        """ペットがいる画面の作業領域（タスクバーを除いた領域）。"""
        center = QPoint(int(self.x) + self.width() // 2, int(self.y) + self.height() // 2)
        screen = QGuiApplication.screenAt(center) or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def _ground_y(self) -> float:
        # 作業領域の下端 = タスクバーの上端
        return float(self._area().bottom() + 1 - self.height())

    def _sync_pos(self):
        self.move(int(self.x), int(self.y))

    # ---------- Claude Code 連動 ----------
    def poll_claude_state(self):
        try:
            mtime = STATE_FILE.stat().st_mtime
        except OSError:
            return
        if mtime != self.state_mtime:
            self.state_mtime = mtime
            try:
                data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return
            new = data.get("state", "idle")
            if new not in ("idle", "working", "waiting", "done"):
                new = "idle"
            if new != self.claude:
                self.claude = new
                self.last_interaction = time.time()
                if self.action == "sleep":
                    self._set_action("idle", 1)
                if new == "done":
                    self._jump()
            self.claude_ts = float(data.get("ts", time.time()))

        # 古い状態は解除
        if self.claude in ("working", "waiting") and time.time() - self.claude_ts > STALE_SEC:
            self.claude = "idle"
        if self.claude == "done" and time.time() - self.claude_ts > 4:
            self.claude = "idle"

    # ---------- 行動 ----------
    def _set_action(self, action, duration):
        self.action = action
        self.action_until = time.time() + duration

    def _jump(self, power=9.0):
        if self.action in ("drag",):
            return
        self.vy = -power
        self.action = "fall"

    def _choose_next(self):
        if self.paused or self.claude in ("working", "waiting"):
            self._set_action("idle", 1)
            return
        if time.time() - self.last_interaction > SLEEP_AFTER_SEC:
            self._set_action("sleep", 30)
            return
        r = random.random()
        if r < 0.55:
            self.dir = random.choice((-1, 1))
            self._set_action("walk", random.uniform(2, 6))
        else:
            self._set_action("idle", random.uniform(2, 5))

    def tick(self):
        self.frame += 1
        now = time.time()
        area = self._area()
        ground = self._ground_y()

        if self.action == "drag":
            pass
        elif self.action == "fall" or self.y < ground - 0.5:
            if self.action != "fall":
                self.action = "fall"
            self.vy += GRAVITY
            self.y += self.vy
            if self.y >= ground:
                self.y = ground
                self.vy = 0
                self._set_action("idle", random.uniform(1, 2))
        else:
            self.y = ground  # タスクバーの高さ変更・解像度変更に追従
            if self.action == "walk":
                self.x += WALK_SPEED * self.dir
                left, right = area.left(), area.right() + 1 - self.width()
                if self.x <= left:
                    self.x, self.dir = left, 1
                elif self.x >= right:
                    self.x, self.dir = right, -1
            if self.action in ("walk", "idle", "sleep") and now >= self.action_until:
                self._choose_next()

        self._sync_pos()
        self.update()

    # ---------- 描画 ----------
    def _current_frame(self):
        f = self.frame
        a = self.action
        c = self.claude
        eyes, legs, arms_up = "open", "stand", False

        if a == "drag":
            eyes, legs, arms_up = "open", "dangle", True
        elif time.time() < self.react_until:
            eyes, arms_up = "happy", True
        elif a == "fall":
            eyes, legs, arms_up = "open", "dangle", self.vy < 0
        elif c == "done":
            eyes, arms_up = "happy", (f // 6) % 2 == 0
        elif c == "working":
            eyes = "side"
            legs = "walk1" if (f // 4) % 2 else "stand"  # 足をパタパタ
        elif c == "waiting":
            eyes = "open"
            arms_up = (f // 10) % 2 == 0  # 手を振って呼ぶ
        elif a == "sleep":
            eyes, legs = "sleep", "sit"
        elif a == "walk":
            legs = ("walk1", "stand", "walk2", "stand")[(f // 4) % 4]
        if eyes == "open" and f % 90 < 4:
            eyes = "blink"
        return sprites.build(eyes=eyes, legs=legs, arms_raised=arms_up), legs

    def paintEvent(self, _):
        p = QPainter(self)
        s = self.scale
        rows, legs = self._current_frame()

        # 待機中はゆっくり上下に揺れる（胴体が1ドット沈む）
        bob = 0
        if self.action == "idle" and self.claude == "idle":
            bob = 1 if (self.frame // 15) % 2 else 0
        sit_drop = 1 if legs == "sit" else 0
        base_y = BUBBLE_ROWS * s

        p.save()
        if self.dir < 0:
            p.translate(self.width(), 0)
            p.scale(-1, 1)
        colors = {k: QColor(v) for k, v in sprites.PALETTE.items()}
        # 脚（下2行）を先に描き、胴体を bob 分だけ沈めて重ねる（しゃがむ動き）
        order = list(range(len(rows) - 2, len(rows))) + list(range(len(rows) - 2))
        for ry in order:
            for rx, ch in enumerate(rows[ry]):
                if ch == ".":
                    continue
                drop = bob if ry < len(rows) - 2 else 0
                y = base_y + (ry + sit_drop + drop) * s
                p.fillRect(rx * s, y, s, s, colors[ch])
        p.restore()

        self._paint_bubble(p)
        p.end()

    def _paint_bubble(self, p: QPainter):
        s = self.scale
        text = None
        if self.claude == "working":
            text = "." * (1 + (self.frame // 8) % 3)
        elif self.claude == "waiting":
            text = "?"
        elif self.claude == "done":
            text = "OK!"
        elif self.action == "sleep":
            text = "z" * (1 + (self.frame // 15) % 3)
        elif time.time() < self.react_until:
            text = "!"
        if not text:
            return
        rect = QRect(s, s, self.width() - 2 * s, (BUBBLE_ROWS - 3) * s)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(QPen(QColor("#2B1B14"), max(1, s // 2)))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(rect, 2 * s, 2 * s)
        # しっぽ
        cx = self.width() // 2
        p.fillRect(cx - s // 2, rect.bottom(), s, s, QColor("#2B1B14"))
        font = QFont("Segoe UI", max(6, int(s * 2.4)))
        font.setBold(True)
        p.setFont(font)
        p.drawText(rect, Qt.AlignCenter, text)

    # ---------- マウス ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press_pos = e.globalPosition().toPoint()
            self._drag_offset = self._press_pos - QPoint(int(self.x), int(self.y))
            self._moved = False

    def mouseMoveEvent(self, e):
        if self._press_pos is None:
            return
        gp = e.globalPosition().toPoint()
        if not self._moved and (gp - self._press_pos).manhattanLength() < 5:
            return
        self._moved = True
        self.action = "drag"
        new_x = gp.x() - self._drag_offset.x()
        self.dir = 1 if new_x >= self.x else -1
        self.x = float(new_x)
        self.y = float(gp.y() - self._drag_offset.y())
        self._sync_pos()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self._press_pos is None:
            return
        self._press_pos = None
        self.last_interaction = time.time()
        if self._moved:
            self.vy = 0
            self.action = "fall"  # 離すと落下
        else:
            self.react_until = time.time() + 1.2
            self._jump(6)

    def mouseDoubleClickEvent(self, e):
        # 寝ていたら起こす
        self.last_interaction = time.time()
        self.react_until = time.time() + 1.2
        if self.action == "sleep":
            self._set_action("idle", 1)

    def contextMenuEvent(self, e):
        menu = QMenu(self)
        act_pause = QAction("一時停止（歩かない）", menu, checkable=True)
        act_pause.setChecked(self.paused)
        act_pause.toggled.connect(self._toggle_pause)
        menu.addAction(act_pause)

        size_menu = menu.addMenu("大きさ")
        for label, sc in (("小", 3), ("中", 4), ("大", 6), ("特大", 8)):
            a = QAction(label, size_menu, checkable=True)
            a.setChecked(self.scale == sc)
            a.triggered.connect(lambda _=False, sc=sc: self._set_scale(sc))
            size_menu.addAction(a)

        act_top = QAction("常に最前面", menu, checkable=True)
        act_top.setChecked(bool(self.windowFlags() & Qt.WindowStaysOnTopHint))
        act_top.toggled.connect(self._toggle_top)
        menu.addAction(act_top)

        menu.addSeparator()
        act_reset = QAction("Claude状態をリセット", menu)
        act_reset.triggered.connect(lambda: setattr(self, "claude", "idle"))
        menu.addAction(act_reset)
        act_quit = QAction("終了", menu)
        act_quit.triggered.connect(QApplication.quit)
        menu.addAction(act_quit)
        menu.exec(e.globalPos())

    def _toggle_pause(self, on):
        self.paused = on
        if on and self.action == "walk":
            self._set_action("idle", 1)

    def _set_scale(self, sc):
        bottom = self.y + self.height()
        self.scale = sc
        self._apply_size()
        self.y = bottom - self.height()
        self._sync_pos()

    def _toggle_top(self, on):
        self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
        self.show()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    pet = Pet()
    pet.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
