from __future__ import annotations
import argparse
import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

def audit_git_state(root: str | Path = ".") -> dict:
    """Audita estado, historial, ignorados e identidad Git sin modificar el repositorio."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    def run(*args: str) -> tuple[int, str, str]:
        cp = subprocess.run(
            ["git", *args], cwd=repo, text=True,
            capture_output=True, timeout=30, check=False
        )
        return cp.returncode, cp.stdout.strip(), cp.stderr.strip()
    code, top, err = run("rev-parse", "--show-toplevel")
    if code != 0:
        return {
            "schema_version": "1.0", "module": "git_state", "status": "NOT_RUN",
            "confidence": "high", "root": str(repo), "summary": {"is_git_repo": False},
            "findings": [{"severity": "OBSERVATION", "title": "No es repositorio Git", "detail": err or "git rev-parse falló"}],
            "evidence": [], "limitations": [], "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(),
        }
    repo = Path(top)
    _, status, _ = run("status", "--short", "--branch", "--ignored")
    _, tracked, _ = run("ls-files")
    _, history, _ = run("log", "--format=%H%x09%an%x09%ae%x09%s", "--all", "-n", "100")
    _, remotes, _ = run("remote", "-v")
    findings = []
    email_pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    identities = []
    for line in history.splitlines():
        parts = line.split("\t")
        if len(parts) >= 4:
            commit, name, email, subject = parts[:4]
            identities.append({"commit": commit, "name": name, "email": email, "subject": subject})
            if email_pattern.match(email) and not email.endswith((".invalid", "@users.noreply.github.com")):
                findings.append({
                    "severity": "LOW", "title": "Correo personal o publicable en historial",
                    "detail": f"El commit {commit[:12]} contiene una dirección de correo no anonimizada.",
                    "path": ".git"
                })
    dirty = any(
        line and not line.startswith("##") and not line.startswith("!!")
        for line in status.splitlines()
    )
    if dirty:
        findings.append({"severity": "LOW", "title": "Árbol de trabajo con cambios", "detail": "Existen cambios no confirmados o no rastreados."})
    return {
        "schema_version": "1.0", "module": "git_state",
        "status": "WARN" if findings else "PASS",
        "confidence": "high", "root": str(repo),
        "summary": {
            "is_git_repo": True,
            "dirty": dirty,
            "tracked_files": len([x for x in tracked.splitlines() if x]),
            "commits_inspected": len(identities),
            "remotes": len([x for x in remotes.splitlines() if x]),
        },
        "findings": findings,
        "evidence": [{"status": status, "identities": identities, "remotes": remotes.splitlines()}],
        "limitations": ["La ausencia de secretos en el historial requiere un módulo específico de contenido sensible."],
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Auditoría Git independiente.")
    p.add_argument("root", nargs="?", default=".")
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_git_state(a.root)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
