from fastapi import FastAPI

from app.api.shorts import router as shorts_router
from app.api.transcriptions import router as trans_router
from app.api.tts import router as tts_router

app = FastAPI()
app.include_router(tts_router, prefix="/api/tts", tags=["TTS"])
app.include_router(trans_router, prefix="/api/transcription", tags=["Transcription"])
app.include_router(shorts_router, prefix="/api/shorts", tags=["Shorts Pipeline"])


@app.get("/")
def read_root():
    return {
        "message": "AI Backend TTS & Transcription Service is running! BUka /docs untuk API manual."
    }
