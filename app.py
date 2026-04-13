"""
LocalConvert - Offline File Converter
Run: pip install flask pillow pandas lxml openpyxl
Also install: FFmpeg, LibreOffice (system-level)
Then: python app.py  →  open http://localhost:5000
"""

import os
import subprocess
import tempfile
import shutil
from pathlib import Path
from flask import Flask, request, jsonify, send_file, render_template_string

app = Flask(__name__)
UPLOAD_FOLDER = tempfile.mkdtemp()
OUTPUT_FOLDER = tempfile.mkdtemp()

# ── Helpers ────────────────────────────────────────────────────────────────────

def ffmpeg_convert(src: str, dst: str) -> tuple[bool, str]:
    """Audio/Video conversion via FFmpeg."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-y", "-i", src, dst],
            capture_output=True, text=True, timeout=300
        )
        return result.returncode == 0, result.stderr
    except FileNotFoundError:
        return False, "FFmpeg not found. Install it from https://ffmpeg.org/download.html"
    except subprocess.TimeoutExpired:
        return False, "Conversion timed out (>5 min)."

def libreoffice_convert(src: str, out_dir: str, fmt: str = "pdf") -> tuple[bool, str]:
    """Document conversion via LibreOffice headless."""
    try:
        result = subprocess.run(
            ["libreoffice", "--headless", "--convert-to", fmt, "--outdir", out_dir, src],
            capture_output=True, text=True, timeout=120
        )
        return result.returncode == 0, result.stderr
    except FileNotFoundError:
        return False, "LibreOffice not found. Install it from https://www.libreoffice.org/download/"
    except subprocess.TimeoutExpired:
        return False, "Conversion timed out."

def image_convert(src: str, dst: str) -> tuple[bool, str]:
    """Image conversion via Pillow."""
    try:
        from PIL import Image
        img = Image.open(src)
        ext = Path(dst).suffix.lower()
        if ext in (".jpg", ".jpeg") and img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.save(dst)
        return True, ""
    except ImportError:
        return False, "Pillow not installed. Run: pip install pillow"
    except Exception as e:
        return False, str(e)

def data_convert(src: str, dst: str) -> tuple[bool, str]:
    """Data file conversion via Pandas."""
    try:
        import pandas as pd
        src_ext = Path(src).suffix.lower()
        dst_ext = Path(dst).suffix.lower()

        if src_ext == ".csv":
            df = pd.read_csv(src)
        elif src_ext == ".json":
            df = pd.read_json(src)
        elif src_ext == ".xml":
            df = pd.read_xml(src)
        elif src_ext in (".xlsx", ".xls"):
            df = pd.read_excel(src)
        else:
            return False, f"Unsupported source format: {src_ext}"

        if dst_ext == ".csv":
            df.to_csv(dst, index=False)
        elif dst_ext == ".json":
            df.to_json(dst, orient="records", indent=2)
        elif dst_ext == ".xml":
            df.to_xml(dst, index=False)
        elif dst_ext in (".xlsx",):
            df.to_excel(dst, index=False)
        else:
            return False, f"Unsupported target format: {dst_ext}"

        return True, ""
    except ImportError:
        return False, "Pandas not installed. Run: pip install pandas openpyxl lxml"
    except Exception as e:
        return False, str(e)

# ── Conversion router ──────────────────────────────────────────────────────────

IMAGE_FMTS  = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".gif"}
AUDIO_FMTS  = {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"}
VIDEO_FMTS  = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv"}
DOC_FMTS    = {".docx", ".doc", ".odt", ".pptx", ".ppt", ".odp", ".xlsx", ".xls", ".ods"}
DATA_FMTS   = {".csv", ".json", ".xml", ".xlsx", ".xls"}

def convert(src: str, target_ext: str) -> tuple[str | None, str]:
    src_ext  = Path(src).suffix.lower()
    stem     = Path(src).stem
    dst      = os.path.join(OUTPUT_FOLDER, stem + target_ext)

    # Audio / Video
    if src_ext in AUDIO_FMTS | VIDEO_FMTS or target_ext in AUDIO_FMTS | VIDEO_FMTS:
        ok, err = ffmpeg_convert(src, dst)
        return (dst if ok else None), err

    # Images
    if src_ext in IMAGE_FMTS and target_ext in IMAGE_FMTS:
        ok, err = image_convert(src, dst)
        return (dst if ok else None), err

    # Documents → PDF
    if src_ext in DOC_FMTS and target_ext == ".pdf":
        ok, err = libreoffice_convert(src, OUTPUT_FOLDER, "pdf")
        expected = os.path.join(OUTPUT_FOLDER, stem + ".pdf")
        return (expected if ok and os.path.exists(expected) else None), err

    # Data files
    if src_ext in DATA_FMTS and target_ext in DATA_FMTS:
        ok, err = data_convert(src, dst)
        return (dst if ok else None), err

    return None, f"Conversion from {src_ext} to {target_ext} is not supported."

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    with open(os.path.join(os.path.dirname(__file__), "index.html")) as f:
        return f.read()

@app.route("/convert", methods=["POST"])
def do_convert():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    file       = request.files["file"]
    target_ext = request.form.get("target", "").strip().lower()
    if not target_ext.startswith("."):
        target_ext = "." + target_ext

    if not file.filename:
        return jsonify({"error": "Empty filename."}), 400

    # Save upload
    src_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(src_path)

    dst_path, err = convert(src_path, target_ext)

    if dst_path and os.path.exists(dst_path):
        return send_file(dst_path, as_attachment=True,
                         download_name=Path(dst_path).name)
    else:
        return jsonify({"error": err or "Conversion failed."}), 500

@app.route("/formats")
def formats():
    return jsonify({
        "image":    sorted(IMAGE_FMTS),
        "audio":    sorted(AUDIO_FMTS),
        "video":    sorted(VIDEO_FMTS),
        "document": sorted(DOC_FMTS | {".pdf"}),
        "data":     sorted(DATA_FMTS),
    })

if __name__ == "__main__":
    print("\n🚀 LocalConvert running at http://localhost:5000\n")
    app.run(debug=False, port=5000)
