"""Fixture client mengimpor aplikasi saat dipakai, bukan saat mengumpulkan semua tes."""

import numpy as np
import pytest


@pytest.fixture
def audio_samples() -> np.ndarray:
    return np.linspace(-0.5, 0.5, 1600, dtype=np.float32)


@pytest.fixture
def sample_rate() -> int:
    return 16_000


@pytest.fixture
def transcription_segments() -> list[dict]:
    return [{"start": 0.0, "end": 0.5, "text": "Halo dunia"}]


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
