"""
Role 4: Art Director & Creative Rotation Engine.

Ensures visually distinct, high-contrast, sunlit editorial studio palettes
rotate cleanly so two consecutive days never share the same background mood.
"""

from __future__ import annotations

from typing import Any

PALETTE_ORDER = ["sage", "blush", "ivory", "lavender", "peach"]

PALETTES: dict[str, dict[str, Any]] = {
    "sage": {
        "wall_top": [248.0, 251.0, 249.0],
        "wall_mid": [228.0, 240.0, 234.0],
        "floor_top": [220.0, 234.0, 227.0],
        "floor_bot": [206.0, 224.0, 216.0],
        "arch_top": [243.0, 250.0, 246.0],
        "arch_bot": [216.0, 236.0, 227.0],
        "plinth": [241.0, 247.0, 244.0],
        "suit_bg": (232, 246, 239, 255),
        "suit_border": (176, 212, 194, 255),
        "suit_fg": (28, 96, 66, 255),
    },
    "blush": {
        "wall_top": [253.0, 248.0, 249.0],
        "wall_mid": [247.0, 232.0, 236.0],
        "floor_top": [241.0, 224.0, 229.0],
        "floor_bot": [230.0, 209.0, 216.0],
        "arch_top": [254.0, 245.0, 248.0],
        "arch_bot": [244.0, 220.0, 228.0],
        "plinth": [251.0, 244.0, 246.0],
        "suit_bg": (253, 236, 244, 255),
        "suit_border": (244, 194, 216, 255),
        "suit_fg": (196, 22, 92, 255),
    },
    "ivory": {
        "wall_top": [252.0, 250.0, 245.0],
        "wall_mid": [243.0, 236.0, 225.0],
        "floor_top": [237.0, 228.0, 215.0],
        "floor_bot": [226.0, 214.0, 198.0],
        "arch_top": [252.0, 248.0, 241.0],
        "arch_bot": [238.0, 227.0, 213.0],
        "plinth": [248.0, 243.0, 236.0],
        "suit_bg": (250, 242, 232, 255),
        "suit_border": (228, 208, 186, 255),
        "suit_fg": (118, 72, 34, 255),
    },
    "lavender": {
        "wall_top": [250.0, 249.0, 253.0],
        "wall_mid": [236.0, 232.0, 246.0],
        "floor_top": [228.0, 223.0, 240.0],
        "floor_bot": [216.0, 210.0, 232.0],
        "arch_top": [248.0, 246.0, 253.0],
        "arch_bot": [228.0, 222.0, 244.0],
        "plinth": [245.0, 243.0, 250.0],
        "suit_bg": (241, 236, 252, 255),
        "suit_border": (204, 192, 232, 255),
        "suit_fg": (82, 54, 146, 255),
    },
    "peach": {
        "wall_top": [254.0, 249.0, 245.0],
        "wall_mid": [249.0, 233.0, 222.0],
        "floor_top": [243.0, 224.0, 211.0],
        "floor_bot": [234.0, 211.0, 196.0],
        "arch_top": [254.0, 247.0, 242.0],
        "arch_bot": [245.0, 224.0, 210.0],
        "plinth": [251.0, 244.0, 238.0],
        "suit_bg": (254, 239, 229, 255),
        "suit_border": (242, 204, 182, 255),
        "suit_fg": (158, 72, 34, 255),
    },
}


def choose_palette(requested: str | None, history: dict[str, Any]) -> str:
    last_pal = None
    for p in reversed(history.get("posts", [])):
        if p.get("palette") in PALETTES:
            last_pal = p["palette"]
            break
    if requested in PALETTES and requested != last_pal:
        return requested
    if last_pal in PALETTE_ORDER:
        idx = (PALETTE_ORDER.index(last_pal) + 1) % len(PALETTE_ORDER)
        return PALETTE_ORDER[idx]
    return PALETTE_ORDER[0]
