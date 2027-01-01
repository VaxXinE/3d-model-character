# Arya, model karakter 3D

Karakter orisinal (perempuan dewasa, 25 tahun) untuk pembawa konten video vertikal 9:16, lengkap dengan viewer real-time di browser.

![Preview Arya](docs/preview.jpg)

Presenter berita yang berbicara dari audio ada di [`presenter/`](presenter/README.md).

## Jalankan

```bash
python3 -m http.server 8000
```

Buka `http://localhost:8000`. Perlu internet karena three.js dimuat dari CDN. Tombol simpan foto/video hanya muncul di versi artifact claude.ai.

## Fitur

| Fitur | Letak di viewer |
| --- | --- |
| Wireframe overlay, rangka tulang | Tampilan |
| UV checker, tangent-space normal, roughness GGX, AO | Tampilan |
| Linear blend skinning (55 tulang) + tampilan bobot | Tampilan > Bobot tulang |
| Two-bone IK tangan dan kaki, bisa digeser | Pose > Titik IK |
| 17 blendshape wajah, 8 ekspresi | Wajah |
| Three-point lighting, PCF shadow mapping | Cahaya |
| Depth of field, fokus otomatis di mata | Kamera |

## Isi repo

- `arya-web.glb`: model (sekitar 213 ribu segitiga, rig, blendshape, tekstur). Bisa diimpor ke Blender.
- `index.html`, `app.js`: viewer.
- `pipeline/`: skrip Python yang membuat model dari base mesh.

## Build ulang model

```bash
git clone --depth 1 https://github.com/makehumancommunity/mpfb2
pip install -r requirements.txt
for f in build assets hair export; do python pipeline/$f.py; done
```

## Keterbatasan

Kulit dan rambut dibuat prosedural (rambut = kartu tekstur), jadi belum setara MetaHuman. Lip-sync dari audio belum ada.

## Kredit

Base mesh, target bentuk, ekspresi, dan bobot rig berasal dari [MPFB](https://github.com/makehumancommunity/mpfb2) / MakeHuman, dengan aset berlisensi CC0. Viewer memakai [three.js](https://github.com/mrdoob/three.js) (MIT).
