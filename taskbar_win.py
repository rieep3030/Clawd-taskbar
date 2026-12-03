"""タスクバーの実際の位置を調べる（Windows のみ）。

「タスクバーを自動的に隠す」設定では、作業領域（QScreen.availableGeometry）が
モニター全体と同じになり、タスクバーの分が除かれない。そこでタスクバーの
ウィンドウ（Shell_TrayWnd / Shell_SecondaryTrayWnd）の位置を直接調べ、
画面内に見えている上端を返す。自動的に隠れているあいだは、タスクバーが
画面の外へずれているため、上端は画面の下端近くになる。

Win32 の座標は物理ピクセル、Qt の座標は論理ピクセルなので、
モニターごとの拡大率（QScreen.devicePixelRatio）で換算する。
"""

import sys

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32")  # pet.py とは別の関数オブジェクトにして、argtypes の上書きを避ける

    class _MONITORINFOEXW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD),
                    ("szDevice", wintypes.WCHAR * 32)]

    _MONITORENUMPROC = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
        ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    _user32.EnumDisplayMonitors.argtypes = (wintypes.HDC, ctypes.POINTER(wintypes.RECT),
                                            _MONITORENUMPROC, wintypes.LPARAM)
    _user32.GetMonitorInfoW.argtypes = (wintypes.HMONITOR, ctypes.POINTER(_MONITORINFOEXW))
    _user32.FindWindowW.restype = wintypes.HWND
    _user32.FindWindowW.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR)
    _user32.FindWindowExW.restype = wintypes.HWND
    _user32.FindWindowExW.argtypes = (wintypes.HWND, wintypes.HWND,
                                      wintypes.LPCWSTR, wintypes.LPCWSTR)
    _user32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    _user32.IsWindowVisible.argtypes = (wintypes.HWND,)


def monitors():
    """[(デバイス名, モニター矩形, 作業領域矩形)]。矩形は (left, top, right, bottom) の物理ピクセル。"""
    if sys.platform != "win32":
        return []
    result = []

    def _cb(hmon, _hdc, _rect, _lp):
        mi = _MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(_MONITORINFOEXW)
        if _user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            m, w = mi.rcMonitor, mi.rcWork
            result.append((mi.szDevice,
                           (m.left, m.top, m.right, m.bottom),
                           (w.left, w.top, w.right, w.bottom)))
        return True

    _user32.EnumDisplayMonitors(None, None, _MONITORENUMPROC(_cb), 0)
    return result


def taskbars():
    """[(クラス名, 矩形, 表示中か)]。矩形は (left, top, right, bottom) の物理ピクセル。"""
    if sys.platform != "win32":
        return []
    result = []

    def _add(cls, hwnd):
        r = wintypes.RECT()
        if _user32.GetWindowRect(hwnd, ctypes.byref(r)):
            result.append((cls, (r.left, r.top, r.right, r.bottom),
                           bool(_user32.IsWindowVisible(hwnd))))

    hwnd = _user32.FindWindowW("Shell_TrayWnd", None)
    if hwnd:
        _add("Shell_TrayWnd", hwnd)
    prev = None
    while True:
        prev = _user32.FindWindowExW(None, prev, "Shell_SecondaryTrayWnd", None)
        if not prev:
            break
        _add("Shell_SecondaryTrayWnd", prev)
    return result


def bottom_taskbar_top_phys(mon_rect):
    """モニター下側にあるタスクバーの、画面内に見えている上端（物理ピクセル）。なければ None。"""
    ml, mt, mr, mb = mon_rect
    best = None
    for _cls, (l, t, r, b), visible in taskbars():
        if not visible:
            continue
        if r <= ml or l >= mr:      # 横方向に重ならない（別のモニター）
            continue
        if t >= mb or b <= mt:      # このモニターの中に見えていない
            continue
        if t < mt + (mb - mt) // 2:  # 上半分にある（上配置・左右配置）は対象外
            continue
        if best is None or t < best:
            best = t
    return best


def find_monitor(screen):
    """QScreen に対応するモニター矩形（物理ピクセル）。見つからなければ None。

    デバイス名（\\\\.\\DISPLAY1 など）で探し、だめなら左上の座標で探す。
    """
    mons = monitors()
    name = screen.name()
    for dev, m, _w in mons:
        if dev == name:
            return m
    g = screen.geometry()
    for _dev, m, _w in mons:
        if (m[0], m[1]) == (g.left(), g.top()):
            return m
    return None


def taskbar_top(screen):
    """screen（QScreen）の下側にあるタスクバーの、見えている上端（Qt の論理 y 座標）。

    Windows 以外、または見つからない場合は None。
    """
    if sys.platform != "win32":
        return None
    try:
        mon = find_monitor(screen)
        if mon is None:
            return None
        top = bottom_taskbar_top_phys(mon)
        if top is None:
            return None
        # Qt6 の画面の論理座標は、左上は物理座標のまま・大きさだけ拡大率で割ったもの
        dpr = screen.devicePixelRatio() or 1.0
        return screen.geometry().top() + (top - mon[1]) / dpr
    except Exception:
        return None
