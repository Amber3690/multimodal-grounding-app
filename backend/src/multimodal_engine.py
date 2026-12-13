import asyncio
import json
import os
import re
import time
from typing import AsyncGenerator
from src.media_processor import ProcessedImage
from src.schemas import GroundedBox

BOX_TAG_PATTERN = re.compile(
    r"<box\s+[^>]*?label=['\"](?P<label>[^'\"]+)['\"][^>]*?"
    r"ymin=['\"](?P<ymin>\d+)['\"][^>]*?"
    r"xmin=['\"](?P<xmin>\d+)['\"][^>]*?"
    r"ymax=['\"](?P<ymax>\d+)['\"][^>]*?"
    r"xmax=['\"](?P<xmax>\d+)['\"][^>]*?"
    r"(?:severity=['\"](?P<severity>LOW|MED|HIGH)['\"])?[^>]*?/?>",
    re.IGNORECASE,
)

GROUNDING_SYSTEM_PROMPT = (
    "You are a precision Visual Grounding & Inspection Assistant. "
    "Analyze the uploaded image against the user's query. Write clear markdown explanations, "
    "and for every detected region or anomaly emit an inline self-closing XML tag using normalized [0, 1000] coordinates:\n"
    "<box label='Short Label' ymin='100' xmin='120' ymax='420' xmax='480' severity='HIGH' />\n"
    "Ensure 0 <= ymin < ymax <= 1000 and 0 <= xmin < xmax <= 1000."
)


def parse_box_tag(match: re.Match[str]) -> GroundedBox | None:
    try:
        label = match.group("label").strip()
        ymin = int(match.group("ymin"))
        xmin = int(match.group("xmin"))
        ymax = int(match.group("ymax"))
        xmax = int(match.group("xmax"))
        sev = (match.group("severity") or "MED").upper()
        if sev not in ("LOW", "MED", "HIGH"):
            sev = "MED"
        return GroundedBox(
            label=label,
            box_2d=[ymin, xmin, ymax, xmax],
            severity=sev,  # type: ignore[arg-type]
        )
    except Exception:
        return None


def extract_complete_boxes_from_buffer(buffer: str) -> tuple[str, list[GroundedBox], str]:
    boxes: list[GroundedBox] = []
    clean_parts: list[str] = []
    last_idx = 0

    for match in BOX_TAG_PATTERN.finditer(buffer):
        clean_parts.append(buffer[last_idx : match.start()])
        parsed = parse_box_tag(match)
        if parsed is not None:
            boxes.append(parsed)
        last_idx = match.end()

    remainder = buffer[last_idx:]
    incomplete_pos = remainder.rfind("<box")
    if incomplete_pos != -1:
        clean_parts.append(remainder[:incomplete_pos])
        next_buffer = remainder[incomplete_pos:]
    else:
        clean_parts.append(remainder)
        next_buffer = ""

    return "".join(clean_parts), boxes, next_buffer


async def _simulated_vlm_tokens(query: str, image: ProcessedImage) -> AsyncGenerator[str, None]:
    chunks = [
        f"### Multimodal Inspection Summary ({image.width}x{image.height})\n\n",
        f"**Query:** {query}\n\n",
        "- **Primary Region (Upper-Left):** Structural anomaly detected near upper-left quadrant. ",
        "<box label='Primary Anomaly' ymin='110' xmin='80' ymax='390' xmax='430' severity='HIGH' />\n",
        "- **Secondary Region (Center-Right):** Moisture / surface wear observed along conduit seam. ",
        "<box label='Conduit Seam Wear' ymin='420' xmin='510' ymax='720' xmax='860' severity='MED' />\n",
        "- **Baseline Reference (Lower-Left):** Surrounding support surface remains intact. ",
        "<box label='Intact Reference Zone' ymin='680' xmin='90' ymax='910' xmax='360' severity='LOW' />\n",
    ]
    for c in chunks:
        await asyncio.sleep(0.02)
        yield c


async def _openai_vlm_tokens(
    query: str,
    image: ProcessedImage,
    api_key: str,
) -> AsyncGenerator[str, None]:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=api_key)
    stream = await client.chat.completions.create(
        model="gpt-4o",
        temperature=0.1,
        stream=True,
        messages=[
            {"role": "system", "content": GROUNDING_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": query},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{image.mime_type};base64,{image.base64_jpeg}",
                            "detail": "high",
                        },
                    },
                ],
            },
        ],
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            yield delta


async def stream_multimodal_grounding(
    query: str,
    image: ProcessedImage,
    transcription_ms: float = 0.0,
    transcript_text: str | None = None,
) -> AsyncGenerator[dict[str, str], None]:
    t_start = time.perf_counter()
    first_token_ms: float | None = None

    if transcript_text:
        yield {
            "event": "transcript",
            "data": json.dumps(
                {
                    "type": "transcript",
                    "text": transcript_text,
                    "transcription_ms": round(transcription_ms, 2),
                }
            ),
        }

    api_key = os.getenv("OPENAI_API_KEY")
    use_sim = not api_key or api_key == "your_openai_key_here" or api_key.startswith("sk-test")
    token_source = (
        _simulated_vlm_tokens(query, image)
        if use_sim
        else _openai_vlm_tokens(query, image, api_key)
    )

    buffer = ""
    async for piece in token_source:
        buffer += piece
        safe_text, completed_boxes, buffer = extract_complete_boxes_from_buffer(buffer)
        if safe_text:
            if first_token_ms is None:
                first_token_ms = (time.perf_counter() - t_start) * 1000.0
            yield {
                "event": "text",
                "data": json.dumps({"type": "text", "delta": safe_text}),
            }
        for box in completed_boxes:
            if first_token_ms is None:
                first_token_ms = (time.perf_counter() - t_start) * 1000.0
            yield {
                "event": "box",
                "data": box.model_dump_json(),
            }

    if buffer:
        yield {
            "event": "text",
            "data": json.dumps({"type": "text", "delta": buffer}),
        }

    total_ms = (time.perf_counter() - t_start) * 1000.0
    yield {
        "event": "telemetry",
        "data": json.dumps(
            {
                "type": "telemetry",
                "transcription_ms": round(transcription_ms, 2),
                "ttft_ms": round(first_token_ms if first_token_ms is not None else total_ms, 2),
                "total_ms": round(total_ms, 2),
                "image_width": image.width,
                "image_height": image.height,
            }
        ),
    }
