from __future__ import annotations
import argparse
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_binary_handling(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    timeout_seconds: int = 120
) -> dict:
    """Prueba UTF-8, NUL, bytes inválidos, archivo vacío y archivo sin extensión."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    def collect_paths(obj) -> set[str]:
        found = set()
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "path" and isinstance(v, str): found.add(v)
                found |= collect_paths(v)
        elif isinstance(obj, list):
            for v in obj: found |= collect_paths(v)
        return found
    with tempfile.TemporaryDirectory(prefix="auditagent-binary-") as temp:
        t = Path(temp); workspace = t / "workspace"; workspace.mkdir()
        (workspace / "utf8.txt").write_text("áéíóú λ 日本語\n", encoding="utf-8")
        (workspace / "nul.txt").write_bytes(b"text\x00binary")
        (workspace / "invalid.txt").write_bytes(b"\xff\xfe\xfa")
        (workspace / "empty.txt").write_bytes(b"")
        (workspace / "NO_EXTENSION").write_text("plain\n", encoding="utf-8")
        req = json.loads(template.read_text(encoding="utf-8")); req["root"] = str(workspace)
        request, output = t / "request.json", t / "output.json"
        request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
        env = os.environ.copy(); env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
        cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
        data = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
        paths = collect_paths(data)
    findings = []
    if cp.returncode != 0:
        findings.append({"severity": "MEDIUM", "title": "La ejecución completa falló ante entradas mixtas", "detail": cp.stderr[-2000:]})
    if "utf8.txt" not in paths:
        findings.append({"severity": "MEDIUM", "title": "UTF-8 válido ausente", "detail": "utf8.txt no apareció."})
    return {
        "schema_version": "1.0", "module": "binary_handling",
        "status": "FAIL" if findings else "PASS",
        "confidence": "medium", "root": str(repo),
        "summary": {"returncode": cp.returncode, "paths": sorted(paths)},
        "findings": findings,
        "evidence": [{"command": cmd, "stdout": cp.stdout[-3000:], "stderr": cp.stderr[-3000:]}],
        "limitations": ["La clasificación de binario/omitido depende del formato específico de salida; revisar estados y resúmenes manualmente."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de binarios y codificación.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_binary_handling(a.root, a.request, a.command, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
