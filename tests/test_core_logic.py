"""Tes pemrosesan audio, lazy loading, adapter masing-masing provider, dan registry. Semua model/layanan provider di-mock, jadi tes ini tdak memerlukan model lokal atau internet."""

import numpy as np
import pytest

import app.services.tts.edge as edge_module
import app.services.tts.kokoro as kokoro_module
import app.services.tts.piper as piper_module
import app.services.whisper_service as whisper_module
from app.services.tts import registry


@pytest.fixture(autouse=True)
def clear_provider_cache():
    registry.get_tts_provider.cache_clear()
    yield
    registry.get_tts_provider.cache_clear()


def assert_valid_audio(samples: np.ndarray, sample_rate: int) -> None:
    assert isinstance(samples, np.ndarray)
    assert samples.size > 0
    assert np.isfinite(samples).all()
    assert sample_rate > 0


def test_prepare_audio_normalizes_int16():
    result = whisper_module.prepare_audio(
        np.array([-32768, 0, 32767], dtype=np.int16),
        sample_rate=16_000,
    )

    assert result.dtype == np.float32
    assert result[0] == pytest.approx(-1.0)
    assert result[1] == pytest.approx(0.0)
    assert result[2] == pytest.approx(32767 / 32768)


def test_prepare_audio_downmixes_stereo():
    stereo = np.array(
        [[1.0, -1.0], [0.25, 0.75]],
        dtype=np.float32,
    )

    result = whisper_module.prepare_audio(stereo, sample_rate=16_000)

    np.testing.assert_allclose(result, np.array([0.0, 0.5], dtype=np.float32))


def test_prepare_audio_resamples_24khz_to_16khz():
    audio_24khz = np.linspace(0.0, 0.5, 2400, dtype=np.float32)

    result = whisper_module.prepare_audio(audio_24khz, sample_rate=24_000)

    assert result.dtype == np.float32
    assert result.shape == (1600,)


@pytest.mark.parametrize(
    ("audio", "sample_rate"),
    [
        (np.array([], dtype=np.float32), 16_000),
        (np.array([0.1], dtype=np.float32), 0),
        (np.zeros((1, 1, 1), dtype=np.float32), 16_000),
    ],
)
def test_prepare_audio_rejects_invalid_input(audio, sample_rate):
    with pytest.raises(ValueError):
        whisper_module.prepare_audio(audio, sample_rate)


def test_kokoro_loads_lazily_and_reuses_model(monkeypatch):
    loaded = []
    generated = []
    expected_samples = np.array([0.1, 0.2], dtype=np.float32)

    class FakeKokoro:
        def __init__(self, model_path, voices_path):
            loaded.append((model_path, voices_path))

        def get_voice_style(self, voice_name):
            return f"style:{voice_name}"

        def create(self, text, *, voice, speed, lang):
            generated.append((text, voice, speed, lang))
            return expected_samples, 24_000

    monkeypatch.setattr(kokoro_module, "Kokoro", FakeKokoro)

    service = kokoro_module.KokoroService("model.onnx", "voices.bin")

    # Service construction must not load the model.
    assert loaded == []

    samples, sample_rate = service.generate_speech(
        "Hello",
        voice_name="af_heart",
        speed=1.1,
    )
    service.generate_speech("Again", voice_name="af_heart")

    assert len(loaded) == 1
    assert generated[0] == ("Hello", "style:af_heart", 1.1, "en-us")
    assert_valid_audio(samples, sample_rate)


def test_edge_passes_voice_and_speed_to_edge_tts(monkeypatch):
    calls = []
    expected_samples = np.array([100, -100], dtype=np.int16)

    class FakeCommunicate:
        def __init__(self, *, text, voice, rate):
            calls.append((text, voice, rate))

        async def stream(self):
            yield {"type": "metadata", "data": b""}
            yield {"type": "audio", "data": b"fake-mp3"}

    def fake_read(audio_buffer, *, dtype):
        assert audio_buffer.getvalue() == b"fake-mp3"
        assert dtype == "int16"
        return expected_samples, 24_000

    monkeypatch.setattr(edge_module.edge_tts, "Communicate", FakeCommunicate)
    monkeypatch.setattr(edge_module.sf, "read", fake_read)

    service = edge_module.EdgeTTSService()
    samples, sample_rate = service.generate_speech(
        "Halo",
        voice_name="id-ID-GadisNeural",
        speed=1.2,
    )

    assert calls == [("Halo", "id-ID-GadisNeural", "+20%")]
    assert_valid_audio(samples, sample_rate)


