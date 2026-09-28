from __future__ import annotations
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

def score_module_result(result_file: str | Path) -> dict:
    """Puntúa un único resultado modular sin requerir el resto de la auditoría."""
    started = datetime.now(timezone.utc).isoformat()
    path = Path(result_file).expanduser().resolve()
    result = json.loads(path.read_text(encoding="utf-8"))
    base = {"PASS": 100, "WARN": 75, "FAIL": 30, "NOT_RUN": 0, "ERROR": 0}.get(result.get("status"), 0)
    penalties = {"CRITICAL": 40, "HIGH": 25, "MEDIUM": 12, "LOW": 4, "OBSERVATION": 0}
    score = base
    breakdown = []
    for finding in result.get("findings", []):
        severity = finding.get("severity", "OBSERVATION")
        penalty = penalties.get(severity, 0)
        score -= penalty
        breakdown.append({"severity": severity, "penalty": penalty, "title": finding.get("title")})
    confidence_factor = {"high": 1.0, "medium": 0.9, "low": 0.75}.get(result.get("confidence"), 0.75)
    score = max(0, min(100, round(score * confidence_factor)))
    return {
        "schema_version": "1.0", "module": "score_module",
        "status": "PASS", "confidence": "high", "root": str(path),
        "summary": {
            "target_module": result.get("module"),
            "raw_status": result.get("status"),
            "target_confidence": result.get("confidence"),
            "score": score,
            "scale": 100
        },
        "findings": [],
        "evidence": [{"penalty_breakdown": breakdown, "confidence_factor": confidence_factor}],
        "limitations": ["La puntuación mide el resultado de un módulo, no la seguridad total del proyecto."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Puntuación independiente de un módulo.")
    p.add_argument("result_file")
    p.add_argument("--json-output")
    a = p.parse_args()
    r = score_module_result(a.result_file)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
