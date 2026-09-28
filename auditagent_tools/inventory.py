from __future__ import annotations
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

def audit_inventory(root: str | Path = ".", max_depth: int = 12) -> dict:
    """Inventaría archivos sin modificarlos. Autodetecta la raíz del repositorio."""
    started = datetime.now(timezone.utc).isoformat()
    start = Path(root).expanduser().resolve()
    start = start if start.is_dir() else start.parent
    markers = (".git", ".colmena", "pyproject.toml", "package.json", "Cargo.toml")
    probe = start
    while probe.parent != probe and not any((probe / m).exists() for m in markers):
        probe = probe.parent
    repo = probe if any((probe / m).exists() for m in markers) else start
    ignored_parts = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    files, dirs, symlinks, errors = [], [], [], []
    for path in sorted(repo.rglob("*")):
        try:
            rel = path.relative_to(repo)
        except ValueError:
            continue
        if len(rel.parts) > max_depth:
            continue
        if any(part in ignored_parts or part.endswith(".egg-info") for part in rel.parts):
            continue
        try:
            if path.is_symlink():
                symlinks.append({"path": rel.as_posix(), "target": str(path.readlink())})
            elif path.is_dir():
                dirs.append(rel.as_posix())
            elif path.is_file():
                st = path.stat()
                files.append({
                    "path": rel.as_posix(),
                    "size_bytes": st.st_size,
                    "suffix": path.suffix.lower(),
                    "mtime_ns": st.st_mtime_ns,
                })
        except OSError as exc:
            errors.append({"path": rel.as_posix(), "error": type(exc).__name__})
    status = "PASS" if not errors else "WARN"
    return {
        "schema_version": "1.0",
        "module": "inventory",
        "status": status,
        "confidence": "high",
        "root": str(repo),
        "summary": {
            "files": len(files), "directories": len(dirs),
            "symlinks": len(symlinks), "errors": len(errors),
            "total_bytes": sum(x["size_bytes"] for x in files),
        },
        "findings": [
            {"severity": "LOW", "title": "Errores de inventario", "detail": str(x), "path": x["path"]}
            for x in errors
        ],
        "evidence": [{"files": files, "directories": dirs, "symlinks": symlinks}],
        "limitations": ["No interpreta reglas .gitignore; excluye solo directorios técnicos conocidos."],
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inventario independiente del repositorio.")
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--max-depth", type=int, default=12)
    parser.add_argument("--json-output")
    args = parser.parse_args()
    result = audit_inventory(args.root, args.max_depth)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_output:
        Path(args.json_output).write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
