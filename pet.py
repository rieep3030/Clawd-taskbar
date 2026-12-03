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

from PySide6.QtCore import QDir, QLockFile, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import (QAction, QColor, QFont, QGuiApplication, QIcon, QPainter,
                           QPen, QPixmap)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

import sprites
import taskbar_win

STATE_FILE = Path(os.environ.get("CLAUDE_PET_STATE", Path.home() / ".claude_pet" / "state.json"))
TICK_MS = 33            # 約30fps
GRAVITY = 0.9           # px/tick^2
WALK_SPEED = 1.5        # px/tick
STALE_SEC = 600         # この秒数更新がなければ「作業中」を解除する
SLEEP_AFTER_SEC = 90    # 放置でこの秒数経つと寝る
BUBBLE_ROWS = 9         # 吹き出し用の上部余白（ドット数）
FULLSCREEN_CHECK_MS = 1000  # 全画面アプリの検出間隔


def sprite_pixmap(size: int) -> QPixmap:
    """待機姿のドット絵を size×size の正方形に描いたもの（トレイ・アイコン用）。"""
    rows = sprites.build()
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    dot = size // max(sprites.W, sprites.H)
    ox = (size - sprites.W * dot) // 2
    oy = (size - sprites.H * dot) // 2
    p = QPainter(pm)
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != ".":
                p.fillRect(ox + rx * dot, oy + ry * dot, dot, dot, QColor(sprites.PALETTE[ch]))
    p.end()
    return pm


def app_icon() -> QIcon:
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(sprite_pixmap(sz))
    return icon


