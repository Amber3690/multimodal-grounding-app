# AI Prompt Audit & Verification Log

## Initial Generation Prompt
Requested a full-stack multimodal application with a FastAPI backend (`src/main.py`, `src/schemas.py`, `src/media_processor.py`, `src/multimodal_engine.py`) and Next.js frontend (`MediaUploader.tsx`, `GroundingCanvas.tsx`, `StreamingConsole.tsx`, `sse_client.ts`) supporting image optimization, audio transcription, normalized `[0, 1000]` visual grounding boxes, and real-time SSE streaming.

## Audited Flaws & Ref remediations

### 1. Split `<box ... />` Tags Across SSE Chunks
- **Draft Flaw:** Evaluating regex matches per raw stream chunk drops tags split across chunk boundaries.
- **Remediation:** `extract_complete_boxes_from_buffer()` retains incomplete `<box...` tails in a streaming buffer until closed and validated via `GroundedBox`.

### 2. WebM Audio Filename & MIME Metadata
- **Draft Flaw:** Passing raw audio bytes without a `.webm` filename can cause transcription APIs to reject browser `MediaRecorder` payloads.
- **Remediation:** `prepare_audio_file_tuple()` normalizes filenames to `audio.webm` (`audio/webm` / `audio/webm;codecs=opus`) before transcription.

### 3. Responsive Coordinate Scaling & High-Res Image Memory
- **Draft Flaw:** Unbounded image sizes inflate memory payloads, and fixed pixel offsets drift when containers resize.
- **Remediation:** `process_uploaded_image()` enforces EXIF orientation, RGB conversion, and max-edge downsampling (`2048px`), while `projectNormalizedBoxToContainer()` maps `[0, 1000]` coordinates dynamically via `ResizeObserver`.
