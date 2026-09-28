from __future__ import annotations
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

def audit_result_coherence(scan_result: str | Path, index_result: str | Path) -> dict:
    """Compara rutas, tamaños, hashes y sumarios de dos resultados JSON."""
    started = datetime.now(timezone.utc).isoformat()
    scan_path = Path(scan_result).expanduser().resolve()
    index_path = Path(index_result).expanduser().resolve()
    scan = json.loads(scan_path.read_text(encoding="utf-8"))
    index = json.loads(index_path.read_text(encoding="utf-8"))
    scan_files = {
        x["path"]: x for x in scan.get("entries", [])
        if isinstance(x, dict) and x.get("kind") == "file" and isinstance(x.get("path"), str)
    }
    index_docs = {
        x["path"]: x for x in index.get("documents", [])
        if isinstance(x, dict) and isinstance(x.get("path"), str)
    }
    scan_paths, index_paths = set(scan_files), set(index_docs)
    only_scan, only_index = sorted(scan_paths - index_paths), sorted(index_paths - scan_paths)
    mismatches = []
    for path in sorted(scan_paths & index_paths):
        for field in ("size_bytes", "sha256"):
            if scan_files[path].get(field) != index_docs[path].get(field):
                mismatches.append({
                    "path": path, "field": field,
                    "scan": scan_files[path].get(field), "index": index_docs[path].get(field)
                })
    scan_bytes = sum(int(x.get("size_bytes", 0)) for x in scan_files.values())
    index_bytes = sum(int(x.get("size_bytes", 0)) for x in index_docs.values())
    token_sum = sum(int(x.get("token_count", 0)) for x in index_docs.values())
    findings = []
    if only_scan: findings.append({"severity": "MEDIUM", "title": "Solo en escaneo", "detail": ", ".join(only_scan)})
    if only_index: findings.append({"severity": "HIGH", "title": "Solo en índice", "detail": ", ".join(only_index)})
    if mismatches: findings.append({"severity": "HIGH", "title": "Hashes o tamaños divergentes", "detail": f"{len(mismatches)} diferencias."})
    if scan.get("summary", {}).get("total_bytes") != scan_bytes:
        findings.append({"severity": "MEDIUM", "title": "Resumen de bytes del escaneo inconsistente", "detail": f"declarado={scan.get('summary', {}).get('total_bytes')} recalculado={scan_bytes}"})
    if index.get("summary", {}).get("tokens") != token_sum:
        findings.append({"severity": "MEDIUM", "title": "Resumen de tokens inconsistente", "detail": f"declarado={index.get('summary', {}).get('tokens')} recalculado={token_sum}"})
    return {
        "schema_version": "1.0", "module": "result_coherence",
        "status": "FAIL" if any(x["severity"] == "HIGH" for x in findings) else ("WARN" if findings else "PASS"),
        "confidence": "high", "root": str(scan.get("root") or index.get("root") or ""),
        "summary": {
            "scan_files": len(scan_files), "index_documents": len(index_docs),
            "only_scan": len(only_scan), "only_index": len(only_index),
            "mismatches": len(mismatches), "scan_bytes_recalculated": scan_bytes,
            "index_bytes_recalculated": index_bytes, "tokens_recalculated": token_sum
        },
        "findings": findings,
        "evidence": [{"only_scan": only_scan, "only_index": only_index, "mismatches": mismatches}],
        "limitations": ["No valida semántica de tokenización ni conformidad completa con JSON Schema."],
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Coherencia independiente entre escaneo e índice.")
    p.add_argument("scan_result")
    p.add_argument("index_result")
    p.add_argument("--json-output")
    a = p.parse_args()
    r = audit_result_coherence(a.scan_result, a.index_result)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    Path(a.json_output).write_text(s + "\n", encoding="utf-8") if a.json_output else print(s)
