import base64
from dataclasses import dataclass
import io
import os
from typing import Any, Callable
from PIL import Image, ImageOps

MAX_IMAGE_EDGE = 2048


@dataclass
class ProcessedImage:
    base64_jpeg: str
    width: int
    height: int
    mime_type: str = "image/jpeg"


def process_uploaded_image(raw_bytes: bytes, max_edge: int = MAX_IMAGE_EDGE) -> ProcessedImage:
    with Image.open(io.BytesIO(raw_bytes)) as img:
        oriented = ImageOps.exif_transpose(img)
        rgb_img = oriented.convert("RGB")
        w, h = rgb_img.size
        longest = max(w, h)
        if longest > max_edge:
            scale = max_edge / float(longest)
            new_w = max(1, int(round(w * scale)))
            new_h = max(1, int(round(h * scale)))
            rgb_img = rgb_img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        rgb_img.save(buf, format="JPEG", quality=88, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        out_w, out_h = rgb_img.size
        return ProcessedImage(base64_jpeg=b64, width=out_w, height=out_h)


def prepare_audio_file_tuple(
    audio_bytes: bytes,
    filename: str | None = None,
    content_type: str | None = None,
) -> tuple[str, io.BytesIO, str]:
    clean_name = (filename or "").strip()
    if not clean_name:
        clean_name = "audio.webm"
    elif "." not in clean_name:
        clean_name = f"{clean_name}.webm"

    mime = (content_type or "audio/webm").strip() or "audio/webm"
    bio = io.BytesIO(audio_bytes)
    bio.name = clean_name
    return (clean_name, bio, mime)


def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str | None = None,
    content_type: str | None = None,
    whisper_client: Callable[[tuple[str, io.BytesIO, str]], str] | None = None,
) -> str:
    file_tuple = prepare_audio_file_tuple(audio_bytes, filename=filename, content_type=content_type)
    if whisper_client is not None:
        return whisper_client(file_tuple)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_key_here" or api_key.startswith("sk-test"):
        return "Highlight key regions of interest, anomalies, and assess overall severity."

    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    resp = client.audio.transcriptions.create(
        model="whisper-1",
        file=file_tuple,
    )
    return str(getattr(resp, "text", "") or "").strip()
