# PRD: Animasi Vertikal Prosedural — Christmas Eve

## Tujuan
Membuat video vertikal looping 30 detik (1080x1920, 30 fps) bergaya dot-matrix
dengan panel kode Python yang bergulir (scrolling) di bagian bawah, meniru
arsitektur 3D ray-caster dan sintesis audio di folder `referensi/film/`.

## Tema & Adegan Visual
- Ruangan: Ruang tamu hangat di malam Natal (sudut pandang 3/4), resolusi render 270x300 lalu diperbesar 4x dengan efek dot-matrix, bloom, dan grain.
- Objek utama: Perapian batu menyala, pohon Natal dengan bintang dan 88 lampu hias (fairy lights), jendela bersalju dengan lampu jalan di luar, kursi dengan selimut rajut, meja kecil dengan cokelat panas, dan kucing tabby tidur pulas di karpet.
- Alur Visual (30 detik):
  - 0–10 detik: Mulai gelap. Satu percikan cahaya berjalan menyusuri untaian lampu, menyalakan bohlam satu per satu sesuai ketukan nada.
  - 10–24 detik: Bintang pohon menyala, api perapian membesar menerangi ruangan, lampu berkelap-kelip mengikuti musik, salju turun, kucing bernapas pelan dan telinganya sesekali berkedut saat kayu meletup.
  - 24–30 detik: Tempo melambat, lampu padam satu per satu kembali ke gelap gulita agar looping mulus.

## Spesifikasi Audio (`music.py`)
- Lagu: "We Wish You a Merry Christmas" (public domain).
- Instrumen: Music box (dentingan tine logam dengan harmonik cerah dan reverb ruangan hangat) + nada bass lembut di ketukan awal (downbeat).
- Ambience: Suara gemeretak api perapian halus (low breath & dry pops) yang makin terasa hangat mulai detik ke-10.
- Format: 44.1 kHz, 16-bit stereo, pure NumPy + wave, durasi tepat 30 detik dengan teknik tail-folding agar looping tanpa putus, tanpa clipping.

## Aturan Pengerjaan
1. Gunakan vectorized NumPy dan baking cahaya statis sekali di awal agar render cepat.
2. Kerjakan bertahap: `music.py` -> 5 gambar preview (`scene.py`) -> revisi -> video penuh (`film.py`).