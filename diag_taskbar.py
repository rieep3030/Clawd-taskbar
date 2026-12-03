"""タスクバー・全画面判定の調査用スクリプト（Windows 11）。

使い方:  python diag_taskbar.py
5秒待ってから（そのあいだに調べたいウィンドウを前面にする）、次の値を表示する。
  - 前面ウィンドウのクラス名・位置・最大化しているか・全画面判定の結果
  - 各モニターの矩形と作業領域（Win32、物理ピクセル）
  - 各タスクバーの矩形と表示状態（Win32、物理ピクセル）
  - Qt から見た各画面の名前・geometry・availableGeometry・拡大率・タスクバー上端
出力をそのまま貼り付けてください。
"""

import ctypes
import sys
import time
from ctypes import wintypes

from PySide6.QtWidgets import QApplication, QWidget

import pet
import taskbar_win


def main():
    if sys.platform != "win32":
        print("Windows 専用です")
        return
    app = QApplication(sys.argv)  # Qt と同じ DPI 設定で Win32 の値を取るため先に作る
    w = QWidget()  # 全画面判定に使う自分のウィンドウ（表示はしない）
    own = int(w.winId())

    for i in range(5, 0, -1):
        print(f"{i}...", flush=True)
        time.sleep(1)

    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    user32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    user32.IsZoomed.argtypes = (wintypes.HWND,)

    hwnd = user32.GetForegroundWindow()
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    print("== 前面ウィンドウ ==")
    print(f"class={cls.value!r} rect={(r.left, r.top, r.right, r.bottom)} "
          f"zoomed={bool(user32.IsZoomed(hwnd))} "
          f"fullscreen_judge={pet.foreground_fullscreen_on(own)}")

    print("== モニター（Win32） ==")
    for dev, mon, work in taskbar_win.monitors():
        print(f"device={dev!r} monitor={mon} work={work} "
              f"bottom_taskbar_top={taskbar_win.bottom_taskbar_top_phys(mon)}")

    print("== タスクバー（Win32） ==")
    for c, rect, visible in taskbar_win.taskbars():
        print(f"class={c!r} rect={rect} visible={visible}")

    print("== 画面（Qt） ==")
    for s in app.screens():
        g, a = s.geometry(), s.availableGeometry()
        print(f"name={s.name()!r} geometry={(g.left(), g.top(), g.width(), g.height())} "
              f"available={(a.left(), a.top(), a.width(), a.height())} "
              f"dpr={s.devicePixelRatio()} "
              f"matched_monitor={taskbar_win.find_monitor(s)} "
              f"taskbar_top={taskbar_win.taskbar_top(s)}")


if __name__ == "__main__":
    main()
