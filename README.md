# Full-Stack Multimodal Application with Visual Grounding, Audio Ingestion & Real-Time Streaming

## System Architecture
User Image + Audio/Text -> Next.js Client (`MediaUploader`, `GroundingCanvas`, `StreamingConsole`) -> FastAPI (`/api/analyze-stream`) -> `media_processor.py` & `multimodal_engine.py` -> SSE Stream (`text`, `box`, `transcript`, `telemetry`).

## Installation & Setup
- **Backend:** `cd backend && uv sync` (configure `.env` from `.env.example` with `OPENAI_API_KEY` and `PORT=8000`)
- **Frontend:** `cd frontend && npm install` (configure `NEXT_PUBLIC_BACKEND_URL=http://localhost:8000`)

## Execution Commands
- Backend tests: `cd backend && uv run pytest -v`
- Start backend: `cd backend && uv run uvicorn src.main:app --reload --port 8000`
- Start frontend: `cd frontend && npm run dev`
