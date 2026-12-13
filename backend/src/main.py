import os
import time
from typing import Optional
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

from src.media_processor import process_uploaded_image, transcribe_audio_bytes
from src.multimodal_engine import stream_multimodal_grounding

load_dotenv()

app = FastAPI(title="Multimodal Visual Grounding & SSE API", version="1.0.0")

raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000")
origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze-stream")
async def analyze_stream(
    image: UploadFile = File(...),
    audio: Optional[UploadFile] = File(default=None),
    prompt: Optional[str] = Form(default=None),
) -> EventSourceResponse:
    raw_image = await image.read()
    if not raw_image:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")

    try:
        processed_img = process_uploaded_image(raw_image)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image payload: {exc}") from exc

    transcript_text: Optional[str] = None
    transcription_ms = 0.0

    if audio is not None:
        raw_audio = await audio.read()
        if raw_audio:
            t0 = time.perf_counter()
            transcript_text = transcribe_audio_bytes(
                audio_bytes=raw_audio,
                filename=audio.filename or "audio.webm",
                content_type=audio.content_type or "audio/webm",
            )
            transcription_ms = (time.perf_counter() - t0) * 1000.0

    effective_query = (prompt or "").strip()
    if transcript_text and effective_query:
        combined_query = f"{effective_query} | Voice Intent: {transcript_text}"
    elif transcript_text:
        combined_query = transcript_text
    elif effective_query:
        combined_query = effective_query
    else:
        combined_query = "Identify key regions and anomalies with normalized [0, 1000] bounding boxes."

    event_gen = stream_multimodal_grounding(
        query=combined_query,
        image=processed_img,
        transcription_ms=transcription_ms,
        transcript_text=transcript_text,
    )
    return EventSourceResponse(event_gen, media_type="text/event-stream")
