from __future__ import annotations
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

def assemble_audit_report(result_files: list[str | Path], title: str = "Informe AuditAgent") -> str:
    """Combina resultados ya generados; no ejecuta módulos ni altera el repositorio."""
    rows, findings, limitations = [], [], []
    for item in result_files:
        path = Path(item).expanduser().resolve()
        data = json.loads(path.read_text(encoding="utf-8"))
        rows.append((data.get("module", path.stem), data.get("status", "?"), data.get("confidence", "?"), path.name))
        for finding in data.get("findings", []):
            findings.append((data.get("module", path.stem), finding))
        for limitation in data.get("limitations", []):
            limitations.append((data.get("module", path.stem), limitation))
    order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "OBSERVATION": 4}
    findings.sort(key=lambda x: order.get(x[1].get("severity", "OBSERVATION"), 9))
    lines = [
        f"# {title}", "",
        f"Generado: {datetime.now(timezone.utc).isoformat()}", "",
        "## Módulos", "",
        "| Módulo | Estado | Confianza | Archivo |",
        "|---|---|---|---|",
    ]
    lines += [f"| {m} | {s} | {c} | `{f}` |" for m, s, c, f in rows]
    lines += ["", "## Hallazgos", ""]
    if findings:
        for module, finding in findings:
            lines += [
                f"### {finding.get('severity', 'OBSERVATION')} — {finding.get('title', 'Sin título')}",
                f"- Módulo: `{module}`",
                f"- Detalle: {finding.get('detail', '')}",
                f"- Ruta: `{finding.get('path')}`" if finding.get("path") else "- Ruta: no especificada",
                ""
            ]
    else:
        lines += ["No se registraron hallazgos.", ""]
    lines += ["## Limitaciones", ""]
    if limitations:
        lines += [f"- `{module}`: {limitation}" for module, limitation in limitations]
    else:
        lines += ["- Ninguna declarada."]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Ensambla un informe Markdown desde resultados modulares.")
    p.add_argument("result_files", nargs="+")
    p.add_argument("--title", default="Informe AuditAgent")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    Path(a.output).write_text(assemble_audit_report(a.result_files, a.title), encoding="utf-8")
    print(a.output)
