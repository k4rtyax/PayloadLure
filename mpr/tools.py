"""Pencarian dan pemanggilan tool eksternal."""
import os
import shutil
import subprocess
import sys


def which(*names):
    """Path tool pertama yang ditemukan, atau None."""
    for name in names:
        path = shutil.which(name)
        if path:
            return path
    return None


def magick():
    """Path ImageMagick, atau None."""
    if os.name == "nt":
        return which("magick")
    return which("magick", "convert")


def run(cmd, timeout=120):
    """Jalankan perintah; kembalikan (berhasil, ekor stderr)."""
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    return r.returncode == 0, r.stderr.decode("utf-8", "replace")[-300:]


def utf8_stdio():
    """Paksa stdout/stderr ke UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
