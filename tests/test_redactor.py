
from src.redact.redactor import redact_text

def test_api_key_redacted():
    output, events = redact_text("API_KEY=sk-12345678901234567890")
    assert "[REDACTED]" in output
    assert events

def test_email_redacted():
    output, events = redact_text("Contact user@example.com")
    assert "[REDACTED]" in output
