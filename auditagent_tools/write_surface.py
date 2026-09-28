from __future__ import annotations
import argparse
import ast
import json
from pathlib import Path
from datetime import datetime, timezone

def audit_write_surface(root: str | Path = ".") -> dict:
    """Localiza APIs de escritura en Python y las clasifica sin ejecutar el código."""
    started = datetime.now(timezone.utc).isoformat()
    start = Path(root).expanduser().resolve()
    start = start if start.is_dir() else start.parent
    markers = (".git", ".colmena", "pyproject.toml")
    probe = start
    while probe.parent != probe and not any((probe / m).exists() for m in markers):
        probe = probe.parent
    repo = probe if any((probe / m).exists() for m in markers) else start
    write_names = {
        "write_text", "write_bytes", "mkdir", "unlink", "remove", "rename",
        "replace", "rmdir", "chmod", "chown", "symlink_to", "hardlink_to",
        "touch", "mkstemp", "NamedTemporaryFile", "atomic_write_json"
    }
    findings, parsed, parse_errors = [], 0, []
    for path in sorted(repo.rglob("*.py")):
        rel = path.relative_to(repo)
        if any(part in {".git", ".venv", "__pycache__"} or part.endswith(".egg-info") for part in rel.parts):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            parsed += 1
        except (OSError, UnicodeError, SyntaxError) as exc:
            parse_errors.append({"path": rel.as_posix(), "error": type(exc).__name__})
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = None
                if isinstance(node.func, ast.Name):
                    name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    name = node.func.attr
                if name in write_names:
                    in_tests = any(part.lower().startswith("test") or part == "tests" for part in rel.parts)
                    findings.append({
                        "severity": "OBSERVATION" if in_tests else "MEDIUM",
                        "title": f"API de escritura: {name}",
                        "detail": "Requiere revisión contextual; una escritura de salida externa puede ser legítima.",
                        "path": rel.as_posix(), "line": getattr(node, "lineno", None)
                    })
                if name == "open" and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
                    mode = str(node.args[1].value)
                    if any(x in mode for x in ("w", "a", "x", "+")):
                        findings.append({
                            "severity": "OBSERVATION" if "tests" in rel.parts else "MEDIUM",
                            "title": f"open() con modo {mode!r}",
                            "detail": "Revisar el destino y la guarda aplicada.",
                            "path": rel.as_posix(), "line": getattr(node, "lineno", None)
                        })
    return {
        "schema_version": "1.0", "module": "write_surface",
        "status": "WARN" if findings or parse_errors else "PASS",
        "confidence": "high", "root": str(repo),
        "summary": {"python_files_parsed": parsed, "write_sites": len(findings), "parse_errors": len(parse_errors)},
        "findings": findings + [
            {"severity": "LOW", "title": "Archivo no analizado", "detail": x["error"], "path": x["path"]}
            for x in parse_errors
        ],
        "evidence": [{"method": "Python AST", "write_api_names": sorted(write_names)}],
        "limitations": ["No detecta escrituras indirectas por librerías externas, llamadas dinámicas, shell o extensiones nativas."],
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Superficie estática de escritura.")
    p.add_argument("root", nargs="?", default=".")
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_write_surface(a.root)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
