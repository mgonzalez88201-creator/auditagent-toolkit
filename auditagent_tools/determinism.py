from __future__ import annotations
import argparse
import copy
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_determinism(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    ignore_keys: tuple[str, ...] = ("generated_at",),
    timeout_seconds: int = 120
) -> dict:
    """Ejecuta dos veces sobre un corpus inmutable y compara JSON normalizado."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    def strip_keys(value):
        if isinstance(value, dict):
            return {k: strip_keys(v) for k, v in value.items() if k not in ignore_keys}
        if isinstance(value, list):
            return [strip_keys(v) for v in value]
        return value
    runs = []
    with tempfile.TemporaryDirectory(prefix="auditagent-determinism-") as temp:
        t = Path(temp); workspace = t / "workspace"; workspace.mkdir()
        (workspace / "a.txt").write_text("alpha beta beta\n", encoding="utf-8")
        (workspace / "b.md").write_text("gamma alpha\n", encoding="utf-8")
        req = json.loads(template.read_text(encoding="utf-8")); req["root"] = str(workspace)
        request = t / "request.json"; request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        for idx in (1, 2):
            output = t / f"output-{idx}.json"
            cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
            env = os.environ.copy(); env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
            cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
            data = json.loads(output.read_text(encoding="utf-8")) if output.exists() else None
            runs.append({"returncode": cp.returncode, "data": data, "stderr": cp.stderr[-2000:]})
    equal = runs[0]["data"] is not None and strip_keys(copy.deepcopy(runs[0]["data"])) == strip_keys(copy.deepcopy(runs[1]["data"]))
    return {
        "schema_version": "1.0", "module": "determinism",
        "status": "PASS" if equal and all(x["returncode"] == 0 for x in runs) else "FAIL",
        "confidence": "high", "root": str(repo),
        "summary": {"equal_after_ignored_keys": equal, "ignore_keys": list(ignore_keys), "returncodes": [x["returncode"] for x in runs]},
        "findings": [] if equal else [{"severity": "MEDIUM", "title": "Resultados no deterministas", "detail": "Las salidas difieren después de retirar claves variables."}],
        "evidence": [{"run_1_stderr": runs[0]["stderr"], "run_2_stderr": runs[1]["stderr"]}],
        "limitations": ["Solo evalúa un corpus pequeño y no cubre cambios concurrentes del sistema de archivos."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de determinismo.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--ignore-key", action="append", default=["generated_at"])
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_determinism(a.root, a.request, a.command, tuple(a.ignore_key), a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
