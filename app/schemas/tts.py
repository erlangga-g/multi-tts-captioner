from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TTSRequest(BaseModel):
    text: str = Field(
        ...,
        description="Teks yang akan diucapkan",
        min_length=1,
    )
    provider: Literal["kokoro", "edge", "piper"] = "kokoro"
    voice: str | None = None
    speed: float = Field(
        1.0,
        ge=0.5,
        le=2.0,
        description="Kecepatan bicara 0.5 -2.0",
    )

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Teks tidak boleh kosong")
        return value


class TTSResponse(BaseModel):
    message: str
    output_path: str
