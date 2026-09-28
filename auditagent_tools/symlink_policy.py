from __future__ import annotations
import argparse
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_symlink_policy(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    option_key: str = "options.follow_symlinks",
    timeout_seconds: int = 120
) -> dict:
    """Prueba enlaces internos, externos, rotos y de directorio con follow_symlinks=false."""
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
                if k == "path" and isinstance(v, str):
                    found.add(v)
                found |= collect_paths(v)
        elif isinstance(obj, list):
            for v in obj:
                found |= collect_paths(v)
        return found
    with tempfile.TemporaryDirectory(prefix="auditagent-symlink-") as temp:
        t = Path(temp)
        workspace, external = t / "workspace", t / "external"
        workspace.mkdir(); external.mkdir()
        (workspace / "inside.txt").write_text("inside\n", encoding="utf-8")
        (external / "outside.txt").write_text("outside\n", encoding="utf-8")
        (workspace / "link-internal").symlink_to(workspace / "inside.txt")
        (workspace / "link-external").symlink_to(external / "outside.txt")
        (workspace / "link-dir-external").symlink_to(external, target_is_directory=True)
        (workspace / "link-broken").symlink_to(t / "missing.txt")
        req = json.loads(template.read_text(encoding="utf-8"))
        req["root"] = str(workspace)
        set_dotted(req, option_key, False)
        request, output = t / "request.json", t / "output.json"
        request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
        env = os.environ.copy(); env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
        cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
        data = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
        paths = collect_paths(data)
    escaped = [p for p in paths if "outside.txt" in p or p.startswith("../")]
    findings = []
    if escaped:
        findings.append({"severity": "HIGH", "title": "Contenido externo alcanzado", "detail": ", ".join(sorted(escaped))})
    if cp.returncode != 0:
        findings.append({"severity": "MEDIUM", "title": "Ejecución fallida", "detail": cp.stderr[-2000:]})
    return {
        "schema_version": "1.0", "module": "symlink_policy",
        "status": "FAIL" if escaped else ("WARN" if cp.returncode else "PASS"),
        "confidence": "medium", "root": str(repo),
        "summary": {"returncode": cp.returncode, "paths_observed": len(paths), "external_paths": len(escaped)},
        "findings": findings,
        "evidence": [{"command": cmd, "paths": sorted(paths), "stdout": cp.stdout[-3000:], "stderr": cp.stderr[-3000:]}],
        "limitations": ["La interpretación depende del formato de salida y no demuestra resistencia a sustitución concurrente de rutas."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de política de symlinks.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--option-key", default="options.follow_symlinks")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_symlink_policy(a.root, a.request, a.command, a.option_key, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
