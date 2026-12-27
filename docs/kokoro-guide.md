# Panduan Kokoro TTS

Kokoro adalah provider TTS lokal untuk teks bahasa Inggris. Di project ini, Kokoro digunakan melalui UI Streamlit atau endpoint FastAPI.

## File Model

Default file model:

- `models/kokoro/kokoro-v1.0.onnx`
- `models/kokoro/voices-v1.0.bin`

Path dapat diubah melalui variabel `KOKORO_MODEL_PATH` dan `KOKORO_VOICES_PATH` di `.env`. File model tidak disimpan di Git.

## Menggunakan Kokoro Lewat Streamlit

Jalankan backend dan UI di dua terminal terpisah:

```powershell
uv run uvicorn app.main:app --reload
```

```powershell
uv run streamlit run app/ui.py
```

Di UI, pilih provider **Kokoro**, lalu atur voice, speed, dan opsi auto-caption. Voice `af_` dan `am_` ditujukan untuk American English, sedangkan `bf_` dan `bm_` untuk British English. Jika voice tidak diisi, Kokoro menggunakan `af_heart` sebagai default.

## Menggunakan API

Endpoint TTS langsung mengembalikan file audio WAV:

```powershell
curl.exe -X POST `
  "http://127.0.0.1:8000/api/tts/generate" `
  -H "Content-Type: application/json" `
  -d '{"text":"This is a Kokoro test.","provider":"kokoro","voice":"bf_emma","speed":1.0}'
```

Untuk menjalankan pipeline Shorts beserta auto-caption:

```powershell
curl.exe -X POST `
  "http://127.0.0.1:8000/api/shorts/process" `
  -H "Content-Type: application/json" `
  -d '{"text":"This is a Kokoro test.","provider":"kokoro","voice":"bf_emma","speed":1.0,"with_transcription":true}'
```

Voice yang diawali huruf `b` otomatis diproses dengan `en-gb`, sedangkan voice Kokoro lainnya memakai `en-us`.

## Pengaturan Speed

API menerima nilai speed antara `0.5` hingga `2.0`, sementara UI Streamlit menyediakan rentang `0.7` sampai `1.5`:

- **Di bawah `1.0`:** bicara lebih lambat.
- **`1.0`:** kecepatan normal.
- **Di atas `1.0`:** bicara lebih cepat.

## Pemilihan Voice

Pola nama voice umum:

- `af_` / `am_`: American English (Female / Male).
- `bf_` / `bm_`: British English (Female / Male).

Kokoro bukan model _voice-cloning_ atau desain suara berbasis prompt. Pemilihan preset hanya menggunakan karakter suara yang tersedia di dalam file `voices-v1.0.bin`.