def test_piper_converts_speed_and_audio_bytes(monkeypatch):
    calls = []
    expected_samples = np.array([100, -100, 200], dtype=np.int16)

    class FakeSynthesisConfig:
        def __init__(self, *, length_scale):
            self.length_scale = length_scale

    class FakeVoice:
        config = type("Config", (), {"sample_rate": 22_050})()

        def synthesize(self, text, syn_config):
            calls.append((text, syn_config.length_scale))
            chunk = type(
                "AudioChunk",
                (),
                {"audio_int16_bytes": expected_samples.tobytes()},
            )()
            return [chunk]

    class FakePiperVoice:
        @classmethod
        def load(cls, model_path, *, config_path):
            calls.append((str(model_path), config_path))
            return FakeVoice()

    monkeypatch.setattr(piper_module, "PiperVoice", FakePiperVoice)
    monkeypatch.setattr(piper_module, "SynthesisConfig", FakeSynthesisConfig)

    service = piper_module.PiperService("voice.onnx")
    samples, sample_rate = service.generate_speech("Halo", speed=1.25)

    assert calls[0] == ("voice.onnx", "voice.onnx.json")
    assert calls[1] == ("Halo", pytest.approx(0.8))
    np.testing.assert_array_equal(samples, expected_samples)
    assert_valid_audio(samples, sample_rate)


def test_whisper_loads_lazily_and_uses_compute_type(monkeypatch, audio_samples):
    loaded = []
    transcribe_calls = []

    class FakeWhisperModel:
        def __init__(
            self,
            model_size,
            *,
            device,
            compute_type,
            download_root,
        ):
            loaded.append((model_size, device, compute_type, download_root))

        def transcribe(self, audio, *, beam_size, language):
            transcribe_calls.append((audio, beam_size, language))
            segment = type(
                "Segment",
                (),
                {"start": 0.0, "end": 0.5, "text": " Halo dunia "},
            )()
            return iter([segment]), None

    monkeypatch.setattr(whisper_module, "WhisperModel", FakeWhisperModel)

    service = whisper_module.WhisperService(
        model_size="small",
        model_dir="fake-model-dir",
    )

    assert loaded == []

    segments = service.transcribe(
        audio_samples,
        sample_rate=16_000,
        language="id",
    )

    assert loaded == [("small", "cpu", "int8", "fake-model-dir")]
    assert segments == [{"start": 0.0, "end": 0.5, "text": "Halo dunia"}]
    assert transcribe_calls[0][1:] == (5, "id")


def test_registry_returns_configured_providers(monkeypatch, tmp_path):
    fake_kokoro = object()
    fake_edge = object()
    fake_piper = object()

    model_path = tmp_path / "voice.onnx"
    model_path.write_bytes(b"fake model")

    monkeypatch.setattr(registry, "kokoro_service", fake_kokoro)
    monkeypatch.setattr(registry, "EdgeTTSService", lambda: fake_edge)
    monkeypatch.setattr(
        registry,
        "PiperService",
        lambda path: fake_piper,
    )
    monkeypatch.setenv("PIPER_MODEL_PATH", str(model_path))

    assert registry.get_tts_provider("kokoro") is fake_kokoro
    assert registry.get_tts_provider("edge") is fake_edge
    assert registry.get_tts_provider("piper") is fake_piper


def test_registry_rejects_piper_without_model_path(monkeypatch):
    monkeypatch.delenv("PIPER_MODEL_PATH", raising=False)

    with pytest.raises(ValueError, match="PIPER_MODEL_PATH"):
        registry.get_tts_provider("piper")


def test_registry_rejects_missing_piper_model(monkeypatch, tmp_path):
    missing_model = tmp_path / "missing.onnx"
    monkeypatch.setenv("PIPER_MODEL_PATH", str(missing_model))

    with pytest.raises(FileNotFoundError, match="Model Piper tidak ditemukan"):
        registry.get_tts_provider("piper")


def test_registry_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Provider TTS tidak dikenal"):
        registry.get_tts_provider("unknown")
