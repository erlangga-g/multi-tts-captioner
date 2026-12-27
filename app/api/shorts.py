import logging
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from app.services.shorts_service import shorts_service
from app.storage import get_audio_path

logger = logging.getLogger(__name__)
router = APIRouter()


class ShortsRequest(BaseModel):
    text: str = Field(min_length=1)
    provider: Literal["kokoro", "edge", "piper"] = "kokoro"
    voice: str | None = None
    speed: float = Field(1.0, ge=0.5, le=2.0)
    with_transcription: bool = True

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Teks tidak boleh kosong")
        return value


@router.post("/process")
async def process_shorts(request: ShortsRequest):
    try:
        # Panggil orchestrator (ShortService)
        result = await shorts_service.create_content_pipeline(
            text=request.text,
            provider=request.provider,
            voice=request.voice,
            speed=request.speed,
            with_transcription=request.with_transcription,
        )
        return result
    except ValueError as e:
        # Input tidak valid (teks kosong, voice_name tidak terdaftar, dll)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except FileNotFoundError as e:
        # Model .onnx, file voices, atau Whisper CLI tidak ditemukan
        logger.exception("Konfirmasi model tidak lengkap")
        raise HTTPException(
            status_code=500, detail="Konfigurasi model tidak lengkap"
        ) from e
    except Exception as e:
        logger.exception("Gagal memproses pipeline shorts")
        raise HTTPException(status_code=500, detail=f"Pipeline gagal: {e!s}")


@router.get("/results/{result_id}/audio")
def download_shorts_audio(result_id: UUID):
    audio_path = get_audio_path(result_id)

    if not audio_path.is_file():
        raise HTTPException(status_code=404, detail="Audio tidak ditemukan")

    return FileResponse(
        path=audio_path,
        media_type="audio/wav",
        filename=f"{result_id}.wav",
    )
