import uuid
from datetime import datetime

import requests
import streamlit as st

st.set_page_config(page_title="AI Shorts Generator", layout="centered")

st.title("🎙️AI Voice Generator")
st.write("Generator Audio & Subtitle dengan kokoro & Whisper.")

API_BASE_URL = "http://127.0.0.1:8000"

# --- Daftar provider & suara per provider ---
PROVIDERS = {
    "kokoro": "Kokoro (Offline - English US & UK)",
    "edge": "Edge TTS (Online - Bahasa Indonesia Natural)",
    "piper": "Piper TTS (Offline - Bahasa Indonesia Lokal)",
}

# --- Daftar suara Kokoro ---
VOICES_BY_PROVIDER = {
    "kokoro": {
        # --- American English (US) ---
        "af_heart": {
            "label": "Heart — Perempuan (AS, hangat)",
            "gender": "Perempuan",
            "lang": "English (US)",
        },
        "af_bella": {
            "label": "Bella — Perempuan (AS, cerah)",
            "gender": "Perempuan",
            "lang": "English (US)",
        },
        "am_adam": {
            "label": "Adam — Laki-laki (AS, jernih)",
            "gender": "Laki-laki",
            "lang": "English (US)",
        },
        "am_michael": {
            "label": "Michael — Laki-laki (AS, tenang)",
            "gender": "Laki-laki",
            "lang": "English (US)",
        },
        "af_sarah": {
            "label": "Sarah — Perempuan (AS)",
            "gender": "Perempuan",
            "lang": "English (US)",
        },
        "af_elena": {
            "label": "Elena — Perempuan (AS)",
            "gender": "Perempuan",
            "lang": "English (US)",
        },
        # --- British English (UK) ---
        "bf_alice": {
            "label": "Alice — Perempuan (UK, klasik & elegan)",
            "gender": "Perempuan",
            "lang": "English (UK)",
        },
        "bf_emma": {
            "label": "Emma — Perempuan (UK, hangat & narasi)",
            "gender": "Perempuan",
            "lang": "English (UK)",
        },
        "bf_isabella": {
            "label": "Isabella — Perempuan (UK, muda & ekspresif)",
            "gender": "Perempuan",
            "lang": "English (UK)",
        },
        "bf_lily": {
            "label": "Lily — Perempuan (UK, lembut & ringan)",
            "gender": "Perempuan",
            "lang": "English (UK)",
        },
        "bm_daniel": {
            "label": "Daniel — Laki-laki (UK, tegas & jernih)",
            "gender": "Laki-laki",
            "lang": "English (UK)",
        },
        "bm_fable": {
            "label": "Fable — Laki-laki (UK, storytelling)",
            "gender": "Laki-laki",
            "lang": "English (UK)",
        },
        "bm_george": {
            "label": "George — Laki-laki (UK, berwibawa)",
            "gender": "Laki-laki",
            "lang": "English (UK)",
        },
        "bm_lewis": {
            "label": "Lewis — Laki-laki (UK, natural & santai)",
            "gender": "Laki-laki",
            "lang": "English (UK)",
        },
    },
    "edge": {
        "id-ID-GadisNeural": {
            "label": "Gadis — Perempuan (Indonesia, natural)",
            "gender": "Perempuan",
            "lang": "Bahasa Indonesia",
        },
        "id-ID-ArdiNeural": {
            "label": "Ardi — Laki-laki (Bahasa Indonesia, tegas)",
            "gender": "Laki-laki",
            "lang": "Bahasa Indonesia",
        },
    },
    "piper": {
        "id-ID-news_tts-medium": {
            "label": "News TTS — Indonesia lokal (Offline)",
            "gender": "Netral",
            "lang": "Bahasa Indonesia",
        }
    },
}

# Gabungan semua voice untuk pencarian info di riwayat
ALL_VOICES = {
    v_id: v_info
    for voices in VOICES_BY_PROVIDER.values()
    for v_id, v_info in voices.items()
}

# --- Inisialisasi session state ---
if "generating" not in st.session_state:
    st.session_state.generating = False
if "result" not in st.session_state:
    st.session_state.result = None
if "error" not in st.session_state:
    st.session_state.error = None
if "cancel_requested" not in st.session_state:
    st.session_state.cancel_requested = False
if "history" not in st.session_state:
    st.session_state.history = []
if "playing_audio" not in st.session_state:
    st.session_state.playing_audio = None


