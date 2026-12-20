"""Deteksi tipe file dan parser struktur JPEG, PNG, GIF, WebP."""
import re
import struct
import zlib

IJG_LUMA_SUM = 3663
JPEG_NAMES = {0xE0: "APP0", 0xE1: "APP1", 0xE2: "APP2", 0xEE: "APP14", 0xFE: "COM",
              0xDB: "DQT", 0xC4: "DHT", 0xC0: "SOF0", 0xC1: "SOF1", 0xC2: "SOF2", 0xDD: "DRI"}
FTYP_BRANDS = {b"avif": "avif", b"avis": "avif", b"heic": "heif", b"heix": "heif",
               b"mif1": "heif", b"msf1": "heif"}
VIDEO_KINDS = ("mp4/mov", "matroska/webm", "avi")


def sniff(b):
    """Tipe file dari magic bytes."""
    if b[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    if b[:4] == b"RIFF" and b[8:12] == b"AVI ":
        return "avi"
    if b[4:8] == b"ftyp":
        return FTYP_BRANDS.get(b[8:12], "mp4/mov")
    if b[:4] == b"\x1a\x45\xdf\xa3":
        return "matroska/webm"
    if b[:4] == b"%PDF":
        return "pdf"
    if b[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if b[:2] == b"BM":
        return "bmp"
    return "unknown"


def _quant_tables(seg):
    tables, j = {}, 0
    while j < len(seg):
        precision, table_id = seg[j] >> 4, seg[j] & 15
        if precision:
            vals = list(struct.unpack(">64H", seg[j + 1:j + 129]))
            j += 129
        else:
            vals = list(seg[j + 1:j + 65])
            j += 65
        tables[table_id] = vals
    return tables


def _ijg_quality(table):
    scale = sum(table) / IJG_LUMA_SUM * 100
    quality = (200 - scale) / 2 if scale <= 100 else 5000 / scale
    return max(1, min(100, round(quality)))


def jpeg_info(b):
    """Segmen, komentar, subsampling, dan estimasi kualitas JPEG."""
    out = {"segments": [], "comments": []}
    tables = {}
    i = 2
    while i + 4 <= len(b) and b[i] == 0xFF:
        marker = b[i + 1]
        if marker == 0xFF:
            i += 1
            continue
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if marker == 0xDA:
            out["segments"].append("SOS")
            break
        length = struct.unpack(">H", b[i + 2:i + 4])[0]
        seg = b[i + 4:i + 2 + length]
        name = JPEG_NAMES.get(marker, "0x%02X" % marker)
        tag = seg[:12].split(b"\x00")[0].decode("latin1") if 0xE0 <= marker <= 0xEF else ""
        out["segments"].append("%s(%s)" % (name, tag) if tag else name)
        if marker == 0xFE:
            out["comments"].append(seg.decode("latin1")[:200])
        elif marker == 0xDB:
            tables.update(_quant_tables(seg))
        elif marker in (0xC0, 0xC1, 0xC2) and len(seg) >= 6:
            factors = [seg[7 + 3 * k] for k in range(seg[5]) if 7 + 3 * k < len(seg)]
            out["sampling"] = "x".join("%d%d" % (f >> 4, f & 15) for f in factors)
        i += 2 + length
    if len(tables.get(0, [])) == 64:
        out["ijg_quality_est"] = _ijg_quality(tables[0])
    return out


def _png_text(kind, data):
    key, rest = data.split(b"\x00", 1)
    if kind == "tEXt":
        text = rest.decode("latin1")
    elif kind == "zTXt":
        text = zlib.decompress(rest[1:]).decode("latin1")
    else:
        compressed = rest[0]
        _, _, payload = rest[2:].split(b"\x00", 2)
        text = (zlib.decompress(payload) if compressed else payload).decode("utf-8", "replace")
    return key.decode("latin1"), text[:200]


def png_info(b):
    """Urutan chunk dan teks PNG."""
    out = {"chunks": [], "text": {}}
    i = 8
    while i + 8 <= len(b):
        length, raw = struct.unpack(">I4s", b[i:i + 8])
        kind = raw.decode("latin1")
        if kind not in out["chunks"]:
            out["chunks"].append(kind)
        if kind in ("tEXt", "zTXt", "iTXt"):
            try:
                key, text = _png_text(kind, b[i + 8:i + 8 + length])
                out["text"][key] = text
            except (ValueError, IndexError, zlib.error):
                pass
        i += 12 + length
        if kind == "IEND":
            break
    return out


def gif_info(b):
    """Versi, komentar, dan application extension GIF."""
    out = {"version": b[:6].decode("latin1"), "comments": [], "app_ext": []}
    for m in re.finditer(rb"\x21\xfe", b):
        j, text = m.end(), b""
        while j < len(b) and b[j] and len(text) < 200:
            text += b[j + 1:j + 1 + b[j]]
            j += 1 + b[j]
        out["comments"].append(text.decode("latin1")[:200])
    for m in re.finditer(rb"\x21\xff\x0b(.{11})", b, re.S):
        out["app_ext"].append(m.group(1).decode("latin1"))
    return out


def webp_info(b):
    """Urutan chunk WebP."""
    out = {"chunks": []}
    i = 12
    while i + 8 <= len(b):
        kind, length = struct.unpack("<4sI", b[i:i + 8])
        out["chunks"].append(kind.decode("latin1"))
        i += 8 + length + (length & 1)
    return out


PARSERS = {"jpeg": jpeg_info, "png": png_info, "gif": gif_info, "webp": webp_info}
