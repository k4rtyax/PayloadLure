"""Pembuatan canary dan manifest."""
import csv
import hashlib
import os
import shutil
import tempfile

from PIL import Image, ImageDraw

from .palette import MAX_ID, PALETTE, id_to_colors
from .targets import GROUPS
from .tools import magick, run, which
from .vector import HALF, SIZE, TOP_DOWN

FIELDS = ["id", "name", "kind", "colors", "file", "bytes", "sha256", "status"]


def canary_image(cols):
    """Gambar empat kuadran untuk susunan warna."""
    im = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(im)
    for (x, y), c in zip(TOP_DOWN, cols):
        draw.rectangle((x, y, x + HALF - 1, y + HALF - 1), fill=PALETTE[c])
    return im


def _pillow(im, src, path, args):
    fmt, options = args
    if fmt == "GIF":
        im = im.convert("P", palette=Image.ADAPTIVE, colors=8)
    try:
        im.save(path, fmt, **options)
    except Exception as e:
        return False, str(e)
    return True, ""


def _ffmpeg_image(im, src, path, args):
    ff = which("ffmpeg")
    if not ff:
        return False, "ffmpeg tidak ada"
    return run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", src] + args + [path])


def _magick(im, src, path, args):
    tool = magick()
    if not tool:
        return False, "ImageMagick tidak ada"
    return run([tool, src] + args + [path])


def _video(im, src, path, args):
    ff = which("ffmpeg")
    if not ff:
        return False, "ffmpeg tidak ada"
    return run([ff, "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "10",
                "-i", src, "-t", "1"] + args + [path])


MAKERS = {"pillow": _pillow, "ffmpeg": _ffmpeg_image, "magick": _magick, "video": _video}


def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _make(cid, kind, target, out, native, tmp):
    name, ext, maker, args = target
    cols = id_to_colors(cid)
    path = os.path.join(native, "c%04d_%s.%s" % (cid, name, ext))
    if maker == "vector":
        with open(path, "wb") as f:
            f.write(args(cols))
        ok, err = True, ""
    else:
        im = canary_image(cols)
        src = os.path.join(tmp, "src_%d.png" % cid)
        im.save(src)
        ok, err = MAKERS[maker](im, src, path, list(args) if maker != "pillow" else args)
    if ok and (not os.path.exists(path) or os.path.getsize(path) == 0):
        ok, err = False, "output kosong"
    if not ok and os.path.exists(path):
        os.remove(path)
    return {"id": cid, "name": name, "kind": kind, "colors": cols,
            "file": os.path.relpath(path, out).replace(os.sep, "/") if ok else "",
            "bytes": os.path.getsize(path) if ok else 0,
            "sha256": _sha256(path) if ok else "",
            "status": "ok" if ok else "skip: " + " ".join(err.split())[:120]}


def _disguise(rows, out, exts):
    for ext in exts:
        folder = os.path.join(out, "disguised", ext)
        os.makedirs(folder, exist_ok=True)
        for row in rows:
            if row["status"] == "ok":
                base = os.path.splitext(os.path.basename(row["file"]))[0]
                shutil.copyfile(os.path.join(out, row["file"]), os.path.join(folder, "%s.%s" % (base, ext)))


def build(out, kinds, disguise=(), start_id=1, report=None):
    """Buat canary di `out`; kembalikan baris manifest."""
    jobs = [(kind, t) for kind in ("image", "vector", "video") if kind in kinds for t in GROUPS[kind]]
    if start_id < 1 or start_id + len(jobs) - 1 > MAX_ID:
        raise ValueError("--start-id harus 1..%d untuk %d canary" % (MAX_ID - len(jobs) + 1, len(jobs)))
    native = os.path.join(out, "native")
    os.makedirs(native, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix="canary-") as tmp:
        for cid, (kind, target) in enumerate(jobs, start_id):
            row = _make(cid, kind, target, out, native, tmp)
            rows.append(row)
            if report:
                report(row)
    _disguise(rows, out, disguise)
    with open(os.path.join(out, "manifest.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return rows
