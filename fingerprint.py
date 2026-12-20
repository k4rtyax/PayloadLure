#!/usr/bin/env python3
"""Analisis file output server: ID canary dan jejak encoder.

  python3 fingerprint.py hasil/ -m canaries/manifest.csv
  python3 fingerprint.py hasil/ -m canaries/manifest.csv --json hasil.json
"""
import argparse
import json
import os
import sys

try:
    import PIL  # noqa: F401
except ImportError:
    sys.exit("Butuh Pillow: pip install pillow")

from mpr.analyze import analyze, collect, load_manifest
from mpr.tools import utf8_stdio

DETAIL_KEYS = ("jpeg", "png", "gif", "webp", "signatures", "exiftool", "video")


def _dump(value):
    return json.dumps(value, ensure_ascii=False)[:300]


def _print(rep, quiet):
    cd = rep.get("canary_decode", {})
    cid = cd.get("id")
    status = cd.get("canary") or rep.get("error") or rep.get("decode_error") or ""
    print("%-50s %-14s %-9s id=%-5s %-8s %s" % (
        os.path.basename(rep["file"])[:50], rep["sniffed"], rep.get("dimensions", "-"),
        "-" if cid is None else cid, cd.get("confidence", "-"), status))
    if quiet:
        return
    for key in DETAIL_KEYS:
        if rep.get(key):
            print("    %s: %s" % (key, _dump(rep[key])))
    for hint in rep["hints"]:
        print("    -> " + hint)


def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("-m", "--manifest", help="manifest.csv dari gen_canaries.py")
    ap.add_argument("--json", help="tulis laporan lengkap ke file JSON")
    ap.add_argument("-q", "--quiet", action="store_true", help="satu baris per file")
    a = ap.parse_args()

    manifest = load_manifest(a.manifest)
    reports = []
    for path in collect(a.paths):
        rep = analyze(path, manifest)
        reports.append(rep)
        _print(rep, a.quiet)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(reports, f, indent=2, ensure_ascii=False)
        print("\nLaporan JSON: " + a.json)
    failed = sum("error" in r for r in reports)
    if failed:
        print("%d file gagal dianalisis" % failed, file=sys.stderr)


if __name__ == "__main__":
    main()
