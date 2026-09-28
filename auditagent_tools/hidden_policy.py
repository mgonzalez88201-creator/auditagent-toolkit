from __future__ import annotations
import argparse
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_hidden_policy(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    option_key: str = "options.include_hidden",
    timeout_seconds: int = 120
) -> dict:
    """Compara include_hidden=false y true sobre un workspace temporal."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    def set_dotted(obj: dict, dotted: str, value) -> None:
        cur = obj
        parts = dotted.split(".")
        for part in parts[:-1]:
            cur = cur.setdefault(part, {})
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
    cases = {}
    with tempfile.TemporaryDirectory(prefix="auditagent-hidden-") as temp:
        t = Path(temp); workspace = t / "workspace"
        (workspace / ".hidden").mkdir(parents=True)
        (workspace / "visible").mkdir()
        (workspace / ".root-hidden.txt").write_text("x\n", encoding="utf-8")
        (workspace / ".hidden" / "inside.txt").write_text("x\n", encoding="utf-8")
        (workspace / "visible" / ".nested-hidden.txt").write_text("x\n", encoding="utf-8")
        (workspace / "visible" / "keep.txt").write_text("x\n", encoding="utf-8")
        for flag in (False, True):
            req = json.loads(template.read_text(encoding="utf-8"))
            req["root"] = str(workspace)
            set_dotted(req, option_key, flag)
            request, output = t / f"request-{flag}.json", t / f"output-{flag}.json"
            request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
            cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
            env = os.environ.copy(); env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
            cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
            data = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
            cases[str(flag).lower()] = {"returncode": cp.returncode, "paths": sorted(collect_paths(data)), "stderr": cp.stderr[-2000:]}
    hidden_false = [p for p in cases["false"]["paths"] if any(part.startswith(".") for part in Path(p).parts)]
    hidden_true = [p for p in cases["true"]["paths"] if any(part.startswith(".") for part in Path(p).parts)]
    findings = []
    if hidden_false:
        findings.append({"severity": "MEDIUM", "title": "Ocultos presentes con include_hidden=false", "detail": ", ".join(hidden_false)})
    if not hidden_true:
        findings.append({"severity": "LOW", "title": "No se observaron ocultos con include_hidden=true", "detail": "La opción puede no estar implementada o el formato no fue reconocido."})
    return {
        "schema_version": "1.0", "module": "hidden_policy",
        "status": "FAIL" if hidden_false else ("WARN" if not hidden_true else "PASS"),
        "confidence": "medium", "root": str(repo),
        "summary": {"hidden_when_false": len(hidden_false), "hidden_when_true": len(hidden_true)},
        "findings": findings, "evidence": [cases],
        "limitations": ["La detección de rutas depende de campos llamados path en la salida JSON."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de archivos ocultos.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--option-key", default="options.include_hidden")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_hidden_policy(a.root, a.request, a.command, a.option_key, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
