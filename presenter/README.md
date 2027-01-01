# Presenter virtual

Presenter berita dari gambar referensi. Gerak bibir mengikuti file audio apa pun (MP3/WAV), ditambah kedip, gerak kepala, alis, dan napas. Semua berjalan di browser, tanpa server AI.

## Jalankan

```bash
cd presenter && python3 -m http.server 8000
```

Buka `http://localhost:8000`, pilih **Ganti audio**, lalu **Rekam dan simpan video**.

## Render MP4 dari terminal

```bash
npm i playwright && npx playwright install chromium   # sekali saja, ffmpeg juga harus terpasang
node render.mjs assets/contoh-putri.mp3 hasil.mp4 --view 9:16 --name "Putri" --role "Presenter virtual"
```

Format: `9:16`, `3:4`, `1:1`, `16:9`.

## Isi

- `lipsync.js`: audio ke bentuk mulut (energi dan formant LPC), tanpa transkrip.
- `presenter.js`: shader WebGL yang menggerakkan foto.
- `caption.js`, `index.html`: nama di layar dan halaman pemutar.
- `tools/build_assets.py`: membuat `assets/` dari foto utama dan lembar pose (`pip install mediapipe opencv-contrib-python-headless`). Skrip memakai model MediaPipe [face.task](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task) dan [seg.tflite](https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite). Potongan panel gigi dipatok ke lembar 1536x1024 dengan panel senyum di tengah bawah.

## Keterbatasan

- Kepala hanya bergerak beberapa derajat dan tangan diam, karena sumbernya satu foto.
- Bentuk mulut ditebak dari bunyi, bukan dari teks, jadi huruf yang mirip bisa tampak sama.
