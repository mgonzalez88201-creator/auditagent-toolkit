# Índice — AuditAgent Toolkit modular

## Objetivo

Este paquete reemplaza una guía monolítica por herramientas auditables de forma independiente. Cada archivo tiene una responsabilidad principal, usa únicamente la biblioteca estándar de Python y produce JSON conforme a `schemas/module_result.schema.json`.

La crítica de Copilot se incorporó de tres maneras:

1. **Menor carga operativa:** perfiles rápido, estándar y profundo.
2. **Balance entre profundidad y practicidad:** cada módulo declara límites y confianza.
3. **Evaluación del proceso:** `score_module.py` puntúa cada herramienta por separado.

## Principios

- No hay rutas fijas.
- La raíz puede proporcionarse desde cualquier directorio.
- Los módulos estáticos autodetectan `.git`, `.colmena` o archivos de proyecto.
- Los módulos dinámicos aceptan una plantilla de comando con `{request}`, `{output}` y `{root}`.
- Las pruebas crean workspaces bajo el directorio temporal del sistema.
- Los resultados pueden escribirse fuera del repositorio con `--json-output`.
- Ningún módulo necesita que todos los demás sean ejecutados.
- Las limitaciones se incluyen en cada salida, evitando conclusiones absolutas.

## Perfiles

### Rápido

Inventario, Git, privacidad, escrituras, contratos y pruebas existentes.

### Estándar

Añade inmutabilidad, frontera de salida, determinismo y coherencia de resultados.

### Profundo

Añade symlinks, ocultos, exclusiones, límites, binarios, permisos y atomicidad.

## Módulos

| Archivo | Función principal | Categoría | Lógica | Fortaleza |
|---|---|---|---|---|
| `inventory.py` | `audit_inventory` | Inventario | Descubre raíz, archivos, directorios, symlinks y tamaños. | No ejecuta código y no depende de nombres fijos. |
| `git_state.py` | `audit_git_state` | Git | Inspecciona estado, historial, remotos e identidades. | Separa privacidad de contenido y metadatos. |
| `sensitive_data.py` | `audit_sensitive_data` | Privacidad | Busca secretos, correos y rutas locales con redacción. | Nunca imprime el valor coincidente. |
| `write_surface.py` | `audit_write_surface` | Escrituras | Analiza AST de Python para localizar APIs de escritura. | No confunde automáticamente escritura con vulnerabilidad. |
| `json_contracts.py` | `audit_json_contracts` | Contratos | Valida JSON y detecta esquemas y uso probable. | Distingue esquema existente de esquema aplicado. |
| `test_runner.py` | `audit_test_runner` | Pruebas | Compila y ejecuta pruebas con cachés externas. | Reduce escrituras accidentales en el repositorio. |
| `readonly_immutability.py` | `audit_readonly_immutability` | Solo lectura | Compara snapshots antes y después. | Prueba cualquier CLI mediante plantilla de comando. |
| `output_boundary.py` | `audit_output_boundary` | Frontera | Prueba cuatro rutas internas equivalentes. | Normaliza rutas y detecta creación accidental. |
| `symlink_policy.py` | `audit_symlink_policy` | Symlinks | Crea enlaces internos, externos y rotos. | No depende del nombre del ejecutable. |
| `hidden_policy.py` | `audit_hidden_policy` | Ocultos | Compara include_hidden false/true. | Parámetro configurable mediante clave punteada. |
| `exclusion_policy.py` | `audit_exclusion_policy` | Exclusiones | Prueba respaldos, resultados, egg-info y cachés. | Corpus sintético reproducible. |
| `size_limits.py` | `audit_size_limits` | Tamaños | Prueba límite-1, límite y límite+1. | Semántica del límite visible y reusable. |
| `binary_handling.py` | `audit_binary_handling` | Binarios | Prueba NUL, bytes inválidos, UTF-8 y vacío. | Aísla errores de decodificación. |
| `permission_handling.py` | `audit_permission_handling` | Permisos | Prueba chmod 000 y declara si el entorno invalida el caso. | No finge evidencia bajo root. |
| `determinism.py` | `audit_determinism` | Determinismo | Ejecuta dos veces y elimina claves variables. | Lista configurable de claves ignoradas. |
| `atomic_output.py` | `audit_atomic_output` | Atomicidad | Importa y prueba una función concreta. | Evalúa éxito, fallo y temporales residuales. |
| `result_coherence.py` | `audit_result_coherence` | Coherencia | Recalcula rutas, hashes, bytes y tokens. | No confía en los sumarios del sistema. |
| `score_module.py` | `score_module_result` | Puntuación | Puntúa un resultado aislado. | Permite juzgar módulos sin ejecutar toda la suite. |
| `assemble_report.py` | `assemble_audit_report` | Informe | Combina resultados ya existentes. | Orquestación opcional, sin volver a ejecutar auditorías. |

