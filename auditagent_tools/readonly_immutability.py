from __future__ import annotations
import argparse
import hashlib
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_readonly_immutability(
    root: str | Path,
    request_template: str | Path,
    command_template: str,
    timeout_seconds: int = 120
) -> dict:
    """Ejecuta una herramienta contra un workspace temporal y compara snapshot antes/después."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    template = Path(request_template).expanduser().resolve()
    def snapshot(base: Path) -> dict:
        out = {}
        for p in sorted(base.rglob("*")):
            if p.is_file() and not p.is_symlink():
                raw = p.read_bytes()
                st = p.stat()
                out[p.relative_to(base).as_posix()] = {
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "size": st.st_size, "mtime_ns": st.st_mtime_ns, "mode": st.st_mode
                }
        return out
    with tempfile.TemporaryDirectory(prefix="auditagent-ro-") as temp:
        temp_path = Path(temp)
        workspace = temp_path / "workspace"
        workspace.mkdir()
        (workspace / "nested").mkdir()
        (workspace / "alpha.txt").write_text("alpha\n", encoding="utf-8")
        (workspace / "nested" / "beta.md").write_text("beta\n", encoding="utf-8")
        req = json.loads(template.read_text(encoding="utf-8"))
        req["root"] = str(workspace)
        request = temp_path / "request.json"
        request.write_text(json.dumps(req, ensure_ascii=False, indent=2), encoding="utf-8")
        output = temp_path / "output.json"
        before = snapshot(workspace)
        cmd = [x.format(request=str(request), output=str(output), root=str(workspace)) for x in shlex.split(command_template)]
        env = os.environ.copy()
        env.update({"PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": temp})
        cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
        after = snapshot(workspace)
        changed = {
            key: {"before": before.get(key), "after": after.get(key)}
            for key in sorted(set(before) | set(after))
            if before.get(key) != after.get(key)
        }
    findings = []
    if changed:
        findings.append({"severity": "HIGH", "title": "Workspace modificado", "detail": f"{len(changed)} entradas cambiaron."})
    if cp.returncode != 0:
        findings.append({"severity": "MEDIUM", "title": "Comando auditado falló", "detail": cp.stderr[-2000:]})
    return {
        "schema_version": "1.0", "module": "readonly_immutability",
        "status": "FAIL" if changed else ("WARN" if cp.returncode else "PASS"),
        "confidence": "high", "root": str(repo),
        "summary": {"returncode": cp.returncode, "changed_entries": len(changed), "output_created": output.exists()},
        "findings": findings,
        "evidence": [{"command": cmd, "changes": changed, "stdout": cp.stdout[-4000:], "stderr": cp.stderr[-4000:]}],
        "limitations": ["Demuestra solo el caso temporal ejecutado; no impide carreras ni escrituras por rutas no cubiertas."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba independiente de inmutabilidad.")
    p.add_argument("root")
    p.add_argument("--request", required=True)
    p.add_argument("--command", required=True, help="Use {request}, {output} y {root}.")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_readonly_immutability(a.root, a.request, a.command, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
