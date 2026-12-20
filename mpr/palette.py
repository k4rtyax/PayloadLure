"""Palet warna dan skema ID canary."""
from itertools import permutations

PALETTE = {
    "K": (0, 0, 0),
    "W": (255, 255, 255),
    "R": (220, 0, 0),
    "G": (0, 200, 0),
    "B": (0, 0, 230),
    "Y": (255, 220, 0),
    "C": (0, 200, 220),
    "M": (220, 0, 220),
    "S": (128, 128, 128),
}
MARKS = "WRGBYCMS"
BGR_SWAP = {"R": "B", "B": "R", "Y": "C", "C": "Y"}

TRANSFORMS = {
    "asli": (0, 1, 2, 3),
    "flip-horizontal": (1, 0, 3, 2),
    "flip-vertikal": (2, 3, 0, 1),
    "rotasi-180": (3, 2, 1, 0),
    "rotasi-90": (2, 0, 3, 1),
    "rotasi-270": (1, 3, 0, 2),
    "transpose": (0, 2, 1, 3),
    "transverse": (3, 1, 2, 0),
}


def transform(cols, perm):
    """Susun ulang kuadran (TL, TR, BL, BR) menurut permutasi."""
    return "".join(cols[i] for i in perm)


def swap_channels(cols):
    """Susunan warna setelah kanal merah dan biru tertukar."""
    return "".join(BGR_SWAP.get(c, c) for c in cols)


def _build():
    codes, lookup = [], {}
    for p in permutations(MARKS, 4):
        cols = "".join(p)
        if cols in lookup:
            continue
        codes.append(cols)
        for channels, base in (("rgb", cols), ("bgr", swap_channels(cols))):
            for name, perm in TRANSFORMS.items():
                lookup.setdefault(transform(base, perm), (len(codes), name, channels))
    return codes, lookup


CODES, LOOKUP = _build()
MAX_ID = len(CODES)


def id_to_colors(cid):
    """ID (1..MAX_ID) -> empat huruf palet."""
    if not 1 <= cid <= MAX_ID:
        raise ValueError("ID canary harus 1..%d" % MAX_ID)
    return CODES[cid - 1]


def colors_to_id(cols):
    """Empat huruf palet -> (ID, orientasi, kanal), atau None kalau bukan pola canary."""
    return LOOKUP.get(cols)


def nearest(rgb):
    """Huruf palet terdekat dan jaraknya."""
    best, dist = None, float("inf")
    for key, ref in PALETTE.items():
        d = sum((a - b) ** 2 for a, b in zip(rgb, ref)) ** 0.5
        if d < dist:
            best, dist = key, d
    return best, dist
