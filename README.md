# Kokoro TTS Shorts

Project pribadi untuk membuat audio narasi dan auto-caption melalui REST API FastAPI dengan UI Streamlit. TTS mendukung Kokoro, Edge TTS, dan Piper; transkripsi dilakukan oleh Faster-Whisper.

## Status

API dan UI berjalan lokal. Ketiga provider telah diuji menghasilkan audio, dengan opsi transkripsi aktif maupun nonaktif. Smoke test provider nyata tersedia terpisah dari tes otomatis biasa.

> **Catatan:** Transkripsi adalah hasil pengenalan suara otomatis dan dapat keliru. Periksa kembali teks caption sebelum digunakan di video.

## Fitur

- Generate WAV menggunakan Kokoro, Edge TTS, atau Piper.
- Membuat transkripsi dan segments dengan Faster-Whisper bila diminta.
- Mengunggah audio untuk ditranskripsi.
- Memutar dan mengunduh hasil melalui UI Streamlit.
- Endpoint download audio hasil Shorts menggunakan ID hasil.

## Persiapan

- Python 3.12 atau lebih baru.
- `uv`.
- Model Kokoro lokal.
- Model Piper lokal jika menggunakan provider Piper.
- Koneksi internet untuk Edge TTS (Faster-Whisper juga dapat memerlukan internet saat pertama kali mengunduh model).

Pasang dependency aplikasi dan tes:

```powershell
uv sync --group dev
```

### Model dan Konfigurasi

Model tidak disimpan di Git karena ukurannya besar. Pastikan file model tersedia secara lokal.

Default path Kokoro:

```text
models/kokoro/kokoro-v1.0.onnx
models/kokoro/voices-v1.0.bin
```

Variabel lingkungan yang bisa digunakan untuk mengubah konfigurasi di `.env`:

```text
KOKORO_MODEL_PATH
KOKORO_VOICES_PATH
PIPER_MODEL_PATH
WHISPER_MODEL_DIR
```

- `PIPER_MODEL_PATH` harus menunjuk ke file model `.onnx` Piper, dengan file konfigurasi `.onnx.json` yang cocok berada di sebelahnya.
- Faster-Whisper secara default menggunakan direktori `models/faster-whisper`.
- Simpan konfigurasi lokal di `.env` dan jangan commit file tersebut.

## Menjalankan Aplikasi

Jalankan backend dari root project di terminal pertama:

```powershell
uv run uvicorn app.main:app --reload
```

Dokumentasi interaktif API (Swagger UI) tersedia di `http://127.0.0.1:8000/docs`.

Jalankan UI di terminal kedua:

```powershell
uv run streamlit run app/ui.py
```

Buka URL Streamlit yang ditampilkan di terminal (biasanya `http://localhost:8501`). UI mengakses backend pada `http://127.0.0.1:8000` di mesin yang sama.

## Endpoint API

| Method | Endpoint                                | Fungsi                                            |
| :----- | :-------------------------------------- | :------------------------------------------------ |
| `POST` | `/api/tts/generate`                     | Membuat audio WAV dari teks                       |
| `POST` | `/api/shorts/process`                   | Membuat audio Shorts, opsional dengan transkripsi |
| `GET`  | `/api/shorts/results/{result_id}/audio` | Mengunduh audio hasil Shorts                      |
| `POST` | `/api/transcription/transcribe`         | Mentranskripsi file audio yang diunggah           |

- `/api/shorts/process` menerima `with_transcription`. Jika bernilai `false`, response mengembalikan `null` untuk `transcription` dan `segments`.
- Response pipeline menyediakan `audio_url` untuk mengunduh audio melalui API, sedangkan `audio_path` adalah path lokal di mesin server.

## Pengujian (Testing)

Jalankan tes otomatis dengan mock:

```powershell
uv run pytest
```

Smoke test memanggil provider sungguhan. Jalankan hanya ketika model lokal dan koneksi internet yang diperlukan tersedia:

```powershell
$env:RUN_PROVIDER_SMOKE = "1"
uv run pytest -m smoke
Remove-Item Env:RUN_PROVIDER_SMOKE
```

## Struktur Project

```text
app/
  api/           # Endpoint FastAPI
  schemas/       # Validasi request
  services/      # Provider TTS dan layanan transkripsi
  storage/       # Penyimpanan hasil sementara
  ui.py          # UI Streamlit
models/          # Model lokal (diabaikan Git)
docs/            # Panduan provider dan transkripsi
tests/           # Unit, API, dan smoke tests
```

Hasil audio disimpan sementara di direktori temp aplikasi. Riwayat di UI hanya hidup di session Streamlit dan tidak dirancang sebagai penyimpanan permanen.

- [Panduan Kokoro TTS (English)](docs/kokoro-guide.md)
- [Panduan Edge TTS & Piper (Bahasa Indonesia)](docs/indonesian-tts-guide.md)
- [Panduan Auto-Caption Faster-Whisper](docs/auto-caption.md)
