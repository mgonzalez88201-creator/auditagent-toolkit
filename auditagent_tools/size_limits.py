from __future__ import annotations
import argparse
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_size_limits(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    limit: int = 1024,
    option_key: str = "options.max_file_bytes",
    timeout_seconds: int = 120
) -> dict:
    """Prueba límite-1, límite y límite+1 sin depender del nombre del proyecto."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    def set_dotted(obj: dict, dotted: str, value) -> None:
        cur = obj
        parts = dotted.split(".")
        for part in parts[:-1]: cur = cur.setdefault(part, {})
        cur[parts[-1]] = value
    def collect_paths(obj) -> set[str]:
        found = set()
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "path" and isinstance(v, str): found.add(v)
                found |= collect_paths(v)
        elif isinstance(obj, list):
            for v in obj: found |= collect_paths(v)
        return found
    with tempfile.TemporaryDirectory(prefix="auditagent-size-") as temp:
        t = Path(temp); workspace = t / "workspace"; workspace.mkdir()
        sizes = {"below.bin": max(0, limit - 1), "equal.bin": limit, "above.bin": limit + 1}
        for name, size in sizes.items(): (workspace / name).write_bytes(b"a" * size)
        req = json.loads(template.read_text(encoding="utf-8"))
        req["root"] = str(workspace); set_dotted(req, option_key, limit)
        request, output = t / "request.json", t / "output.json"
        request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
        env = os.environ.copy(); env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
        cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
        data = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
        paths = collect_paths(data)
    findings = []
    if "below.bin" not in paths: findings.append({"severity": "MEDIUM", "title": "Archivo bajo límite ausente", "detail": "below.bin"})
    if "equal.bin" not in paths: findings.append({"severity": "LOW", "title": "Semántica del límite exacto", "detail": "equal.bin no apareció; confirmar si el límite es inclusivo."})
    return {
        "schema_version": "1.0", "module": "size_limits",
        "status": "FAIL" if any(x["severity"] == "MEDIUM" for x in findings) else ("WARN" if findings else "PASS"),
        "confidence": "medium", "root": str(repo),
        "summary": {"limit": limit, "paths_observed": sorted(paths), "returncode": cp.returncode},
        "findings": findings,
        "evidence": [{"sizes": sizes, "command": cmd, "stderr": cp.stderr[-2000:]}],
        "limitations": ["La presencia de la ruta no siempre indica que el contenido haya sido indexado; revisar campos de estado del formato específico."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de límites de tamaño.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--limit", type=int, default=1024)
    p.add_argument("--option-key", default="options.max_file_bytes")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_size_limits(a.root, a.request, a.command, a.limit, a.option_key, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
