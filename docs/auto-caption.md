# Auto-Caption dengan Faster-Whisper

Aplikasi memakai Faster-Whisper untuk mengubah audio menjadi teks dan segments. Caption yang dihasilkan adalah draf otomatis; periksa kembali ejaan, tanda baca, dan pemenggalan sebelum dipakai dalam video.

## Membuat Audio dan Caption Sekaligus

Gunakan `POST /api/shorts/process`:

```powershell
curl.exe -X POST `
  "http://127.0.0.1:8000/api/shorts/process" `
  -H "Content-Type: application/json" `
  -d '{"text":"Halo semuanya, selamat datang.","provider":"edge","voice":"id-ID-ArdiNeural","speed":1.0,"with_transcription":true}'
```

Response menyertakan:

- `audio_path`: path lokal di mesin backend.
- `audio_url`: endpoint download audio.
- `transcription`: gabungan teks hasil transkripsi.
- `segments`: teks beserta waktu mulai dan akhir tiap segmen.
- `status`: status pipeline.

Untuk membuat audio tanpa transkripsi, kirim `"with_transcription": false` (field `transcription` dan `segments` akan bernilai `null`). Pipeline Shorts secara otomatis menggunakan bahasa transkripsi `en` untuk Kokoro dan `id` untuk Edge serta Piper, kecuali parameter `language` ditentukan secara eksplisit di service.

## Mentranskripsi File Audio yang Sudah Ada

Gunakan `POST /api/transcription/transcribe` dengan multipart upload:

```powershell
curl.exe -X POST `
  "http://127.0.0.1:8000/api/transcription/transcribe" `
  -F "file=@.\audio.wav"
```

Endpoint ini menerima file audio upload dan mengembalikan `text` serta `segments`. Model Faster-Whisper akan diunduh saat pertama kali digunakan dan disimpan di `models/faster-whisper` secara default.

## Mengunduh Audio Pipeline

Jika response Shorts menyediakan `audio_url`, gabungkan path tersebut dengan alamat backend. Contoh di PowerShell setelah menyimpan response ke variabel `$result`:

```powershell
Invoke-WebRequest `
  -Uri "http://127.0.0.1:8000$($result.audio_url)" `
  -OutFile ".\shorts.wav"
```

## Catatan Akurasi

Whisper dapat keliru mengenali nama, istilah teknis, atau pelafalan tertentu. Jika caption dipakai untuk publikasi, dengarkan audio sambil mengoreksi hasil transkripsi terlebih dahulu.
