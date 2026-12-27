from pathlib import Path

import numpy as np
from piper_tts import PiperVoice, SynthesisConfig

from .base import TTSProvider


class PiperService(TTSProvider):
    def __init__(
        self,
        model_path: str | Path,
        config_path: str | Path | None = None,
    ):
        # Load voice saat inisialisasi
        model_file = Path(model_path)
        cfg_file = Path(config_path) if config_path else Path(f"{model_file}.json")
        self.voice = PiperVoice.load(model_file, config_path=str(cfg_file))

    def generate_speech(self, text: str, **kwargs) -> tuple[np.ndarray, int]:
        # voice.synthesize() menghasilkan iterator objek AudioChunk per kalimat
        speed = float(kwargs.get("speed") or 1.0)
        if speed <= 0:
            raise ValueError("Speed harus lebih dari 0")

        syn_config = SynthesisConfig(length_scale=1.0 / speed)

        chunks = [
            chunk.audio_int16_bytes for chunk in self.voice.synthesize(text, syn_config)
        ]

        # Konversi bytes PCM ke numpy array (int16)
        samples = np.frombuffer(b"".join(chunks), dtype=np.int16)
        return samples, self.voice.config.sample_rate
