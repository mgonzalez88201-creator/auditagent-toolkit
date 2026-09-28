from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from datetime import datetime, timezone

def audit_json_contracts(root: str | Path = ".") -> dict:
    """Descubre JSON y esquemas, valida sintaxis y busca evidencia de aplicación real."""
    started = datetime.now(timezone.utc).isoformat()
    start = Path(root).expanduser().resolve()
    start = start if start.is_dir() else start.parent
    markers = (".git", ".colmena", "pyproject.toml")
    probe = start
    while probe.parent != probe and not any((probe / m).exists() for m in markers):
        probe = probe.parent
    repo = probe if any((probe / m).exists() for m in markers) else start
    documents, schemas_found, invalid = [], [], []
    for path in sorted(repo.rglob("*.json")):
        rel = path.relative_to(repo)
        if any(part in {".git", ".venv", "__pycache__"} or part.endswith(".egg-info") for part in rel.parts):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            documents.append({"path": rel.as_posix(), "top_type": type(data).__name__})
            if isinstance(data, dict) and ("$schema" in data or "$id" in data) and "properties" in data:
                schemas_found.append(rel.as_posix())
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            invalid.append({"path": rel.as_posix(), "error": str(exc)})
    source_text = ""
    for path in repo.rglob("*.py"):
        if any(part in {".git", ".venv", "__pycache__"} for part in path.relative_to(repo).parts):
            continue
        try:
            source_text += "\n" + path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            pass
    validators = sorted(set(re.findall(r"\b(?:jsonschema|Draft20\d{2}Validator|validate)\b", source_text)))
    findings = [
        {"severity": "MEDIUM", "title": "JSON inválido", "detail": x["error"], "path": x["path"]}
        for x in invalid
    ]
    if schemas_found and not validators:
        findings.append({
            "severity": "MEDIUM", "title": "Esquemas presentes sin evidencia clara de aplicación",
            "detail": "Se encontraron contratos JSON, pero no referencias inequívocas a un validador JSON Schema."
        })
    return {
        "schema_version": "1.0", "module": "json_contracts",
        "status": "FAIL" if invalid else ("WARN" if findings else "PASS"),
        "confidence": "medium", "root": str(repo),
        "summary": {
            "json_documents": len(documents), "schemas": len(schemas_found),
            "invalid_json": len(invalid), "validator_tokens": validators
        },
        "findings": findings,
        "evidence": [{"schemas": schemas_found, "documents": documents}],
        "limitations": ["La búsqueda de aplicación del esquema es estática y heurística; no demuestra rutas dinámicas."],
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Auditoría de contratos JSON.")
    p.add_argument("root", nargs="?", default=".")
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_json_contracts(a.root)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
