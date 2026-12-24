## Cara Menjalankan

- **Siapkan Alat:** Pastikan **Python 3** (centang *Add Python to PATH* saat instalasi) dan **FFmpeg** (pasang via PowerShell dengan `winget install Gyan.FFmpeg`, lalu buka ulang PowerShell) sudah terpasang.
- **Unduh Proyek:** Klik **Code > Download ZIP** (lalu ekstrak) atau jalankan `git clone https://github.com/febiano-ap/christmas-eve-procedural.git` dan masuk ke foldernya.
- **Instal Library:** Jalankan `pip install numpy pillow` di terminal/PowerShell dalam folder proyek.
- **Jalankan Kode:** Eksekusi secara berurutan:
  - `python music.py` untuk membuat audio (`audio.wav`).
  - `python scene.py` untuk membuat gambar *preview*.
  - `python film.py` untuk merender video penuh 30 detik (`output.mp4`).
