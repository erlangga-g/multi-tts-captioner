"""Test kontrak tiga endpoint menggunakan service tiruan. Audio upload transripsi tetap WAV valid, tetapi transaksinya di-mock."""

from io import BytesIO
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
import soundfile as sf

import app.api.shorts as shorts_api
import app.api.transcriptions as transcriptions_api
import app.api.tts as tts_api


@pytest.mark.parametrize("provider_name", ["kokoro", "edge", "piper"])
def test_tts_endpoint_returns_wav(
    client,
    monkeypatch,
    audio_samples,
    provider_name,
):
    provider = Mock()
    provider.generate_speech.return_value = (audio_samples, 16_000)
    get_provider = Mock(return_value=provider)
    monkeypatch.setattr(tts_api, "get_tts_provider", get_provider)

    response = client.post(
        "/api/tts/generate",
        json={
            "text": "Tes audio",
            "provider": provider_name,
            "voice": "test-voice",
            "speed": 1.25,
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    get_provider.assert_called_once_with(provider_name)
    provider.generate_speech.assert_called_once_with(
        text="Tes audio",
        voice_name="test-voice",
        speed=1.25,
    )

    decoded_audio, decoded_sample_rate = sf.read(BytesIO(response.content))
    assert decoded_audio.size > 0
    assert decoded_sample_rate == 16_000


@pytest.mark.parametrize(
    "request_body",
    [
        {"text": "Test", "provider": "invalid"},
        {"text": "Test", "provider": "kokoro", "speed": 2.1},
    ],
)
def test_tts_endpoint_rejects_invalid_request(client, request_body):
    response = client.post("/api/tts/generate", json=request_body)

    assert response.status_code == 422


@pytest.mark.parametrize("with_transcription", [True, False])
def test_shorts_endpoint_returns_pipeline_result(
    client,
    monkeypatch,
    with_transcription,
):
    result = {
        "audio_path": "fake-output.wav",
        "transcription": "Halo dunia" if with_transcription else None,
        "segments": (
            [{"start": 0.0, "end": 0.5, "text": "Halo dunia"}]
            if with_transcription
            else None
        ),
        "status": "success",
    }
    create_pipeline = AsyncMock(return_value=result)
    monkeypatch.setattr(
        shorts_api.shorts_service,
        "create_content_pipeline",
        create_pipeline,
    )

    response = client.post(
        "/api/shorts/process",
        json={
            "text": "Halo dunia",
            "provider": "edge",
            "with_transcription": with_transcription,
        },
    )

    assert response.status_code == 200
    assert response.json() == result
    create_pipeline.assert_awaited_once_with(
        text="Halo dunia",
        provider="edge",
        voice=None,
        speed=1.0,
        with_transcription=with_transcription,
    )


@pytest.mark.parametrize(
    ("url", "payload"),
    [
        (
            "/api/shorts/process",
            {"text": "   ", "provider": "edge"},
        ),
        (
            "/api/tts/generate",
            {"text": "   ", "provider": "edge"},
        ),
    ],
)
def test_endpoints_reject_blank_text(client, url, payload):
    response = client.post(url, json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize("speed", [0.49, 2.01])
def test_shorts_rejects_speed_outside_supported_range(client, speed):
    response = client.post(
        "/api/shorts/process",
        json={
            "text": "Tes speed",
            "provider": "kokoro",
            "speed": speed,
        },
    )

    assert response.status_code == 422


def test_transcription_endpoint_accepts_wav_upload(
    client,
    monkeypatch,
    tmp_path,
    audio_samples,
    transcription_segments,
):
    audio_buffer = BytesIO()
    sf.write(audio_buffer, audio_samples, 16_000, format="WAV")
    audio_buffer.seek(0)

    temp_path = tmp_path / "upload.wav"
    monkeypatch.setattr(
        transcriptions_api,
        "get_temp_path",
        lambda filename: temp_path,
    )
    transcribe = Mock(return_value=transcription_segments)
    monkeypatch.setattr(
        transcriptions_api.whisper_service,
        "transcribe",
        transcribe,
    )

    response = client.post(
        "/api/transcription/transcribe",
        files={
            "file": (
                "upload.wav",
                audio_buffer.getvalue(),
                "audio/wav",
            )
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "filename": "upload.wav",
        "text": "Halo dunia",
        "segments": transcription_segments,
    }
    transcribe.assert_called_once()
    assert transcribe.call_args.args[1] == 16_000
    assert not temp_path.exists()


def test_download_shorts_audio(client, monkeypatch, tmp_path):
    result_id = uuid4()
    audio_path = tmp_path / f"{result_id}.wav"
    audio_path.write_bytes(b"fake wav bytes")

    monkeypatch.setattr(
        shorts_api,
        "get_audio_path",
        lambda requested_id: audio_path,
    )

    response = client.get(f"/api/shorts/results/{result_id}/audio")

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert response.content == b"fake wav bytes"


def test_download_missing_shorts_audio_returns_404(client, monkeypatch, tmp_path):
    result_id = uuid4()
    missing_path = tmp_path / "missing.wav"

    monkeypatch.setattr(
        shorts_api,
        "get_audio_path",
        lambda requested_id: missing_path,
    )

    response = client.get(f"/api/shorts/results/{result_id}/audio")

    assert response.status_code == 404
