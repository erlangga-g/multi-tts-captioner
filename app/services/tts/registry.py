import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

from app.services.tts.base import TTSProvider
from app.services.tts.edge import EdgeTTSService
from app.services.tts.kokoro import kokoro_service
from app.services.tts.piper import PiperService

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[3]

ProviderName = Literal["kokoro", "edge", "piper"]


@lru_cache(maxsize=3)
def get_tts_provider(name: ProviderName) -> TTSProvider:
    if name == "kokoro":
        return kokoro_service

    if name == "edge":
        return EdgeTTSService()

    if name == "piper":
        model_path = os.getenv("PIPER_MODEL_PATH")
        if not model_path:
            raise ValueError("PIPER_MODEL_PATH belum dikonfigurasi")

        piper_path = Path(model_path).expanduser()
        if not piper_path.is_absolute():
            piper_path = PROJECT_ROOT / piper_path

        piper_path = piper_path.resolve()
        if not piper_path.is_file():
            raise FileNotFoundError(f"Model Piper tidak ditemukan: {piper_path}")

        return PiperService(str(piper_path))

    raise ValueError(f"Provider TTS tidak dikenal: {name}")
