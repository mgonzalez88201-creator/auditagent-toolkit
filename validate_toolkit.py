from pathlib import Path
import ast
import json
import sys

root = Path(__file__).resolve().parent
errors = []

# Directorios que no deben validarse
EXCLUDE_DIRS = {".venv", "venv", "env", "__pycache__", ".git", ".tox", ".pytest_cache"}

def is_excluded(path: Path) -> bool:
    """Comprueba si una ruta está dentro de un directorio excluido."""
    return any(part in EXCLUDE_DIRS or part.endswith(".egg-info")
               for part in path.parts)

# Validar sintaxis de módulos Python
for path in sorted((root / "auditagent_tools").glob("*.py")):
    try:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        errors.append(f"{path.name}: {exc}")

# Validar sintaxis de todos los JSON, excluyendo artefactos
json_files = [
    p for p in root.rglob("*.json")
    if not is_excluded(p.relative_to(root))
]

for path in json_files:
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{path.relative_to(root)}: {exc}")

if errors:
    print("\n".join(errors))
    sys.exit(1)

print("Toolkit válido")
print(f"Módulos Python: {len(list((root / 'auditagent_tools').glob('*.py')))}")
print(f"Archivos JSON: {len(json_files)}")