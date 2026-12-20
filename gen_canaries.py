#!/usr/bin/env python3
"""Buat file canary valid (gambar, vektor, video) beserta manifest.csv.

  python3 gen_canaries.py -o canaries
  python3 gen_canaries.py -o canaries --disguise png,jpg,mp4,mov,pdf
  python3 gen_canaries.py -o canaries --only image
"""
import argparse
import os
import sys

try:
    import PIL  # noqa: F401
except ImportError:
    sys.exit("Butuh Pillow: pip install pillow")

from mpr.generate import build
from mpr.tools import utf8_stdio


def _report(row):
    print("[%s] %-4d %-18s %s" % ("+" if row["status"] == "ok" else "-", row["id"], row["name"],
                                  row["file"] or row["status"]))


def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--out", default="canaries")
    ap.add_argument("--only", choices=["image", "video", "vector"], action="append",
                    help="batasi jenis (boleh diulang)")
    ap.add_argument("--disguise", default="", help="ekstensi palsu dipisah koma, mis. png,jpg,mp4")
    ap.add_argument("--start-id", type=int, default=1)
    a = ap.parse_args()

    kinds = set(a.only or ["image", "video", "vector"])
    exts = [e.strip().lstrip(".") for e in a.disguise.split(",") if e.strip()]
    try:
        rows = build(a.out, kinds, exts, a.start_id, _report)
    except ValueError as e:
        sys.exit(str(e))
    ok = sum(r["status"] == "ok" for r in rows)
    print("\n%d canary dibuat, %d di-skip. Manifest: %s" %
          (ok, len(rows) - ok, os.path.join(a.out, "manifest.csv")))


if __name__ == "__main__":
    main()
