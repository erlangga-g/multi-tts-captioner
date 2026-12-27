# Panduan TTS Bahasa Indonesia (Edge TTS & Piper)

Selain Kokoro untuk bahasa Inggris, aplikasi ini mendukung dua provider TTS untuk Bahasa Indonesia: **Edge TTS** (online, intonasi paling natural) dan **Piper TTS** (offline lokal menggunakan model VITS ONNX).

## 1. Edge TTS (Online Gratis)

Edge TTS terhubung ke layanan neural Microsoft Edge sehingga tidak memerlukan file model lokal, API key, maupun beban CPU/RAM tambahan.

### Pilihan Voice Tersedia

- `id-ID-GadisNeural`: Perempuan — intonasi natural dan ramah.
- `id-ID-ArdiNeural`: Laki-laki — suara tegas dan jernih.

### Contoh Pemanggilan API

```powershell
curl.exe -X POST `
  "http://127.0.0" `
  -H "Content-Type: application/json" `
  -d '{"text":"Tahukah kamu, otak tetap bekerja saat kita tertidur lelap?","provider":"edge","voice":"id-ID-GadisNeural","speed":1.0,"with_transcription":true}'
```

- **Catatan:** Membutuhkan koneksi internet yang stabil dan tidak disarankan mengirim ratusan permintaan secara bersamaan agar terhindar dari pembatasan sementara server.

## 2. Piper TTS (Offline Lokal)

Piper adalah mesin TTS ringan berbasis ONNX yang berjalan 100% offline di CPU tanpa koneksi internet.

### Persiapan File Model

Karena ukuran file model tidak disimpan di Git, unduh model Bahasa Indonesia resmi (`id_ID-news_tts-medium`) dari Hugging Face (`rhasspy/piper-voices`) dan simpan dua file berikut di folder `models/piper/`:

- `models/piper/id_ID-news_tts-medium.onnx`
- `models/piper/id_ID-news_tts-medium.onnx.json`

Pastikan variabel lingkungan di `.env` sudah diarahkan ke file model tersebut:

```env
PIPER_MODEL_PATH=./models/piper/id_ID-news_tts-medium.onnx
```

### Contoh Pemanggilan API

```powershell
curl.exe -X POST `
  "http://127.0.0" `
  -H "Content-Type: application/json" `
  -d '{"text":"Pengujian suara bahasa Indonesia secara luring menggunakan model Piper.","provider":"piper","voice":"id_ID-news_tts-medium","speed":1.0,"with_transcription":true}'
```

- **Catatan:** Model Piper baru dimuat ke RAM saat pertama kali dipilih (_lazy loading_). Pengaturan `speed` otomatis diterjemahkan menjadi `length_scale = 1.0 / speed`.
