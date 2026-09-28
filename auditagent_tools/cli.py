"""CLI unificada de AuditAgent Toolkit.

Uso:
    auditagent <comando> [argumentos...]

Comandos disponibles:
    list                 Lista los módulos y perfiles disponibles.
    run <módulo> [...]   Ejecuta un módulo concreto.
    profile <nombre>     Ejecuta todos los módulos de un perfil.

Los argumentos tras `run` o `profile` se pasan tal cual al módulo subyacente.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

MODULES_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = MODULES_DIR.parent
MANIFEST_PATH = PACKAGE_DIR / "auditagent_manifest.json"


def _load_manifest() -> dict:
    """Carga el manifest de perfiles desde el paquete."""
    if not MANIFEST_PATH.exists():
        return {"profiles": {}}
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _list_modules() -> list[str]:
    """Lista los módulos audit_*.py disponibles en el paquete."""
    return sorted(
        p.stem
        for p in MODULES_DIR.glob("*.py")
        if p.stem not in {"__init__", "cli"}
    )


def cmd_list(args: argparse.Namespace) -> int:
    """Muestra los módulos y perfiles disponibles."""
    manifest = _load_manifest()
    modules = _list_modules()
    profiles = manifest.get("profiles", {})

    if args.json:
        print(json.dumps(
            {"modules": modules, "profiles": profiles},
            ensure_ascii=False,
            indent=2,
        ))
        return 0

    print("Módulos disponibles:")
    for name in modules:
        print(f"  - {name}")
    print()
    print("Perfiles disponibles:")
    for profile, module_list in profiles.items():
        print(f"  {profile}: {len(module_list)} módulos")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Ejecuta un módulo concreto con los argumentos indicados."""
    if args.module not in _list_modules():
        print(f"ERROR: módulo '{args.module}' no encontrado.", file=sys.stderr)
        print("Ejecuta 'auditagent list' para ver los disponibles.", file=sys.stderr)
        return 2

    module_path = MODULES_DIR / f"{args.module}.py"
    cmd = [sys.executable, str(module_path), *args.module_args]
    return subprocess.call(cmd)


def cmd_profile(args: argparse.Namespace) -> int:
    """Ejecuta todos los módulos de un perfil."""
    manifest = _load_manifest()
    profiles = manifest.get("profiles", {})

    if args.profile not in profiles:
        print(f"ERROR: perfil '{args.profile}' no encontrado.", file=sys.stderr)
        print(f"Perfiles disponibles: {', '.join(profiles) or '(ninguno)'}", file=sys.stderr)
        return 2

    modules = profiles[args.profile]
    print(f"Ejecutando perfil '{args.profile}': {len(modules)} módulos")
    print(f"Salida: {args.output_dir}")
    print()

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    failed = []
    for module in modules:
        if module not in _list_modules():
            print(f"  [SKIP] {module}: no disponible")
            continue

        module_path = MODULES_DIR / f"{module}.py"
        output_file = output_dir / f"{module}.json"

        cmd = [
            sys.executable, str(module_path), args.root,
            "--json-output", str(output_file),
        ]

        # Los módulos dinámicos necesitan --request y --command.
        if args.request and args.command:
            cmd.extend(["--request", args.request, "--command", args.command])

        print(f"  [RUN]  {module} → {output_file.name}")
        rc = subprocess.call(cmd)
        if rc != 0:
            failed.append((module, rc))
            print(f"         returncode={rc}")

    print()
    if failed:
        print(f"Completado con {len(failed)} fallos:")
        for module, rc in failed:
            print(f"  - {module}: rc={rc}")
        return 1

    print(f"Completado. {len(modules)} módulos OK.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Construye el parser principal con subcomandos."""
    parser = argparse.ArgumentParser(
        prog="auditagent",
        description="AuditAgent Toolkit — CLI unificada.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # auditagent list
    p_list = sub.add_parser("list", help="Lista módulos y perfiles disponibles.")
    p_list.add_argument("--json", action="store_true", help="Salida en JSON.")
    p_list.set_defaults(func=cmd_list)

    # auditagent run <módulo> [...]
    p_run = sub.add_parser("run", help="Ejecuta un módulo concreto.")
    p_run.add_argument("module", help="Nombre del módulo (ej. inventory).")
    p_run.add_argument("module_args", nargs=argparse.REMAINDER,
                       help="Argumentos pasados al módulo (ej. . --json-output out.json).")
    p_run.set_defaults(func=cmd_run)

    # auditagent profile <nombre> [...]
    p_profile = sub.add_parser("profile", help="Ejecuta un perfil completo.")
    p_profile.add_argument("profile", help="Nombre del perfil (rapid/standard/deep).")
    p_profile.add_argument("root", nargs="?", default=".", help="Raíz del repo a auditar.")
    p_profile.add_argument("--output-dir", required=True, help="Directorio para resultados JSON.")
    p_profile.add_argument("--request", help="Plantilla de request para módulos dinámicos.")
    p_profile.add_argument("--command", help="Plantilla de comando para módulos dinámicos.")
    p_profile.set_defaults(func=cmd_profile)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada principal."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
