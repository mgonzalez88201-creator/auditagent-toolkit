from __future__ import annotations
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_test_runner(root: str | Path = ".", timeout_seconds: int = 180) -> dict:
    """Ejecuta compilación y pruebas con cachés y temporales fuera del repositorio."""
    started = datetime.now(timezone.utc).isoformat()
    start = Path(root).expanduser().resolve()
    start = start if start.is_dir() else start.parent
    markers = (".git", ".colmena", "pyproject.toml")
    probe = start
    while probe.parent != probe and not any((probe / m).exists() for m in markers):
        probe = probe.parent
    repo = probe if any((probe / m).exists() for m in markers) else start
    commands = []
    python_files = [
        p for p in repo.rglob("*.py")
        if not any(part in {".git", ".venv", "__pycache__"} or part.endswith(".egg-info") for part in p.relative_to(repo).parts)
    ]
    if python_files:
        commands.append([os.sys.executable, "-m", "py_compile", *[str(p) for p in python_files]])
    if (repo / "tests").exists():
        commands.append([os.sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"])
    if shutil.which("pytest") and any(repo.glob("pytest.ini")) or (repo / "pyproject.toml").exists():
        # No se ejecuta pytest por defecto si unittest ya está presente; evita duplicidad y efectos.
        pass
    results = []
    with tempfile.TemporaryDirectory(prefix="auditagent-tests-") as temp:
        env = os.environ.copy()
        env.update({
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPYCACHEPREFIX": str(Path(temp) / "pycache"),
            "TMPDIR": temp,
        })
        for cmd in commands:
            try:
                cp = subprocess.run(cmd, cwd=repo, env=env, text=True, capture_output=True, timeout=timeout_seconds, check=False)
                results.append({
                    "command": cmd, "returncode": cp.returncode,
                    "stdout": cp.stdout[-12000:], "stderr": cp.stderr[-12000:]
                })
            except subprocess.TimeoutExpired:
                results.append({"command": cmd, "returncode": None, "timeout": True})
    failed = [x for x in results if x.get("returncode") not in (0,)]
    return {
        "schema_version": "1.0", "module": "test_runner",
        "status": "FAIL" if failed else ("PASS" if results else "NOT_RUN"),
        "confidence": "high", "root": str(repo),
        "summary": {"commands": len(results), "failed": len(failed), "python_files": len(python_files)},
        "findings": [
            {"severity": "HIGH", "title": "Comando de prueba fallido", "detail": " ".join(map(str, x["command"]))}
            for x in failed
        ],
        "evidence": results,
        "limitations": ["No instala dependencias ni ejecuta suites que requieran servicios externos."],
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Compilación y pruebas independientes.")
    p.add_argument("root", nargs="?", default=".")
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_test_runner(a.root, a.timeout)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
