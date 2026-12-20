"""Metadata dan frame lewat exiftool, ffprobe, ffmpeg."""
import json
import os
import subprocess
import tempfile

from PIL import Image

from .tools import which

EXIF_KEYS = {"Software", "Comment", "Encoder", "HandlerVendorID", "CompressorName",
             "ProfileDescription", "ProfileCreator", "Creator", "Producer", "CreatorTool",
             "JFIFVersion", "ColorTransform", "WriterName", "ReaderName", "XMPToolkit"}
TIMEOUT = 30


def _json_output(cmd):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=TIMEOUT)
        return json.loads(r.stdout.decode("utf-8", "replace"))
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None


def exiftool_meta(path):
    """Tag exiftool yang menunjuk ke tool pembuat."""
    tool = which("exiftool")
    data = _json_output([tool, "-j", "-G0", "-a", os.path.abspath(path)]) if tool else None
    if not data:
        return {}
    return {k.split(":")[-1]: v for k, v in data[0].items() if k.split(":")[-1] in EXIF_KEYS}


def ffprobe_info(path):
    """Tag container dan ringkasan stream."""
    tool = which("ffprobe")
    data = _json_output([tool, "-v", "error", "-show_format", "-show_streams", "-of", "json",
                         os.path.abspath(path)]) if tool else None
    if not data:
        return {}
    return {"format_tags": data.get("format", {}).get("tags", {}),
            "streams": [{"codec": s.get("codec_name"), "w": s.get("width"), "h": s.get("height"),
                         "pix_fmt": s.get("pix_fmt"), "tags": s.get("tags", {})}
                        for s in data.get("streams", [])]}


def ffmpeg_frame(path):
    """Frame pertama sebagai gambar RGB, atau None."""
    tool = which("ffmpeg")
    if not tool:
        return None
    with tempfile.TemporaryDirectory(prefix="mpr-") as tmp:
        out = os.path.join(tmp, "frame.png")
        try:
            r = subprocess.run([tool, "-v", "error", "-y", "-i", os.path.abspath(path), "-frames:v", "1", out],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TIMEOUT)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if r.returncode != 0 or not os.path.exists(out) or not os.path.getsize(out):
            return None
        with Image.open(out) as im:
            return im.convert("RGB")
