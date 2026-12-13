import io
import json
import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image

from src.main import app
from src.schemas import GroundedBox


def _make_jpeg_bytes(w: int = 800, h: int = 600) -> bytes:
    img = Image.new("RGB", (w, h), color=(90, 110, 130))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.mark.asyncio
async def test_sse_stream_events_and_coordinate_bounds():
    img_bytes = _make_jpeg_bytes()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        async with client.stream(
            "POST",
            "/api/analyze-stream",
            files={"image": ("site.jpg", img_bytes, "image/jpeg")},
            data={"prompt": "Inspect structural beam"},
        ) as resp:
            assert resp.status_code == 200
            assert "text/event-stream" in resp.headers.get("content-type", "")

            events_seen: list[tuple[str, str]] = []
            current_event = "message"
            async for line in resp.aiter_lines():
                if line.startswith("event:"):
                    current_event = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    data_str = line.split(":", 1)[1].strip()
                    events_seen.append((current_event, data_str))

    event_names = [e for e, _ in events_seen]
    assert "text" in event_names
    assert "box" in event_names

    box_payloads = [json.loads(d) for e, d in events_seen if e == "box"]
    assert len(box_payloads) >= 1
    for bp in box_payloads:
        validated = GroundedBox.model_validate(bp)
        ymin, xmin, ymax, xmax = validated.box_2d
        assert 0 <= ymin < ymax <= 1000
        assert 0 <= xmin < xmax <= 1000
