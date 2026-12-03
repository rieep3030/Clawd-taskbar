"""ドット絵スプライト定義（自作）。

1文字 = 1ドット。
  . 透明 / O 本体 / D 影 / K 目 / W 白
"""

PALETTE = {
    "O": "#D97757",  # 本体（オレンジ）
    "D": "#B85C3E",  # 影
    "K": "#2B1B14",  # 目
    "W": "#FFFFFF",
    "l": "#8C949C",  # ノートPC（キーボード）
    "d": "#5E6670",  # ノートPC（本体・天板）
    "B": "#BFE6FF",  # 画面の光
}

W, H = 16, 12

_BODY_TOP = [
    "................",
    "..OOOOOOOOOOOO..",
    "..OOOOOOOOOOOO..",
]

_EYES = {
    "open": [
        "..OOKKOOOOKKOO..",
        "..OOKKOOOOKKOO..",
    ],
    "blink": [
        "..OOOOOOOOOOOO..",
        "..OOKKOOOOKKOO..",
    ],
    "happy": [  # ^ ^
        "..OOOKOOOOKOOO..",
        "..OOKOKOOKOKOO..",
    ],
    "side": [  # 横目（画面を見ている）
        "..OOOKKOOOOKKO..",
        "..OOOKKOOOOKKO..",
    ],
    "sleep": [  # - -
        "..OOOOOOOOOOOO..",
        "..OKKKOOOOKKKO..",
    ],
}

_ARMS = {
    "down": [
        "OOOOOOOOOOOOOOOO",
        "OOOOOOOOOOOOOOOO",
        "..OOOOOOOOOOOO..",
    ],
    "up": [  # バンザイ（腕は頭の横に描く）
        "..OOOOOOOOOOOO..",
        "..OOOOOOOOOOOO..",
        "..OOOOOOOOOOOO..",
    ],
}

_BODY_BOTTOM = [
    "..OOOOOOOOOOOO..",
    "..DDDDDDDDDDDD..",
]

_LEGS = {
    "stand": [
        "...O.O....O.O...",
        "...O.O....O.O...",
    ],
    "walk1": [
        "..O..O...O..O...",
        "..O...O..O...O..",
    ],
    "walk2": [
        "...O.O....O.O...",
        "....OO.....OO...",
    ],
    "dangle": [
        "...O.O....O.O...",
        "...O..O...O..O..",
    ],
    "sit": [
        "..OO.OO..OO.OO..",
        "................",
    ],
}


def build(eyes="open", arms="down", legs="stand", arms_raised=False):
    """部品を組み合わせて 16x12 のフレームを返す。"""
    top = list(_BODY_TOP)
    arm_rows = _ARMS["up" if arms_raised or arms == "up" else "down"]
    if arms == "up" or arms_raised:
        # バンザイ時は腕を頭の横から上に伸ばす
        top[0] = "O..............O"
        top[1] = "O.OOOOOOOOOOOO.O"
        top[2] = "OOOOOOOOOOOOOOOO"
    rows = top + _EYES[eyes] + arm_rows + _BODY_BOTTOM + _LEGS[legs]
    rows = rows[:H] + ["." * W] * (H - len(rows))
    assert all(len(r) == W for r in rows), rows
    return rows


WORK_W = 24  # 作業中の絵の幅（体16 + ノートPC用8）


def build_working(t):
    """Claude Code 作業中のコマ（24x12）。t=0..3 で、四角い手が交互に上下する。

    体は右向き（ノートPCが右側）。左向きのときは描画側で左右反転する。
    """
    body = build(eyes="side", legs="stand")
    rows = [list(r + "." * (WORK_W - W)) for r in body]
    for r in (5, 6):  # 体の左右の腕は消す（手だけを描くデフォルメ）
        rows[r][0] = rows[r][1] = rows[r][14] = rows[r][15] = "."

    def square(r0, c0, ch):  # 3x3 の四角い手
        for r in range(r0, r0 + 3):
            for c in range(c0, c0 + 3):
                rows[r][c] = ch

    # ノートPC：キーボード部と、斜めに開いた天板（蝶番は右）
    for c in range(15, 22):
        rows[10][c] = "l"
    for c in range(14, 24):
        rows[11][c] = "d"
    for r, c in ((10, 22), (9, 22), (8, 23), (7, 23), (6, 23), (5, 23), (4, 23)):
        rows[r][c] = "d"
    for r, c in (((7, 22), (5, 22)) if t % 2 == 0 else ((6, 22), (8, 22))):
        rows[r][c] = "B"  # 天板の内側の光（明滅）

    # 手：手前＝本体色、奥＝影色。下＝キーボードの上、上＝顔の高さ
    near_down = t in (0, 2)
    square(3 if near_down else 7, 19, "D")
    square(7 if near_down else 3, 15, "O")
    return ["".join(r) for r in rows]
