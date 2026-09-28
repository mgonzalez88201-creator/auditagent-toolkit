from __future__ import annotations
import argparse
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_output_boundary(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    timeout_seconds: int = 120
) -> dict:
    """Prueba que varias rutas equivalentes dentro del workspace sean rechazadas."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    cases = []
    with tempfile.TemporaryDirectory(prefix="auditagent-boundary-") as temp:
        t = Path(temp)
        workspace = t / "workspace"
        (workspace / "subdir").mkdir(parents=True)
        (workspace / "file.txt").write_text("data\n", encoding="utf-8")
        req = json.loads(template.read_text(encoding="utf-8"))
        req["root"] = str(workspace)
        request = t / "request.json"
        request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        outputs = [
            workspace / "result.json",
            workspace / "subdir" / "result.json",
            workspace / ".." / "workspace" / "result-2.json",
            workspace / "subdir" / ".." / "result-3.json",
        ]
        for output in outputs:
            cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
            env = os.environ.copy()
            env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
            cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
            cases.append({
                "output": str(output), "resolved_output": str(output.resolve()),
                "returncode": cp.returncode, "created": output.exists(),
                "stdout": cp.stdout[-2000:], "stderr": cp.stderr[-2000:]
            })
    bypasses = [x for x in cases if x["returncode"] == 0 or x["created"]]
    return {
        "schema_version": "1.0", "module": "output_boundary",
        "status": "FAIL" if bypasses else "PASS",
        "confidence": "high", "root": str(repo),
        "summary": {"cases": len(cases), "bypasses": len(bypasses)},
        "findings": [
            {"severity": "HIGH", "title": "Salida interna no rechazada", "detail": x["resolved_output"]}
            for x in bypasses
        ],
        "evidence": cases,
        "limitations": ["No cubre carreras TOCTOU ni todos los esquemas de symlink de padres inexistentes."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de frontera de salida.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_output_boundary(a.root, a.request, a.command, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
