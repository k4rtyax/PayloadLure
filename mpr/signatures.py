"""Jejak encoder: string khas tool dan petunjuk turunannya."""
import re

SIGNATURES = [
    (rb"Lavc\d+\.\d+\.\d+", "libavcodec"),
    (rb"Lavf\d+\.\d+\.\d+", "libavformat"),
    (rb"x264 - core \d+[\x20-\x7e]{0,60}", "x264"),
    (rb"x265 \(build \d+\)[\x20-\x7e]{0,40}", "x265"),
    (rb"ImageMagick[ \-]?[\d.\-]*", "ImageMagick"),
    (rb"GraphicsMagick[ \-]?[\d.]*", "GraphicsMagick"),
    (rb"libvips[\-_ ]?[\w.]{0,20}|vips-[\w:.\-]{1,30}", "libvips"),
    (rb"GIMP \d[\d.]*", "GIMP"),
    (rb"GPL Ghostscript[ \d.]*|Ghostscript \d[\d.]*", "Ghostscript"),
    (rb"MuPDF[ \d.]*", "MuPDF"),
    (rb"[Pp]oppler[ \d.]*|pdftoppm", "Poppler"),
    (rb"cairo \d[\d.]{0,12}", "cairo"),
    (rb"Skia/PDF[ \w.]{0,12}", "Skia"),
    (rb"libheif", "libheif"),
    (rb"libjxl", "libjxl"),
    (rb"Adobe[\x20-\x7e]{0,30}", "Adobe"),
    (rb"mozjpeg", "mozjpeg"),
    (rb"Created with [\x20-\x7e]{1,40}", "Created with"),
    (rb"Software\x00[\x20-\x7e]{1,60}", "Software"),
]
COMPILED = [(re.compile(rx), label) for rx, label in SIGNATURES]


def scan(b):
    """String khas tool yang ditemukan di isi file."""
    hits = {}
    for rx, label in COMPILED:
        for m in rx.finditer(b):
            hits.setdefault(label, set()).add(m.group(0).decode("latin1").replace("\x00", " ").strip()[:80])
    return {label: sorted(found)[:5] for label, found in hits.items()}


def hints(rep):
    """Petunjuk tool dari struktur file dan signature."""
    out = []
    png = rep.get("png", {})
    jpeg = rep.get("jpeg", {})
    text = png.get("text", {})
    if any(k.startswith("date:") for k in text):
        out.append("PNG tEXt date:* -> ImageMagick")
    if any(k.startswith("Thumb::") for k in text):
        out.append("PNG tEXt Thumb::* -> ImageMagick -thumbnail")
    for key in ("software", "Software"):
        if key in text:
            out.append("PNG tEXt %s = %s" % (key, text[key]))
            if "legacy.imagemagick.org" in text[key]:
                out.append("legacy.imagemagick.org -> ImageMagick seri 6")
    if png.get("chunks"):
        out.append("Urutan chunk PNG: %s" % "/".join(png["chunks"]))
    if jpeg.get("ijg_quality_est"):
        out.append("JPEG kualitas ~%s, sampling %s" % (jpeg["ijg_quality_est"], jpeg.get("sampling", "?")))
    for comment in jpeg.get("comments", []):
        if comment.startswith("Lavc"):
            out.append("Komentar JPEG %s -> dibuat FFmpeg" % comment.split()[0])
    sigs = rep.get("signatures", {})
    if "libavformat" in sigs:
        out.append("String Lavf -> dimux FFmpeg")
    if "x264" in sigs:
        out.append("SEI x264 -> opsi encode worker video")
    if rep.get("exiftool", {}).get("Software"):
        out.append("Tag Software: %s" % rep["exiftool"]["Software"])
    return out
