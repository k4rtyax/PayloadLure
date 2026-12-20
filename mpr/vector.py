"""Pembuat canary vektor: SVG, PDF, EPS, WMF."""
import io
import struct

from .palette import PALETTE

SIZE = 128
HALF = SIZE // 2
TOP_DOWN = [(0, 0), (HALF, 0), (0, HALF), (HALF, HALF)]
BOTTOM_UP = [(0, HALF), (HALF, HALF), (0, 0), (HALF, 0)]
WMF_UNITS_PER_INCH = 72


def _rgb01(color):
    return " ".join("%.3f" % (v / 255) for v in color)


def make_svg(cols):
    """Canary SVG."""
    rects = "".join(
        '<rect x="%d" y="%d" width="%d" height="%d" fill="rgb(%d,%d,%d)"/>'
        % (x, y, HALF, HALF, *PALETTE[c]) for (x, y), c in zip(TOP_DOWN, cols))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d">%s</svg>\n' % (SIZE, SIZE, SIZE, SIZE, rects)).encode()


def make_pdf(cols):
    """Canary PDF satu halaman."""
    ops = "".join("%s rg %d %d %d %d re f\n" % (_rgb01(PALETTE[c]), x, y, HALF, HALF)
                  for (x, y), c in zip(BOTTOM_UP, cols)).encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents 4 0 R /Resources << >> >>" % (SIZE, SIZE),
        b"<< /Length %d >>\nstream\n" % len(ops) + ops + b"endstream",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for n, obj in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % n + obj + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()


def make_eps(cols):
    """Canary EPS."""
    body = "".join("%s setrgbcolor %d %d %d %d rectfill\n" % (_rgb01(PALETTE[c]), x, y, HALF, HALF)
                   for (x, y), c in zip(BOTTOM_UP, cols))
    return ("%%!PS-Adobe-3.0 EPSF-3.0\n%%%%BoundingBox: 0 0 %d %d\n%s"
            "showpage\n%%%%EOF\n" % (SIZE, SIZE, body)).encode()


def _colorref(color):
    v = color[0] | (color[1] << 8) | (color[2] << 16)
    low = v & 0xFFFF
    return low - (0x10000 if low & 0x8000 else 0), v >> 16


def make_wmf(cols):
    """Canary WMF placeable: satu pen kosong, empat brush, empat persegi."""
    records = []

    def rec(fn, *words):
        records.append(struct.pack("<IH", 3 + len(words), fn) + b"".join(struct.pack("<h", w) for w in words))

    rec(0x020B, 0, 0)
    rec(0x020C, SIZE, SIZE)
    rec(0x02FA, 5, 0, 0, 0, 0)
    rec(0x012D, 0)
    for slot, ((x, y), c) in enumerate(zip(TOP_DOWN, cols), start=1):
        low, high = _colorref(PALETTE[c])
        rec(0x02FC, 0, low, high, 0)
        rec(0x012D, slot)
        rec(0x041B, y + HALF + 1, x + HALF + 1, y, x)
    rec(0x0000)
    body = b"".join(records)
    largest = max(len(r) // 2 for r in records)
    header = struct.pack("<HHHIHIH", 1, 9, 0x0300, (18 + len(body)) // 2, 5, largest, 0)
    placeable = struct.pack("<IHhhhhHI", 0x9AC6CDD7, 0, 0, 0, SIZE, SIZE, WMF_UNITS_PER_INCH, 0)
    checksum = 0
    for i in range(0, 20, 2):
        checksum ^= struct.unpack_from("<H", placeable, i)[0]
    return placeable + struct.pack("<H", checksum) + header + body
