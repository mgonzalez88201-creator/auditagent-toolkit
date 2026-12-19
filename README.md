# AuditAgent Toolkit

> Toolkit modular de auditoría técnica en Python. Solo biblioteca estándar. 19 módulos independientes. Contrato JSON uniforme.

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![Status](https://img.shields.io/badge/status-alpha-orange.svg)]()

## Estado del proyecto: archivado

Este proyecto **no se mantiene activamente**. Se publica tal cual (v0.2.0, alpha) como referencia técnica. Limitaciones conocidas, verificadas ejecutando el código:

- **Los perfiles `standard` y `deep` no funcionan** sin argumentos manuales: `cli.py` no pasa a cada módulo los argumentos que exige (`--request`, `--command`, `--target` o los dos JSON de `result_coherence`). Solo `rapid` se ejecuta completo. Usa `auditagent run <módulo> ...` para ejecutar módulos sueltos.
- **El paquete de PyPI 0.2.0 no incluye `auditagent_manifest.json`**, por lo que los perfiles no se encuentran tras `pip install`. Desde el repositorio sí funcionan los de `rapid`.
- **`test_runner` solo compila** los archivos Python (`py_compile`). Un `PASS` significa "compila", no "las pruebas pasan", pese al campo `confidence`.
- **Los módulos dinámicos** (`readonly_immutability`, `output_boundary`, `determinism`, `symlink_policy`, `hidden_policy`, `exclusion_policy`, `size_limits`, `binary_handling`, `permission_handling`) fueron diseñados para probar una herramienta concreta (`taller-observador`) y asumen su contrato de petición y salida JSON.
- **Puntos ciegos conocidos:** `readonly_immutability` solo vigila un workspace temporal, no detecta escrituras en el repo auditado ni en otras rutas; `symlink_policy` depende de que la ruta aparezca en la salida; `atomic_output` solo detecta escritores que truncan el archivo antes de serializar; y `atomic_output` importa código del proyecto auditado en su propio proceso, así que no debe usarse contra código no confiable.
- **Sin pruebas propias ni CI.**
- No lo uses como única base de decisiones de seguridad.

## ¿Qué es?

AuditAgent Toolkit es un conjunto de **herramientas modulares** para auditar repositorios de código. Cada módulo:

- Tiene **una sola responsabilidad**.
- Usa **solo la biblioteca estándar** de Python.
- Produce **JSON conforme a un contrato uniforme**.
- Declara **explícitamente sus limitaciones**.
- Se puede ejecutar **independientemente** del resto.

## ¿Qué audita?

| Área | Módulo | Qué detecta |
|---|---|---|
| Inventario | `inventory` | Archivos, directorios, symlinks, tamaños |
| Git | `git_state` | Estado, historial, remotos, identidades |
| Privacidad | `sensitive_data` | Secretos, correos, rutas (con redacción) |
| Escrituras | `write_surface` | APIs de escritura vía AST |
| Contratos | `json_contracts` | JSON válidos, esquemas, validadores |
| Pruebas | `test_runner` | Compilación y ejecución de tests |
| Inmutabilidad | `readonly_immutability` | Snapshots antes/después |
| Frontera de salida | `output_boundary` | Escrituras internas al repo |
| Symlinks | `symlink_policy` | Enlaces internos, externos, rotos |
| Ocultos | `hidden_policy` | include_hidden false/true |
| Exclusiones | `exclusion_policy` | `.bak`, `.egg-info`, `__pycache__` |
| Tamaños | `size_limits` | Límite-1, límite, límite+1 |
| Binarios | `binary_handling` | NUL, UTF-8, bytes inválidos |
| Permisos | `permission_handling` | chmod 000 |
| Determinismo | `determinism` | Dos ejecuciones, JSON normalizado |
| Atomicidad | `atomic_output` | Escritura atómica real |
| Coherencia | `result_coherence` | Comparación entre dos resultados |
| Puntuación | `score_module` | Score 0-100 por resultado |
| Informe | `assemble_report` | Markdown agregado |

## Instalación

### Desde PyPI (versión 0.2.0; ver limitaciones arriba)

```bash
pip install auditagent-toolkit
```
### Desde el repositorio (desarrollo)

```bash
git clone https://github.com/mgonzalez88201-creator/auditagent-toolkit.git
cd auditagent-toolkit
pip install -e .
```

### Requisitos

- Python 3.10 o superior.
- **Cero dependencias externas.**
- Funciona en Linux, macOS y Windows.

## Quickstart

### Listar módulos y perfiles

```bash
auditagent list
```

### Ejecutar un módulo concreto

```bash
auditagent run inventory . --json-output /tmp/inventory.json
```

### Ejecutar un perfil completo

```bash
auditagent profile rapid . --output-dir /tmp/audit-results
```

**Perfiles disponibles:**

- `rapid`: 6 módulos (inventario, git, privacidad, escrituras, contratos, pruebas).
- `standard`: 10 módulos (rapid + inmutabilidad, frontera, determinismo, coherencia).
- `deep`: 17 módulos (standard + symlinks, ocultos, exclusiones, límites, binarios, permisos, atomicidad).

### Generar un informe

```bash
auditagent run assemble_report /tmp/audit-results/*.json --title "Auditoría" --output /tmp/audit-results/INFORME.md
```

## Ejemplos

### Auditar un repositorio local

```bash
auditagent profile standard /ruta/al/repo --output-dir /tmp/audit
```

### Auditar solo secretos

```bash
auditagent run sensitive_data /ruta/al/repo --json-output /tmp/secrets.json
```

### Auditar inmutabilidad de una CLI externa

```bash
auditagent run readonly_immutability /ruta/al/repo --request /tmp/request.json --command 'mi-cli scan --request {request} --output {output}' --json-output /tmp/readonly.json
```

### Puntuar un resultado

```bash
auditagent run score_module /tmp/secrets.json --json-output /tmp/score.json
```

## Contrato de salida

Todos los módulos devuelven JSON conforme a `schemas/module_result.schema.json`:

```json
{
  "schema_version": "1.0",
  "module": "nombre",
  "status": "PASS | WARN | FAIL | NOT_RUN | ERROR",
  "confidence": "high | medium | low",
  "root": "/ruta/resuelta",
  "summary": {},
  "findings": [],
  "evidence": [],
  "limitations": [],
  "started_at": "2026-09-28T00:00:00+00:00",
  "finished_at": "2026-09-28T00:00:01+00:00"
}
```

Esto permite: comparar módulos, revisar un control, guardar evidencia reproducible, ensamblar informes sin re-ejecutar, integrar con CI/CD.

## Principios de diseño

1. **Solo stdlib.** Nunca dependencias externas.
2. **No escribe en el repo auditado.** Solo en `--json-output`.
3. **Cada módulo es independiente.** No requiere que otros se ejecuten antes.
4. **Contrato uniforme.** Todos respetan el mismo schema.
5. **Limitaciones explícitas.** Cada módulo declara qué NO cubre.
6. **Redacción de datos sensibles.** Nunca imprime valores coincidentes.
7. **Honestidad sobre evidencia.** Si el entorno invalida un caso, lo declara.

## Estructura del proyecto

```text
auditagent-toolkit/
├── LICENSE                    Apache 2.0
├── NOTICE                     Atribución
├── README.md                  Este archivo
├── CHANGELOG.md               Historial de versiones
├── INDEX.md                   Documentación de módulos
├── VALIDATION.md              Historial de validación
├── pyproject.toml             Metadata del paquete
├── auditagent_manifest.json   Perfiles rapid/standard/deep
├── validate_toolkit.py        Validador de sintaxis
├── SHA256SUMS.txt             Checksums de integridad
├── auditagent_tools/          19 módulos + cli.py
├── examples/                  Plantillas y casos de uso
└── schemas/                   JSON Schema del contrato
```

## Limitaciones conocidas

- Los módulos dinámicos requieren una CLI externa y una plantilla de comando.
- La extracción de rutas busca campos llamados `path` en JSON.
- La detección de secretos es heurística (regex, sin entropía).
- No sustituye aislamiento del sistema operativo.
- No demuestra ausencia de carreras TOCTOU.

Ver `VALIDATION.md` para el historial de pruebas realizadas.

## Desarrollo

### Ejecutar validación

```bash
python validate_toolkit.py
```

### Compilar todos los módulos

```bash
python -m py_compile auditagent_tools/*.py
```

## Contribuciones

Aún no se aceptan contribuciones externas. Cuando se abra el proyecto, se publicará una guía de contribución.

## Licencia

**Apache License 2.0** — ver [LICENSE](LICENSE) y [NOTICE](NOTICE).

## Autor

**Mago** — [@mgonzalez88201-creator](https://github.com/mgonzalez88201-creator)

## Estado

Versión `0.2.0` — **alpha**. Funcional pero sin tests propios ni CI.

## Enlaces

- [Documentación de módulos](INDEX.md)
- [Historial de validación](VALIDATION.md)
- [Changelog](CHANGELOG.md)
- [Manifest de perfiles](auditagent_manifest.json)
- [Contrato JSON](schemas/module_result.schema.json)
