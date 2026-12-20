"""Analisis satu file output dan pencocokan dengan manifest."""
import csv
import os
import re

from PIL import Image

from .decode import decode_canary
from .external import exiftool_meta, ffmpeg_frame, ffprobe_info
from .formats import PARSERS, VIDEO_KINDS, sniff
from .signatures import hints, scan

NAME_ID = re.compile(r"c(\d{4})_")
STATE_TEXT = {
    "hitam polos": "output hitam polos: render gagal atau placeholder",
    "polos": "output satu warna: placeholder",
    "grayscale": "output grayscale: ID tidak bisa dipastikan",
    "terpotong": "ada kuadran hitam: decode terpotong atau render sebagian",
    "bukan canary": "bukan pola canary",
}


def load_manifest(path):
    """manifest.csv -> {id: baris} untuk canary yang berhasil dibuat."""
    if not path:
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {int(r["id"]): r for r in csv.DictReader(f) if r.get("status") == "ok"}


def collect(paths):
    """Daftar file dari campuran path file dan folder."""
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, names in os.walk(p):
                dirs.sort()
                files += [os.path.join(root, n) for n in sorted(names)]
        else:
            files.append(p)
    return files


def _guard(fn, *args):
    try:
        return fn(*args)
    except Exception as e:
        return {"error": "%s: %s" % (type(e).__name__, str(e)[:120])}


def _open_image(path, kind, rep):
    if kind in VIDEO_KINDS:
        rep["video"] = ffprobe_info(path)
        return ffmpeg_frame(path)
    try:
        with Image.open(path) as src:
            src.seek(0)
            rep["mode"] = src.mode
            return src.convert("RGB")
    except Exception as e:
        rep["decode_error"] = "%s: %s" % (type(e).__name__, str(e)[:120])
    im = ffmpeg_frame(path)
    if im is not None:
        rep["decoded_by"] = "ffmpeg"
    return im


def _label(result, manifest, path):
    if result["id"] is None:
        text = STATE_TEXT[result["state"]]
    else:
        row = manifest.get(result["id"])
        text = "%s (%s)" % (row["name"], row["kind"]) if row else "tidak ada di manifest"
        if result["orientation"] != "asli":
            text += " [%s]" % result["orientation"]
        if result["channels"] == "bgr":
            text += " [kanal merah-biru tertukar]"
    named = NAME_ID.match(os.path.basename(path))
    if named:
        result["expected_id"] = int(named.group(1))
        result["matches_name"] = result["id"] == result["expected_id"]
        if result["id"] is not None and not result["matches_name"]:
            text += " | beda dari nama file (c%04d)" % result["expected_id"]
    return text


def _fill(rep, path, manifest):
    with open(path, "rb") as f:
        data = f.read()
    kind = sniff(data)
    rep.update(bytes=len(data), sniffed=kind)
    if kind in PARSERS:
        rep[kind] = _guard(PARSERS[kind], data)
    rep["signatures"] = scan(data)
    rep["exiftool"] = exiftool_meta(path)
    im = _open_image(path, kind, rep)
    if im is not None:
        rep["dimensions"] = "%dx%d" % im.size
        result = decode_canary(im)
        result["canary"] = _label(result, manifest, path)
        rep["canary_decode"] = result
    rep["hints"] = hints(rep)


def analyze(path, manifest):
    """Laporan untuk satu file; kegagalan dicatat di kunci `error`."""
    rep = {"file": path, "sniffed": "unknown", "signatures": {}, "exiftool": {}, "hints": []}
    try:
        _fill(rep, path, manifest)
    except Exception as e:
        rep["error"] = "%s: %s" % (type(e).__name__, str(e)[:160])
    return rep
