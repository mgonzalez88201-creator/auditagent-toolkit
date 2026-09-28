from pathlib import Path
import ast
import json
import sys

root = Path(__file__).resolve().parent
errors = []

for path in sorted((root / "auditagent_tools").glob("*.py")):
    try:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        errors.append(f"{path.name}: {exc}")

for path in sorted(root.rglob("*.json")):
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{path.relative_to(root)}: {exc}")

if errors:
    print("\n".join(errors))
    sys.exit(1)

print("Toolkit válido")
print(f"Módulos Python: {len(list((root / 'auditagent_tools').glob('*.py')))}")
print(f"Archivos JSON: {len(list(root.rglob('*.json')))}")
