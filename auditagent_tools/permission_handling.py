from __future__ import annotations
import argparse
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_permission_handling(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    timeout_seconds: int = 120
) -> dict:
    """Prueba un archivo chmod 000 y registra si el entorno realmente impide leerlo."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    with tempfile.TemporaryDirectory(prefix="auditagent-permission-") as temp:
        t = Path(temp); workspace = t / "workspace"; workspace.mkdir()
        readable = workspace / "readable.txt"; unreadable = workspace / "unreadable.txt"
        readable.write_text("ok\n", encoding="utf-8"); unreadable.write_text("secret\n", encoding="utf-8")
        unreadable.chmod(0)
        actually_unreadable = False
        try:
            unreadable.read_bytes()
        except PermissionError:
            actually_unreadable = True
        req = json.loads(template.read_text(encoding="utf-8")); req["root"] = str(workspace)
        request, output = t / "request.json", t / "output.json"
        request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
        env = os.environ.copy(); env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
        cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
        unreadable.chmod(0o600)
        output_valid = False
        if output.exists():
            try:
                json.loads(output.read_text(encoding="utf-8")); output_valid = True
            except Exception:
                pass
    limitations = []
    if not actually_unreadable:
        limitations.append("El usuario del proceso pudo leer chmod 000; el caso no demuestra manejo real de PermissionError.")
    findings = []
    if actually_unreadable and cp.returncode != 0:
        findings.append({"severity": "MEDIUM", "title": "Fallo total ante archivo ilegible", "detail": cp.stderr[-2000:]})
    if output.exists() and not output_valid:
        findings.append({"severity": "HIGH", "title": "Salida inválida tras error de permisos", "detail": "El archivo de salida no es JSON válido."})
    return {
        "schema_version": "1.0", "module": "permission_handling",
        "status": "FAIL" if findings else ("WARN" if not actually_unreadable else "PASS"),
        "confidence": "low" if not actually_unreadable else "medium", "root": str(repo),
        "summary": {"actually_unreadable": actually_unreadable, "returncode": cp.returncode, "output_valid_json": output_valid},
        "findings": findings,
        "evidence": [{"command": cmd, "stdout": cp.stdout[-3000:], "stderr": cp.stderr[-3000:]}],
        "limitations": limitations,
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de errores de permisos.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_permission_handling(a.root, a.request, a.command, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
