import asyncio
from uuid import uuid4

import soundfile as sf

from app.services.tts.registry import get_tts_provider
from app.services.whisper_service import whisper_service
from app.storage import get_audio_path


class ShortsService:
    async def create_content_pipeline(
        self,
        text: str,
        provider: str = "kokoro",
        voice: str | None = None,
        speed: float = 1.0,
        with_transcription: bool = True,
        language: str | None = None,
    ):
        # 1. Generate Audio via Kokoro
        tts = get_tts_provider(provider)
        samples, sample_rate = await asyncio.to_thread(
            tts.generate_speech,
            text,
            voice_name=voice,
            speed=speed,
        )

        # Simpan file fisik (tetap kita simpan untuk referensi/download user)
        result_id = uuid4()
        audio_path = get_audio_path(result_id)
        sf.write(audio_path, samples, sample_rate)

        # 2. Transkripsi hanya jika diminta
        transcription = None
        segments = None
        if with_transcription:
            efective_lang = language or ("en" if provider == "kokoro" else "id")
            segments = await asyncio.to_thread(
                whisper_service.transcribe,
                samples,
                sample_rate,
                language=efective_lang,
            )
            transcription = " ".join(seg["text"] for seg in segments)

        return {
            "result_id": str(result_id),
            "audio_url": f"/api/shorts/results/{result_id}/audio",
            "audio_path": str(audio_path),
            "transcription": transcription,  # string untuk tampilan UI
            "segments": segments,  # list of dict untuk file SRT
            "status": "success",
        }

    @staticmethod
    def format_to_str(segments: list[dict]) -> str:
        srt_content = ""
        for i, seg in enumerate(segments, 1):
            # Format: 00:00:00,000 --> 00:00:00,000
            start = f"{int(seg['start'] // 3600):02}:{int((seg['start'] % 3600) // 60):02}:{seg['start'] % 60:06.3f}".replace(
                ".", ","
            )
            end = f"{int(seg['end'] // 3600):02}:{int((seg['end'] % 3600) // 60):02}:{seg['end'] % 60:06.3f}".replace(
                ".", ","
            )
            srt_content += f"{i}\n{start} --> {end}\n{seg['text'].strip()}\n\n"
        return srt_content


shorts_service = ShortsService()
