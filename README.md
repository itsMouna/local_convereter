# LocalConvert 🚀
**Offline · Private · Open-Source File Converter**

## What it converts
| Category | Formats |
|---|---|
| Video | MP4, MKV, AVI, MOV, WEBM, FLV |
| Audio | MP3, WAV, AAC, FLAC, OGG, M4A |
| Images | PNG, JPG, WebP, BMP, TIFF, GIF |
| Documents → PDF | DOCX, PPTX, ODT, ODP, XLSX, ODS |
| Data | CSV ↔ JSON ↔ XML ↔ XLSX |

---

## Setup (one-time)

### 1. Install Python dependencies
```bash
pip install flask pillow pandas openpyxl lxml
```

### 2. Install FFmpeg (for video/audio)
- **Windows**: https://ffmpeg.org/download.html → add to PATH
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt install ffmpeg`

### 3. Install LibreOffice (for documents → PDF)
- **Windows/macOS**: https://www.libreoffice.org/download/
- **Linux**: `sudo apt install libreoffice`

---

## Run the app
```bash
python app.py
```
Then open your browser at **http://localhost:5000**

That's it — no internet needed, ever.

---

## How it works
```
Your file → Flask (Python) → FFmpeg / LibreOffice / Pillow → Converted file
```
Everything runs on your own CPU. No file ever leaves your computer.
