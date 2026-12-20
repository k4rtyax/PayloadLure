"""Pembacaan ID canary dari gambar output."""
from PIL import Image, ImageChops, ImageStat

from .palette import colors_to_id, nearest

QUADRANTS = [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)]


def trim_letterbox(im):
    """Potong tepi seragam; kembalikan (gambar, terpotong)."""
    w, h = im.size
    if w < 16 or h < 16:
        return im, False
    px = im.load()
    ring = [px[x, y] for x in range(w) for y in (0, 1, h - 2, h - 1)] + \
           [px[x, y] for y in range(h) for x in (0, 1, w - 2, w - 1)]
    first = ring[0]
    if any(sum(abs(a - b) for a, b in zip(p, first)) >= 30 for p in ring):
        return im, False
    background = Image.new("RGB", im.size, first)
    diff = ImageChops.difference(im, background).convert("L").point(lambda v: 255 if v > 30 else 0)
    box = diff.getbbox()
    if box and box[2] - box[0] > 8 and box[3] - box[1] > 8:
        return im.crop(box), True
    return im, False


def _sample(im):
    w, h = im.size
    r = max(1, min(w, h) // 16)
    means = []
    for fx, fy in QUADRANTS:
        x, y = int(w * fx), int(h * fy)
        box = im.crop((max(0, x - r), max(0, y - r), min(w, x + r + 1), min(h, y + r + 1)))
        means.append(tuple(ImageStat.Stat(box).mean[:3]))
    return means


def _state(cols, means):
    if all(max(m) < 20 for m in means):
        return "hitam polos"
    if all(max(m) - min(m) < 12 for m in means):
        return "grayscale" if len({round(sum(m) / 30) for m in means}) > 1 else "polos"
    if "K" in cols:
        return "terpotong"
    if len(set(cols)) < 4:
        return "bukan canary"
    return "ok"


def decode_canary(im):
    """Baca empat kuadran; kembalikan ID, orientasi, dan keyakinan."""
    im, trimmed = trim_letterbox(im.convert("RGB"))
    means = _sample(im)
    picks = [nearest(m) for m in means]
    cols = "".join(k for k, _ in picks)
    worst = max(d for _, d in picks)
    state = _state(cols, means)
    hit = colors_to_id(cols) if state == "ok" else None
    return {
        "colors": cols,
        "id": hit[0] if hit else None,
        "orientation": hit[1] if hit else None,
        "channels": hit[2] if hit else None,
        "state": state,
        "confidence": "tinggi" if worst < 45 else ("sedang" if worst < 90 else "rendah"),
        "max_color_distance": round(worst, 1),
        "letterbox_trimmed": trimmed,
    }
