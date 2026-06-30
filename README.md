# Fist Detector — Kepalan Tangan + Suara MP3

Program OpenCV + MediaPipe yang mendeteksi **kepalan tangan** dari webcam. Saat tangan mengepal, file MP3 akan diputar.

## Cara pakai

### 1. Install dependensi

```bash
cd hidup-jokowi
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Siapkan file suara

Letakkan file MP3 kamu di:

```
sounds/semangat.mp3
```

Atau gunakan path custom:

```bash
python fist_detector.py --sound /path/ke/lagu.mp3
```

### 3. Jalankan

```bash
python fist_detector.py
```

- Arahkan tangan ke kamera
- **Kepalkan tangan** → suara MP3 diputar
- Tekan **`q`** untuk keluar

## Opsi

| Flag | Keterangan |
|------|------------|
| `--sound PATH` | File MP3 custom |
| `--camera 0` | Indeks kamera (coba `1` jika kamera tidak muncul) |

## Catatan

- Suara hanya diputar saat transisi **tangan terbuka → kepalan** (bukan terus-menerus).
- Ada cooldown **2 detik** antar pemutaran agar tidak spam.
- Butuh kamera dan pencahayaan cukup agar deteksi tangan akurat.
- Menggunakan **MediaPipe Tasks API** (v0.10+) — model `gesture_recognizer.task` diunduh otomatis saat pertama kali dijalankan.
