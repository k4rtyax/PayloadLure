# PayloadLure

Toolkit untuk pipeline yang memproses file upload di server (avatar, attachment, preview PDF, poster video). Toolkit ini menjawab dua hal: decoder apa saja yang terjangkau dari upload, dan tool serta versi apa yang menghasilkan output.

Semua canary adalah file valid standar berisi empat kotak warna. Sampel pemicu crash hanya ada di `lab/<slug>/`

## Isi

| File | Fungsi |
|---|---|
| `gen_canaries.py` | Membuat sekitar 108 file valid (gambar, vektor, video) dengan ID warna unik dan `manifest.csv`. Opsi `--disguise` membuat salinan berekstensi palsu. |
| `fingerprint.py` | Membaca file output server: decode ID canary beserta orientasi dan urutan kanalnya, dan jejak encoder (Lavc/Lavf, x264 SEI, tEXt ImageMagick, segmen JPEG, kualitas JPEG, exiftool). |
| `mpr/` | Modul yang dipakai kedua skrip: palet dan skema ID, pembuat canary, parser format, jejak encoder, pembaca ID. |
| `lab/<slug>/` | Lab reproduksi satu CVE: `Dockerfile` yang membangun versi rentan dengan AddressSanitizer dan sampel publik dari tracker upstream. |

## Kebutuhan

Python 3.8+ dan Pillow (`pip install pillow`). Opsional: ffmpeg/ffprobe, ImageMagick, exiftool, docker.

## Pemakaian

```bash
# Buat canary, termasuk salinan berekstensi palsu
python3 gen_canaries.py -o canaries --disguise png,jpg,mp4,mov,pdf

# Analisis file output yang diunduh dari server
python3 fingerprint.py hasil/ -m canaries/manifest.csv --json hasil.json

# Lab reproduksi CVE (ganti <slug> dengan nama folder di lab/)
docker build -t lab-<slug> lab/<slug>
docker run --rm --network none lab-<slug>
```
