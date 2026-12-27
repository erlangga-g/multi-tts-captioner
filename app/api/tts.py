import asyncio
import logging
from io import BytesIO

import soundfile as sf
from fastapi import APIRouter, HTTPException
from starlette.responses import Response

from app.schemas.tts import TTSRequest
from app.services.tts.registry import get_tts_provider

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/generate")
async def generate_tts(request: TTSRequest):
    try:
        # Panggil service
        provider = get_tts_provider(request.provider)
        samples, sample_rate = await asyncio.to_thread(
            provider.generate_speech,
            text=request.text,
            voice_name=request.voice,
            speed=request.speed,
        )

        # Ubah numpy array menjadi format WAV di memori
        wav_buffer = BytesIO()
        sf.write(wav_buffer, samples, sample_rate, format="WAV")
        wav_buffer.seek(0)

        # Kembalikan sebagai file audio yang bisa langsung di-download/di-play
        return Response(content=wav_buffer.getvalue(), media_type="audio/wav")

    except ValueError as e:
        # Input tidak valid (misal: teks kosong, voice_name tidak terdaftar, atau speed di luar batas)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except FileNotFoundError as e:
        # File model .onnx atau file voices tidak ditemukan
        logger.exception("File model atau voice Kokoro tidak ditemukan")
        raise HTTPException(
            status_code=500, detail="Konfigurasi model TTS tidak lengkap"
        ) from e
    except (RuntimeError, sf.LibsndfileError) as e:
        # Gagal saat inferensi ONNX Runtime atau gagal encoding WAV di soundfile
        logger.exception("Gagal memproses sintesis suara atau encoding WAV")
        raise HTTPException(
            status_code=500, detail="Gagal menghasilkan file audio"
        ) from e
