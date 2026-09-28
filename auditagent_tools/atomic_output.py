from __future__ import annotations
import argparse
import importlib
import json
import sys
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def audit_atomic_output(root: str | Path, import_target: str) -> dict:
    """Prueba una función de escritura JSON indicada como paquete.modulo:funcion."""
    started = datetime.now(timezone.utc).isoformat()
    repo = Path(root).expanduser().resolve()
    module_name, sep, function_name = import_target.partition(":")
    if not sep:
        raise ValueError("import_target debe usar formato paquete.modulo:funcion")
    importlib.invalidate_caches()
    sys.path.insert(0, str(repo))
    findings, evidence, limitations = [], [], []
    try:
        function = getattr(importlib.import_module(module_name), function_name)
    except Exception as exc:
        sys.path.pop(0)
        return {
            "schema_version": "1.0", "module": "atomic_output", "status": "NOT_RUN",
            "confidence": "high", "root": str(repo), "summary": {"imported": False},
            "findings": [{"severity": "MEDIUM", "title": "No se pudo importar", "detail": repr(exc)}],
            "evidence": [], "limitations": [], "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(),
        }
    sys.path.pop(0)
    with tempfile.TemporaryDirectory(prefix="auditagent-atomic-") as temp:
        t = Path(temp); destination = t / "result.json"
        try:
            function(destination, {"value": 1})
            valid = json.loads(destination.read_text(encoding="utf-8")) == {"value": 1}
            evidence.append({"success_write_valid": valid, "destination_exists": destination.exists()})
            if not valid:
                findings.append({"severity": "HIGH", "title": "Escritura válida produjo contenido incorrecto", "detail": str(destination)})
        except Exception as exc:
            findings.append({"severity": "HIGH", "title": "Escritura válida falló", "detail": repr(exc)})
        before = destination.read_bytes() if destination.exists() else None
        try:
            function(destination, {"bad": object()})
            findings.append({"severity": "MEDIUM", "title": "Carga no serializable no produjo error", "detail": "Revisar serialización."})
        except Exception as exc:
            after = destination.read_bytes() if destination.exists() else None
            evidence.append({"failure_type": type(exc).__name__, "destination_preserved": before == after})
            if before != after:
                findings.append({"severity": "HIGH", "title": "Destino alterado tras fallo", "detail": "La escritura fallida cambió el archivo previo."})
        residual = [p.name for p in t.iterdir() if p != destination]
        evidence.append({"temporary_residuals": residual})
        if residual:
            findings.append({"severity": "LOW", "title": "Temporales residuales", "detail": ", ".join(residual)})
    return {
        "schema_version": "1.0", "module": "atomic_output",
        "status": "FAIL" if any(x["severity"] == "HIGH" for x in findings) else ("WARN" if findings else "PASS"),
        "confidence": "medium", "root": str(repo),
        "summary": {"imported": True, "findings": len(findings)},
        "findings": findings, "evidence": evidence,
        "limitations": ["Asume firma funcion(path, payload). No simula fallo de disco, fsync o proceso terminado abruptamente."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prueba de escritura atómica.")
    p.add_argument("root")
    p.add_argument("--target", required=True, help="paquete.modulo:funcion")
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_atomic_output(a.root, a.target)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
