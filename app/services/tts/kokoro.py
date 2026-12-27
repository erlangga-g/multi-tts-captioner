import os
from pathlib import Path
from threading import Lock

import numpy as np
from dotenv import load_dotenv
from kokoro_onnx import Kokoro

from .base import TTSProvider

# Muat file .env
load_dotenv()

# Baca dari .env, gunakan default jika tidak ada
MODEL_PATH = Path(os.getenv("KOKORO_MODEL_PATH", "./models/kokoro/kokoro-v1.0.onnx"))
VOICES_PATH = Path(os.getenv("KOKORO_VOICE_PATH", "./models/kokoro/voices-v1.0.bin"))


class KokoroService(TTSProvider):
    def __init__(
        self,
        model_path: str | Path = MODEL_PATH,
        voices_path: str | Path = VOICES_PATH,
    ):
        self.model_path = str(model_path)
        self.voices_path = str(voices_path)
        self._kokoro: Kokoro | None = None
        self._load_lock = Lock()

    def _get_kokoro(self) -> Kokoro:
        if self._kokoro is None:
            with self._load_lock:
                if self._kokoro is None:
                    self._kokoro = Kokoro(self.model_path, self.voices_path)

        return self._kokoro

    def generate_speech(
        self,
        text: str,
        voice_name: str | None = "af_heart",
        speed: float = 1.05,
        lang: str | None = None,
        **kwargs,
    ) -> tuple[np.ndarray, int]:
        """
        Menghasilkan audio nampy array dan sample rate dari teks menggunakan Kokoro-ONNX.
        """
        voice_name = voice_name or "af_heart"
        if lang is None:
            lang = "en-gb" if voice_name.startswith("b") else "en-us"

        kokoro = self._get_kokoro()
        voice_style = kokoro.get_voice_style(voice_name)

        # Panggil fungsi inti kokoro_onnx (versi 0.6.1 menggunakan create / create_timed)
        samples, sample_rate = kokoro.create(
            text, voice=voice_style, speed=speed, lang=lang
        )

        # (Opsional) Kamu bisa menyertakan post-processing RMS/Limiter di sini
        # agar API langsung mengembalikan audio yang sudah dinormalisasi volumenya.

        return samples, sample_rate


# Buat instance global/singleton agar bisa diimpor ke router API
kokoro_service = KokoroService()
