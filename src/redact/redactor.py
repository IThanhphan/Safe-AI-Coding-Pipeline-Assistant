
import re
from typing import Any

PATTERNS = [
    ("PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
    ("OPENAI_OR_GENERIC_API_KEY", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,})\b")),
    ("PASSWORD", re.compile(r"(?i)(password|passwd|pwd)(\s*[:=]\s*)(['\"]?)[^\s,'\"]+")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]

def redact_text(text: str) -> tuple[str, list[dict[str, Any]]]:
    sanitized = text
    events = []
    for label, pattern in PATTERNS:
        if label == "PASSWORD":
            sanitized, count = pattern.subn(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", sanitized)
        else:
            sanitized, count = pattern.subn("[REDACTED]", sanitized)
        if count:
            events.append({"category": label, "count": count})
    return sanitized, events
