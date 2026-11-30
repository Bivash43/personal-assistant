import base64
from typing import Any


def decode_body(data: str) -> str:
    """Decode Gmail's base64url body data into text."""
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")


def find_part(part: dict[str, Any], mime_type: str) -> dict[str, Any] | None:
    """Return the first non-attachment part of the given type that has body data."""
    body = part.get("body", {})
    if part.get("mimeType") == mime_type and body.get("data") and not part.get("filename"):
        return part

    for child in part.get("parts", []):
        found = find_part(child, mime_type)
        if found is not None:
            return found

    return None


def extract_plain_text(payload: dict[str, Any]) -> str | None:
    """Return the plain-text body of a message, or None if it has none."""
    part = find_part(payload, "text/plain")
    if part is None:
        return None
    return decode_body(part["body"]["data"])
