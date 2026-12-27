import tempfile
from pathlib import Path
from uuid import UUID

# Folder temp untuk file upload yang akan ditranskripsi
TEMP_DIR = Path(tempfile.gettempdir()) / "kokoro_tts_shorts"
TEMP_DIR.mkdir(parents=True, exist_ok=True)


def get_temp_path(filename: str) -> Path:
    """Mengembalikan path temporary file di folder temp aplikasi."""
    return TEMP_DIR / filename


def get_audio_path(result_id: UUID) -> Path:
    "Path audio Shorts yang namanya ditentukan oleh UUID"
    return TEMP_DIR / f"shorts_{result_id}.wav"
