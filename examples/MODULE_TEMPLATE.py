from __future__ import annotations
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

def audit_example(root: str | Path = ".") -> dict:
    """Una responsabilidad, una evidencia y una salida normalizada."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    return {
        "schema_version": "1.0",
        "module": "example",
        "status": "NOT_RUN",
        "confidence": "low",
        "root": str(repo),
        "summary": {},
        "findings": [],
        "evidence": [],
        "limitations": ["Sustituir por las limitaciones reales."],
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--json-output")
    args = parser.parse_args()
    result = audit_example(args.root)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    Path(args.json_output).write_text(payload + "\n", encoding="utf-8") if args.json_output else print(payload)
