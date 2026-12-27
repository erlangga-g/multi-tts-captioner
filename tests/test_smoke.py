"""Test ini benar-benar menjalankan provider. Secara default tes akan dilewati; untuk menjalankanny set RUN_PROVIDER_SMOKE=1"""

import os

import numpy as np
import pytest

from app.services.tts.registry import get_tts_provider

pytestmark = pytest.mark.smoke

RUN_PROVIDER_SMOKE = os.getenv("RUN_PROVIDER_SMOKE") == "1"


@pytest.mark.skipif(
    not RUN_PROVIDER_SMOKE,
    reason="Set RUN_PROVIDER_SMOKE=1 untuk menjalankan test provider sungguhan",
)
@pytest.mark.parametrize(
    ("provider_name", "text", "voice"),
    [
        ("kokoro", "This is a Kokoro smoke test.", "af_heart"),
        ("edge", "Ini adalah tes suara Edge.", "id-ID-ArdiNeural"),
        ("piper", "Ini adalah tes suara Piper.", None),
    ],
)
def test_real_provider_generates_audio(provider_name, text, voice):
    provider = get_tts_provider(provider_name)

    kwargs = {"speed": 1.0}
    if voice is not None:
        kwargs["voice_name"] = voice

    samples, sample_rate = provider.generate_speech(text, **kwargs)

    assert isinstance(samples, np.ndarray)
    assert samples.size > 0
    assert np.isfinite(samples).all()
    assert sample_rate > 0
