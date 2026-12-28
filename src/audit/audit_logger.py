
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

LOG_PATH = Path(__file__).resolve().parents[2] / "logs" / "audit.jsonl"

def write_audit(record: dict) -> str:
    run_id = record.get("run_id") or f"RUN-{uuid4().hex[:10].upper()}"
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "run_id": run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **record,
    }
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, default=str) + "\n")
    return run_id
