import io
from PIL import Image
from src.media_processor import prepare_audio_file_tuple, process_uploaded_image


def test_image_downsampling_and_rgb_conversion():
    img = Image.new("RGBA", (4000, 3000), color=(30, 140, 220, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    processed = process_uploaded_image(buf.getvalue(), max_edge=2048)
    assert max(processed.width, processed.height) == 2048
    assert processed.width > processed.height
    assert processed.mime_type == "image/jpeg"
    assert len(processed.base64_jpeg) > 100


def test_webm_audio_format_validation():
    sample_webm = b"\x1a\x45\xdf\xa3fake_opus_payload"
    fname, bio, mime = prepare_audio_file_tuple(
        sample_webm,
        filename=None,
        content_type="audio/webm;codecs=opus",
    )
    assert fname == "audio.webm"
    assert bio.name == "audio.webm"
    assert mime == "audio/webm;codecs=opus"
    assert bio.read() == sample_webm
