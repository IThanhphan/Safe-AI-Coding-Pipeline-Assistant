
import os
from dataclasses import dataclass

@dataclass
class GuardResult:
    allowed: bool
    reason: str = ""

def check_input(text: str) -> GuardResult:
    if not text or not text.strip():
        return GuardResult(False, "Input is empty.")
    max_chars = int(os.getenv("MAX_INPUT_CHARS", "20000"))
    if len(text) > max_chars:
        return GuardResult(False, f"Input exceeds the {max_chars}-character limit.")
    # Minimal hard-block rules. Extend with an explicit policy before production use.
    blocked_markers = ["-----BEGIN PRIVATE KEY-----", "-----BEGIN RSA PRIVATE KEY-----"]
    if any(marker in text for marker in blocked_markers):
        return GuardResult(False, "A private-key block was detected. Pipeline stopped.")
    return GuardResult(True, "Input accepted by basic guard.")