## Contrato de salida

Cada módulo devuelve:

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
  "limitations": []
}
```

Esto permite:

- comparar herramientas;
- revisar un solo control;
- guardar evidencia;
- puntuar resultados;
- ensamblar un informe sin repetir ejecuciones.

## Ejecución general

```bash
python auditagent_tools/NOMBRE.py --help
```

Ejemplo estático:

```bash
python auditagent_tools/sensitive_data.py /ruta/al/proyecto   --json-output /tmp/sensitive_data.json
```

Ejemplo dinámico:

```bash
python auditagent_tools/readonly_immutability.py /ruta/al/proyecto   --request /ruta/al/request.json   --command 'programa scan --request {request} --output {output}'   --json-output /tmp/readonly.json
```

## Robustez frente a cambios de nombres

Los módulos no presuponen nombres como `taller-observador`, `scanner.py` o `state/scan.request.json`.

- La ruta del repositorio es parámetro.
- La solicitud es parámetro.
- El comando es una plantilla.
- Las opciones internas pueden configurarse mediante `--option-key`.
- La función atómica se indica mediante `paquete.modulo:funcion`.
- Los resultados de coherencia se proporcionan como archivos explícitos.

## Juicio independiente

Para puntuar un único módulo:

```bash
python auditagent_tools/score_module.py /tmp/resultado.json
```

La puntuación no pretende representar el proyecto completo. Solo evalúa el estado, confianza y hallazgos del módulo seleccionado.

## Informe opcional

```bash
python auditagent_tools/assemble_report.py   /tmp/auditagent-results/*.json   --output /tmp/auditagent-results/INFORME.md
```

El ensamblador no ejecuta pruebas. Solo combina evidencia ya generada.

## Fortalezas globales

- Biblioteca estándar únicamente.
- Sin instalación obligatoria.
- Ejecución independiente.
- Corpus temporal y desechable para pruebas dinámicas.
- Redacción de coincidencias sensibles.
- Salida estructurada y versionada.
- Confianza y limitaciones explícitas.
- Compatible con uso manual, Copilot o un futuro agente `auditagent`.
- Reutilizable en proyectos con CLI y contratos diferentes.

## Límites globales

- Las pruebas dinámicas requieren una plantilla de comando correcta.
- La extracción de rutas desde resultados busca campos llamados `path`.
- La detección de secretos es heurística.
- Ningún módulo sustituye aislamiento de sistema operativo.
- Las pruebas temporales no demuestran ausencia de carreras TOCTOU.
- La puntuación modular no debe sumarse mecánicamente para producir una garantía global.

## Contenido del paquete

```text
auditagent_toolkit/
├── INDEX.md
├── auditagent_manifest.json
├── schemas/
│   └── module_result.schema.json
├── examples/
│   ├── MODULE_TEMPLATE.py
│   └── TALLER_OBSERVADOR.md
└── auditagent_tools/
    ├── __init__.py
    ├── inventory.py
    ├── git_state.py
    ├── sensitive_data.py
    ├── write_surface.py
    ├── json_contracts.py
    ├── test_runner.py
    ├── readonly_immutability.py
    ├── output_boundary.py
    ├── symlink_policy.py
    ├── hidden_policy.py
    ├── exclusion_policy.py
    ├── size_limits.py
    ├── binary_handling.py
    ├── permission_handling.py
    ├── determinism.py
    ├── atomic_output.py
    ├── result_coherence.py
    ├── score_module.py
    └── assemble_report.py
```