def foreground_fullscreen_on(own_hwnd: int) -> bool:
    """自分と同じモニターで、全画面のウィンドウが前面にあるか（Windows のみ）。"""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.MonitorFromWindow.argtypes = (wintypes.HWND, wintypes.DWORD)
    user32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    user32.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user32.GetMonitorInfoW.argtypes = (wintypes.HMONITOR, ctypes.POINTER(MONITORINFO))

    hwnd = user32.GetForegroundWindow()
    if not hwnd or hwnd == own_hwnd:
        return False
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    # デスクトップ・タスクバー自体は全画面扱いしない
    if cls.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        return False
    # 最大化したウィンドウは全画面扱いしない
    # （「タスクバーを自動的に隠す」設定では、最大化してもモニター全体を覆うため）
    user32.IsZoomed.argtypes = (wintypes.HWND,)
    if user32.IsZoomed(hwnd):
        return False
    MONITOR_DEFAULTTONEAREST = 2
    hmon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    if hmon != user32.MonitorFromWindow(own_hwnd, MONITOR_DEFAULTTONEAREST):
        return False
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        return False
    m = mi.rcMonitor
    return (rect.left <= m.left and rect.top <= m.top
            and rect.right >= m.right and rect.bottom >= m.bottom)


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

        self.scale = 3  # 初期値は「小」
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

        # 非表示: user_hidden=トレイ・メニューから隠した / fs_hidden=全画面で自動的に隠れた
        self.user_hidden = False
        self.fs_hidden = False
        self.setWindowIcon(app_icon())
        self.tray = None
        self._setup_tray()

        self.fs_timer = QTimer(self)
        self.fs_timer.timeout.connect(self._check_fullscreen)
        self.fs_timer.start(FULLSCREEN_CHECK_MS)

        self._sync_pos()

    # ---------- 表示・非表示 ----------
    def _setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip("Clawd taskbar")
        menu = QMenu()
        self.act_tray_show = QAction("表示する", menu, checkable=True)
        self.act_tray_show.setChecked(True)
        self.act_tray_show.toggled.connect(lambda on: self._set_user_hidden(not on))
        menu.addAction(self.act_tray_show)
        self.act_tray_pause = QAction("一時停止（歩かない）", menu, checkable=True)
        self.act_tray_pause.toggled.connect(self._toggle_pause)
        menu.addAction(self.act_tray_pause)
        menu.addSeparator()
        act_quit = QAction("終了", menu)
        act_quit.triggered.connect(QApplication.quit)
        menu.addAction(act_quit)
        self._tray_menu = menu  # 参照を保持
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:  # 左クリックで表示・非表示を切り替え
            self._toggle_visible()

    def _toggle_visible(self):
        self._set_user_hidden(not self.user_hidden)

    def _set_user_hidden(self, hidden):
        self.user_hidden = hidden
        if self.tray is not None and self.act_tray_show.isChecked() == hidden:
            self.act_tray_show.setChecked(not hidden)
        self._apply_visibility()

    def _apply_visibility(self):
        want = not (self.user_hidden or self.fs_hidden)
        if want and not self.isVisible():
            self.show()
        elif not want and self.isVisible():
            self.hide()

    def _check_fullscreen(self):
        try:
            fs = foreground_fullscreen_on(int(self.winId()))
        except Exception:
            fs = False
        if fs != self.fs_hidden:
            self.fs_hidden = fs
            self._apply_visibility()

    # ---------- 画面・サイズ ----------
    def _apply_size(self):
        s = self.scale
        # 幅は作業中の絵（ノートPC込み）に合わせる。体は進行方向の反対側に寄せて描く
        self.setFixedSize(sprites.WORK_W * s, (sprites.H + BUBBLE_ROWS) * s)

    def _area(self) -> QRect:
        """ペットがいる画面の作業領域（タスクバーを除いた領域）。"""
        center = QPoint(int(self.x) + self.width() // 2, int(self.y) + self.height() // 2)
        screen = QGuiApplication.screenAt(center) or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def _screen(self):
        center = QPoint(int(self.x) + self.width() // 2, int(self.y) + self.height() // 2)
        return QGuiApplication.screenAt(center) or QGuiApplication.primaryScreen()

    def _ground_y(self) -> float:
        # 作業領域の下端 = タスクバーの上端
        bottom = float(self._area().bottom() + 1)
        # 「タスクバーを自動的に隠す」設定では作業領域にタスクバーが含まれないため、
        # 実際に見えているタスクバーの上端も見て、高い方（小さい y）を地面にする
        top = taskbar_win.taskbar_top(self._screen())
        if top is not None and top < bottom:
            bottom = top
        return bottom - self.height()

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

        # ドラッグ中以外は、どの状態でも作業領域の左右の内側に戻す
        # （画面外に放した・モニターを外した・解像度が変わった場合の対策）
        if self.action != "drag":
            left, right = area.left(), area.right() + 1 - self.width()
            if self.x < left:
                self.x = float(left)
            elif self.x > right:
                self.x = float(right)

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
            # ノートPCを両手でたたく（四角い手が交互に上下）
            return sprites.build_working((f // 4) % 4), "working"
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
        # 吹き出しは体（16ドット幅）の真上に出す。左向きは描画が左右反転するため体は右寄り
        body_x = 0 if self.dir >= 0 else (sprites.WORK_W - sprites.W) * s
        rect = QRect(body_x + s, s, sprites.W * s - 2 * s, (BUBBLE_ROWS - 3) * s)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(QPen(QColor("#2B1B14"), max(1, s // 2)))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(rect, 2 * s, 2 * s)
        # しっぽ
        cx = body_x + sprites.W * s // 2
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
            # 画面外で放した場合に備え、放した時点で作業領域の内側に戻す
            area = self._area()
            self.x = float(min(max(self.x, area.left()), area.right() + 1 - self.width()))
            self._sync_pos()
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

        act_hide = QAction("隠す（タスクトレイから戻せます）", menu)
        act_hide.setEnabled(self.tray is not None)  # トレイが無いと戻せないため
        act_hide.triggered.connect(lambda: self._set_user_hidden(True))
        menu.addAction(act_hide)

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
        if self.tray is not None and self.act_tray_pause.isChecked() != on:
            self.act_tray_pause.setChecked(on)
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
    # 隠したとき（表示中のウィンドウが0になったとき）に終了しないようにする
    app.setQuitOnLastWindowClosed(False)

    # 二重起動防止
    lock = QLockFile(QDir.temp().filePath("clawd_taskbar.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        sys.exit(0)

    pet = Pet()
    pet.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
