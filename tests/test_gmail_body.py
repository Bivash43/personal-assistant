import base64
from typing import Any

from personal_assistant.gmail.body import decode_body, extract_plain_text


def encode(text: str) -> str:
    """Encode like Gmail does: base64url with the padding stripped."""
    return base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii").rstrip("=")


def text_part(mime_type: str, text: str, filename: str = "") -> dict[str, Any]:
    return {
        "mimeType": mime_type,
        "filename": filename,
        "body": {"size": len(text), "data": encode(text)},
    }


def test_decode_handles_every_padding_length() -> None:
    for text in ("a", "ab", "abc", "abcd"):
        assert decode_body(encode(text)) == text


def test_decode_preserves_non_ascii_text() -> None:
    assert decode_body(encode("café ✓")) == "café ✓"


def test_invalid_utf8_does_not_crash() -> None:
    data = base64.urlsafe_b64encode(b"\xff\xfe").decode("ascii").rstrip("=")

    result = decode_body(data)

    assert isinstance(result, str)
    assert "\ufffd" in result


def test_alternative_message_prefers_plain_text() -> None:
    payload = {
        "mimeType": "multipart/alternative",
        "parts": [
            text_part("text/plain", "Hello plain"),
            text_part("text/html", "<p>Hello html</p>"),
        ],
    }

    assert extract_plain_text(payload) == "Hello plain"


def test_single_part_message() -> None:
    assert extract_plain_text(text_part("text/plain", "Just text")) == "Just text"


def test_nested_parts_are_searched() -> None:
    payload = {
        "mimeType": "multipart/mixed",
        "parts": [
            {
                "mimeType": "multipart/alternative",
                "parts": [
                    text_part("text/html", "<p>html</p>"),
                    text_part("text/plain", "deep plain"),
                ],
            }
        ],
    }

    assert extract_plain_text(payload) == "deep plain"


def test_text_attachment_is_skipped() -> None:
    payload = {
        "mimeType": "multipart/mixed",
        "parts": [
            text_part("text/plain", "attachment text", filename="notes.txt"),
            text_part("text/plain", "real body"),
        ],
    }

    assert extract_plain_text(payload) == "real body"


def test_html_only_message_returns_none() -> None:
    payload = {
        "mimeType": "multipart/alternative",
        "parts": [text_part("text/html", "<p>only html</p>")],
    }

    assert extract_plain_text(payload) is None


def test_part_without_data_returns_none() -> None:
    payload = {"mimeType": "text/plain", "filename": "", "body": {"size": 0}}

    assert extract_plain_text(payload) is None
