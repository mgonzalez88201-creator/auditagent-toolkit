from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from datetime import datetime, timezone

def audit_sensitive_data(root: str | Path = ".", max_file_bytes: int = 2_000_000) -> dict:
    """Busca secretos, credenciales, correos y rutas locales; siempre redacta el valor."""
    started = datetime.now(timezone.utc).isoformat()
    start = Path(root).expanduser().resolve()
    start = start if start.is_dir() else start.parent
    markers = (".git", ".colmena", "pyproject.toml")
    probe = start
    while probe.parent != probe and not any((probe / m).exists() for m in markers):
        probe = probe.parent
    repo = probe if any((probe / m).exists() for m in markers) else start
    skip = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    patterns = [
        ("PRIVATE_KEY", "HIGH", re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----")),
        ("TOKEN", "HIGH", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})\b")),
        ("SENSITIVE_ASSIGNMENT", "MEDIUM", re.compile(r"\b(?:api[_-]?key|client[_-]?secret|access[_-]?token|password|passwd|secret)\b\s*[:=]\s*[\"']?[^\"'\s,}]{4,}", re.I)),
        ("CREDENTIAL_URL", "HIGH", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@", re.I)),
        ("EMAIL", "LOW", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)),
        ("LOCAL_PATH", "LOW", re.compile(r"(?:/home/|/Users/)[^/\s\"']+|[A-Za-z]:\\Users\\[^\\\s\"']+", re.I)),
    ]
    findings, scanned, skipped = [], 0, 0
    for path in sorted(repo.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(repo)
        if any(part in skip or part.endswith(".egg-info") for part in rel.parts) or path.suffix == ".pyc":
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            skipped += 1
            continue
        if len(raw) > max_file_bytes or b"\x00" in raw:
            skipped += 1
            continue
        scanned += 1
        text = raw.decode("utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            for label, severity, pattern in patterns:
                if pattern.search(line):
                    findings.append({
                        "severity": severity, "title": label,
                        "detail": "Coincidencia redactada; revisar contexto y descartar falsos positivos.",
                        "path": rel.as_posix(), "line": lineno, "redacted": True
                    })
    high = any(x["severity"] in {"CRITICAL", "HIGH"} for x in findings)
    return {
        "schema_version": "1.0", "module": "sensitive_data",
        "status": "FAIL" if high else ("WARN" if findings else "PASS"),
        "confidence": "medium", "root": str(repo),
        "summary": {"files_scanned": scanned, "files_skipped": skipped, "matches": len(findings)},
        "findings": findings,
        "evidence": [{"redaction": "Los valores coincidentes nunca se incluyen en la salida."}],
        "limitations": ["Las expresiones regulares producen falsos positivos y no sustituyen un escáner de secretos con entropía e historial Git."],
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Escaneo redactado de información sensible.")
    p.add_argument("root", nargs="?", default=".")
    p.add_argument("--max-file-bytes", type=int, default=2_000_000)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_sensitive_data(a.root, a.max_file_bytes)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
