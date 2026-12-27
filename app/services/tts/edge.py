import asyncio
import io
from concurrent.futures import ThreadPoolExecutor

import edge_tts
import numpy as np
import soundfile as sf

from .base import TTSProvider


class EdgeTTSService(TTSProvider):
    def __init__(self, voice: str = "id-ID-ArdiNeural"):
        self.voice = voice

    def generate_speech(self, text: str, **kwargs) -> tuple[np.ndarray, int]:
        voice = kwargs.get("voice_name") or self.voice
        speed = float(kwargs.get("speed", 1.0))

        # Cek apakah sedang berjalan di dalam event loop FastAPI (async)
        try:
            asyncio.get_running_loop()
            with ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(
                    asyncio.run, self._async_generate(text, voice, speed)
                ).result()
        except RuntimeError:
            # Tidak ada event loop aktif (dipanggil dari script sync biasa)
            return asyncio.run(self._async_generate(text, voice, speed))

    async def _async_generate(
        self, text: str, voice: str, speed: float = 1.0
    ) -> tuple[np.ndarray, int]:
        # Ubah angka speed (misal 1.2) menjadi format Edge TTS ("+20%" atau "-10%")
        rate_percent = round((speed - 1.0) * 100)
        rate_str = f"{rate_percent:+d}%"

        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate_str)

        # Simpan aliran MP3 ke buffer memori
        audio_buffer = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_buffer.write(chunk["data"])

        audio_buffer.seek(0)

        if audio_buffer.getbuffer().nbytes == 0:
            raise RuntimeError("Edge TTS tidak menghasilkan data audio")
        try:
            samples, sample_rate = sf.read(audio_buffer, dtype="int16")
        except sf.LibsndfileError as exc:
            raise RuntimeError(
                "Edge TTS mengembalikan audio yang tidak dapat dibaca"
            ) from exc
        return samples, sample_rate