# --- Fungsi pembantu SRT ---
def format_srt_time(seconds: float) -> str:
    """Mengubah detik ke format SRT: HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def segments_to_srt(segments: list[dict]) -> str:
    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(str(i))
        lines.append(
            f"{format_srt_time(seg['start'])} --> {format_srt_time(seg['end'])}"
        )
        lines.append(seg["text"])
        lines.append("")
    return "\n".join(lines)


# --- Input ---
text = st.text_area("Masukkan naskah:", height=150)

col_opt1, col_opt2 = st.columns([1, 1])
with col_opt1:
    provider: str = st.selectbox(
        "Pilih English TTS:",
        options=list(PROVIDERS.keys()),
        format_func=lambda p: PROVIDERS[p],
    )
with col_opt2:
    current_voices = VOICES_BY_PROVIDER[provider]
    voice = st.selectbox(
        "Pilih Voice:",
        options=list(current_voices.keys()),
        format_func=lambda v: current_voices[v]["label"],
    )

speed = st.slider(
    "Kecepatan Bicara (Speed):",
    min_value=0.7,
    max_value=1.5,
    value=1.0,
    step=0.1,
    format="%.1f",
)

with_transcription = st.checkbox(
    "Aktifkan Auto-Caption",
    value=True,
    help="Matikan untuk proses lebih cepat (preview suara tanpa caption & SRT).",
)

col_btn1, col_btn2 = st.columns([1, 1])
with col_btn1:
    generate_clicked = st.button(
        "🚀 Generate", type="primary", use_container_width=True
    )
with col_btn2:
    cancel_clicked = st.button(
        "🛑 Cancel",
        use_container_width=True,
        disabled=not st.session_state.generating,
    )

if generate_clicked:
    if not text.strip():
        st.warning("Masukkan naskah terlebih dahulu.")
    elif st.session_state.generating:
        st.info("Sedang memproses, mohon tunggu hingga selesai.")
    else:
        # Reset state lama dan kunci tombol
        st.session_state.generating = True
        st.session_state.result = None
        st.session_state.error = None
        st.rerun()

if cancel_clicked:
    st.session_state.cancel_requested = True
    st.rerun()

# Jika user menekan Cancel saat proses berjalan
if st.session_state.cancel_requested and st.session_state.generating:
    st.session_state.generating = False
    st.session_state.cancel_requested = False
    st.warning("Proses dibatalkan oleh pengguna.")
    st.rerun()

# --- Proses saat sedang generating ---
if st.session_state.generating:
    with st.spinner("Sedang memproses audio dan caption... mohon tunggu"):
        try:
            # Kirim paramter ke backend
            response = requests.post(
                f"{API_BASE_URL}/api/shorts/process",
                json={
                    "text": text,
                    "provider": provider,
                    "voice": voice,
                    "speed": speed,
                    "with_transcription": with_transcription,
                },
                timeout=120,
            )

            if response.status_code == 200:
                result = response.json()

                # Simpan riwayat (terbaru diatas)
                history_item = {
                    "id": str(uuid.uuid4())[:8],
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "text": text,
                    "voice": voice,
                    "audio_path": result["audio_path"],
                    "audio_url": result["audio_url"],
                    "transcription": result.get("transcription", ""),
                    "segments": result.get("segments", []),
                }
                st.session_state.history.insert(0, history_item)
                st.session_state.result = result
            else:
                st.session_state.error = (
                    f"Gagal generate: {response.status_code} - {response.text}"
                )
        except requests.exceptions.RequestException as e:
            st.session_state.error = f"Terjadi kesalahan koneksi: {e}"
        finally:
            st.session_state.generating = False
            st.rerun()

# --- Tampilkan hasil generate terbaru ---
if st.session_state.result:
    result = st.session_state.result
    st.success("Pipeline sukses!")

    # Audio
    st.audio(result["audio_path"])
    with open(result["audio_path"], "rb") as f:
        st.download_button("Download Audio (.wav)", data=f, file_name="output.wav")

    # Transkripsi teks
    if result.get("transcription"):
        st.subheader("Auto-Caption:")
        st.info(result["transcription"])

    # Tombol download SRT
    if result.get("segments"):
        srt_content = segments_to_srt(result["segments"])
        st.download_button(
            label="Download Caption (.srt)",
            data=srt_content,
            file_name="caption.srt",
            mime="text/plain",
        )
elif st.session_state.error:
    st.error(st.session_state.error)

# --- Riwayat Generate (sesi ini) ---
if st.session_state.history:
    st.caption(
        "Riwayat ini hanya tersimpan sementara di sesi browser ini.\n"
        "Riwayat akan hilang saat sesi berhakhir atau Streamlit dimulai ulang."
    )
    with st.expander(f"🕒 Riwayat Generate ({len(st.session_state.history)} kali)"):
        for idx, item in enumerate(st.session_state.history):
            vinfo = ALL_VOICES.get(item["voice"], {})
            st.markdown(
                f"**{item['time']}** — Voice: `{item['voice']}` "
                f"({vinfo.get('gender', '-')}, {vinfo.get('lang', '-')}) \n"
                f"Naskah: *{item['text'][:80]}{'...' if len(item['text']) > 80 else ''}*"
            )
            if item.get("transcription"):
                st.markdown(
                    f"Caption: *{item['transcription'][:100]}{'...' if len(item['transcription']) > 100 else ''}*"
                )

            col1, col2 = st.columns(2)
            with col1:
                if st.button(
                    f"▶️ Putar Audio #{idx + 1}", key=f"play_hist_{item['id']}"
                ):
                    audio_url = item.get("audio_url")

                    if not audio_url:
                        st.warning(
                            "Hasil lama tidak memiliki URL audio. Generate ulang audio ini."
                        )
                    else:
                        try:
                            audio_response = requests.get(
                                f"{API_BASE_URL}{audio_url}", timeout=30
                            )
                            audio_response.raise_for_status()

                            st.session_state.playing_audio = {
                                "id": item["id"],
                                "data": audio_response.content,
                            }
                        except requests.exceptions.RequestException as exc:
                            st.error(f"Gagal mengambil audio riwayat: {exc}")

                playing_audio = st.session_state.playing_audio
                if playing_audio and playing_audio["id"] == item["id"]:
                    st.audio(
                        playing_audio["data"],
                        format="audio/wav",
                        alt=f"Audio riwayat nomor {idx + 1}",
                    )

            with col2:
                if item.get("segments"):
                    srt_hist = segments_to_srt(item["segments"])
                    st.download_button(
                        label=f"💾 SRT #{idx + 1}",
                        data=srt_hist,
                        file_name=f"caption_{item['id']}.srt",
                        mime="text/plain",
                        key=f"srt_hist_{item['id']}",
                    )
            st.divider()
