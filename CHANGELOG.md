# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es/1.1.0/)
y el proyecto sigue [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

### Estado
- Proyecto archivado. Se documentan en el README las limitaciones conocidas de la v0.2.0
  (perfiles `standard`/`deep`, manifiesto ausente en el wheel, alcance de `test_runner`).
- Sin cambios de código.

### Planeado (no se realizará salvo que el proyecto se retome)
- Tests unitarios de los 19 módulos.
- Comparación con Bandit/Semgrep.
- CI con GitHub Actions.
- Publicación en PyPI.

## [0.2.0] - 2026-09-28

### Añadido
- `LICENSE` (Apache 2.0) y `NOTICE` con atribución.
- `pyproject.toml` con metadata completa, entry point `auditagent`.
- `CHANGELOG.md`.
- Módulo `cli.py` con entry point unificado.

### Cambiado
- Estructura reorganizada en `auditagent_tools/`, `examples/`, `schemas/`.
- `__init__.py` ampliado con `__version__`, `__author__`, `__license__`.
- `README.md` ampliado con quickstart e instalación.

## [0.1.1] - 2026-09-28

### Corregido
- **B2** `test_runner.py`: eliminado bloque muerto de pytest y `import shutil`.
- **B3** `assemble_report.py`: reemplazado `lines += X or Y` por `if/else`.
- **B4** `atomic_output.py`: cleanup de `sys.path` en dos puntos.
- **B5** `atomic_output.py`: `importlib.invalidate_caches()` antes del import.

### Cambiado
- `SHA256SUMS.txt` regenerado sin artefactos `.pyc`.

## [0.1.0] - 2026-09-28

### Añadido
- Commit inicial: 19 módulos de auditoría + soporte.
- 6 módulos estáticos, 10 dinámicos, 3 de soporte.
- Contrato de salida uniforme (`schemas/module_result.schema.json`).
- Perfiles rapid/standard/deep (`auditagent_manifest.json`).
- Documentación (`INDEX.md`, `VALIDATION.md`, `README.md`).
- Configuración (`.gitignore`, `.vscode/settings.json`).
