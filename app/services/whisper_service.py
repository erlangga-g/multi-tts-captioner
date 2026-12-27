import logging
import os
from math import gcd
from pathlib import Path
from threading import Lock

import numpy as np
from dotenv import load_dotenv
from faster_whisper import WhisperModel
from scipy.signal import resample_poly

load_dotenv()

logger = logging.getLogger(__name__)

# Path lokal di dalam project untuk menyimpan model
PROJECT_ROOT = Path(__file__).resolve().parents[2]
_whisper_model_dir = Path(
    os.getenv("WHISPER_MODEL_DIR", "models/faster-whisper")
).expanduser()

if not _whisper_model_dir.is_absolute():
    _whisper_model_dir = PROJECT_ROOT / _whisper_model_dir
MODEL_DIR = _whisper_model_dir.resolve()
MODEL_DIR.mkdir(parents=True, exist_ok=True)
WHISPER_SAMPLE_RATE = 16_000


def prepare_audio(audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
    if sample_rate <= 0:
        raise ValueError("Sample rate harus lebih besar dari 0")

    audio = np.asarray(audio_data)

    if audio.size == 0:
        raise ValueError("Audio kosong")

    if audio.ndim not in (1, 2):
        raise ValueError("Audio harus mono atau stereo")

    # Soundfile biasanya membaca stereo sebagai (jumlah_frame, jumlah_channel).
    # Ubah int16 menjadi float32 ternormalisasi sebelum mencampur channel.
    if np.issubdtype(audio.dtype, np.integer):
        limits = np.iinfo(audio.dtype)
        scale = max(abs(limits.min), limits.max)
        audio = audio.astype(np.float32) / scale
    else:
        # Misalnya output Kokoro atau hasil sf.read(dtype="float32").
        audio = audio.astype(np.float32, copy=False)

    if audio.ndim == 2:
        audio = audio.mean(axis=1, dtype=np.float32)

    if not np.isfinite(audio).all():
        raise ValueError("Audio mengandung nilai non-finite")

    # Pastikan rentang yang diberikan ke Whisper wajar.
    audio = np.clip(audio, -1.0, 1.0)

    if sample_rate != WHISPER_SAMPLE_RATE:
        divisor = gcd(sample_rate, WHISPER_SAMPLE_RATE)
        audio = resample_poly(
            audio,
            up=WHISPER_SAMPLE_RATE // divisor,
            down=sample_rate // divisor,
        ).astype(np.float32)

    return np.ascontiguousarray(audio, dtype=np.float32)


class WhisperService:
    def __init__(
        self,
        model_size: str = "small",
        model_dir: str | Path = MODEL_DIR,
    ):
        # Hanya simpan konfigurasi; belum memuat WhisperModel ke RAM saat import
        self.model_size = model_size
        self.model_dir = str(model_dir)
        self._model: WhisperModel | None = None
        self._load_lock = Lock()

    def _get_model(self) -> WhisperModel:
        # Model baru dimuat sekali saat transcribe() pertama kali dipanggil
        if self._model is None:
            with self._load_lock:
                if self._model is None:
                    self._model = WhisperModel(
                        self.model_size,
                        device="cpu",
                        compute_type="int8",
                        download_root=self.model_dir,
                    )
        return self._model

    def transcribe(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        language: str | None = None,
    ) -> list[dict]:
        audio = prepare_audio(audio_data, sample_rate)
        model = self._get_model()
        try:
            segments, _ = model.transcribe(
                audio,
                beam_size=5,
                language=language,
            )
            result = []
            for segment in segments:
                result.append(
                    {
                        "start": float(segment.start),
                        "end": float(segment.end),
                        "text": segment.text.strip(),
                    }
                )
            return result
        except (ValueError, RuntimeError):
            logger.exception("Gagal melakukan transkripsi audio")
            raise


whisper_service = WhisperService()
