"""ドット絵スプライト定義（自作）。

1文字 = 1ドット。
  . 透明 / O 本体 / D 影 / K 目 / W 白
"""

PALETTE = {
    "O": "#D97757",  # 本体（オレンジ）
    "D": "#B85C3E",  # 影
    "K": "#2B1B14",  # 目
    "W": "#FFFFFF",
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
