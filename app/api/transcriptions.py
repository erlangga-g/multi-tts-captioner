import asyncio
import logging

import soundfile as sf
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.whisper_service import whisper_service
from app.storage import get_temp_path

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):  # noqa: B008
    if file.filename is None:
        raise HTTPException(status_code=400, detail="Nama file tidak boleh kosong")

    temp_file = get_temp_path(file.filename)

    try:
        # 1. Tulis file upload secara non-blocking lewat thread pool
        def _write_upload() -> None:
            with open(temp_file, "wb") as buffer:
                buffer.write(file.file.read())

        await asyncio.to_thread(_write_upload)

        # 2. Baca file audio menjadi array NumPy float32 (non-blocking)
        samples, sample_rate = await asyncio.to_thread(
            sf.read,
            temp_file,
            dtype="float32",
            always_2d=False,
        )
        # 3. Jalankan transkripsi Whisper di thread terpisah agar server tidak freeze
        segments = await asyncio.to_thread(
            whisper_service.transcribe,
            samples,
            sample_rate,
        )
        transcription = " ".join(segment["text"] for segment in segments)

        return {
            "filename": file.filename,
            "text": transcription,
            "segments": segments,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except FileNotFoundError as e:
        logger.exception("Whisper CLI atau model tidak ditemukan")
        raise HTTPException(
            status_code=500, detail="Konfigurasi Whisper tidak lengkap"
        ) from e
    except Exception as e:
        logger.exception("Gagal transkripsi audio")
        raise HTTPException(
            status_code=500, detail="Gagal memproses transkripsi"
        ) from e
    finally:
        # Bersihkan file temp (non-blocking)
        def _cleanup() -> None:
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception:
                logger.exception("Gagal menghapus file temp %s", temp_file)

        await asyncio.to_thread(_cleanup)
