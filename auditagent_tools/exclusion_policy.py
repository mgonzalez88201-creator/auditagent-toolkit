from __future__ import annotations
import argparse
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_exclusion_policy(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    option_key: str = "options.exclude_patterns",
    timeout_seconds: int = 120
) -> dict:
    """Comprueba exclusiones reutilizables sobre archivos y directorios generados."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    patterns = ["*.bak", "state/*.result.json", "*.egg-info", "*.egg-info/**", "__pycache__", "__pycache__/**"]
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
    with tempfile.TemporaryDirectory(prefix="auditagent-exclusion-") as temp:
        t = Path(temp); workspace = t / "workspace"
        (workspace / "state").mkdir(parents=True)
        (workspace / "pkg.egg-info").mkdir()
        (workspace / "__pycache__").mkdir()
        (workspace / "keep.txt").write_text("keep\n", encoding="utf-8")
        (workspace / "notes.bak").write_text("bak\n", encoding="utf-8")
        (workspace / "state" / "scan.result.json").write_text("{}\n", encoding="utf-8")
        (workspace / "pkg.egg-info" / "SOURCES.txt").write_text("gen\n", encoding="utf-8")
        (workspace / "__pycache__" / "x.pyc").write_bytes(b"\0")
        req = json.loads(template.read_text(encoding="utf-8"))
        req["root"] = str(workspace); set_dotted(req, option_key, patterns)
        request, output = t / "request.json", t / "output.json"
        request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
        env = os.environ.copy(); env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
        cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
        data = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
        paths = collect_paths(data)
    forbidden = {"notes.bak", "state/scan.result.json", "pkg.egg-info", "pkg.egg-info/SOURCES.txt", "__pycache__", "__pycache__/x.pyc"}
    leaks = sorted(forbidden & paths)
    missing_keep = "keep.txt" not in paths
    findings = []
    if leaks: findings.append({"severity": "MEDIUM", "title": "Artefactos excluidos presentes", "detail": ", ".join(leaks)})
    if missing_keep: findings.append({"severity": "MEDIUM", "title": "Archivo válido ausente", "detail": "keep.txt no apareció."})
    return {
        "schema_version": "1.0", "module": "exclusion_policy",
        "status": "FAIL" if leaks or missing_keep else "PASS",
        "confidence": "high", "root": str(repo),
        "summary": {"leaks": len(leaks), "keep_present": not missing_keep, "returncode": cp.returncode},
        "findings": findings,
        "evidence": [{"patterns": patterns, "paths": sorted(paths), "command": cmd, "stderr": cp.stderr[-2000:]}],
        "limitations": ["No prueba todas las diferencias de semántica entre glob, fnmatch y sistemas de archivos case-insensitive."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de exclusiones.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--option-key", default="options.exclude_patterns")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_exclusion_policy(a.root, a.request, a.command, a.option_key, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
