# Ejemplos para Taller Observador

Desde la raíz del repositorio:

```bash
mkdir -p /tmp/auditagent-results
```

## Perfil rápido

```bash
python auditagent_tools/inventory.py . \
  --json-output /tmp/auditagent-results/inventory.json

python auditagent_tools/git_state.py . \
  --json-output /tmp/auditagent-results/git_state.json

python auditagent_tools/sensitive_data.py . \
  --json-output /tmp/auditagent-results/sensitive_data.json

python auditagent_tools/write_surface.py . \
  --json-output /tmp/auditagent-results/write_surface.json

python auditagent_tools/json_contracts.py . \
  --json-output /tmp/auditagent-results/json_contracts.json

python auditagent_tools/test_runner.py . \
  --json-output /tmp/auditagent-results/test_runner.json
```

## Inmutabilidad del escáner

```bash
python auditagent_tools/readonly_immutability.py . \
  --request state/scan.request.json \
  --command 'taller-observador scan --request {request} --output {output}' \
  --json-output /tmp/auditagent-results/readonly_scan.json
```

## Frontera de salida

```bash
python auditagent_tools/output_boundary.py . \
  --request state/scan.request.json \
  --command 'taller-observador scan --request {request} --output {output}' \
  --json-output /tmp/auditagent-results/output_boundary.json
```

## Symlinks

```bash
python auditagent_tools/symlink_policy.py . \
  --request state/scan.request.json \
  --command 'taller-observador scan --request {request} --output {output}' \
  --json-output /tmp/auditagent-results/symlink_policy.json
```

## Ocultos

```bash
python auditagent_tools/hidden_policy.py . \
  --request state/scan.request.json \
  --command 'taller-observador scan --request {request} --output {output}' \
  --json-output /tmp/auditagent-results/hidden_policy.json
```

## Exclusiones

```bash
python auditagent_tools/exclusion_policy.py . \
  --request state/scan.request.json \
  --command 'taller-observador scan --request {request} --output {output}' \
  --json-output /tmp/auditagent-results/exclusion_policy.json
```

## Determinismo

```bash
python auditagent_tools/determinism.py . \
  --request state/index.request.json \
  --command 'taller-observador index --request {request} --output {output}' \
  --json-output /tmp/auditagent-results/determinism_index.json
```

## Escritura atómica

El import puede requerir `PYTHONPATH=src`:

```bash
PYTHONPATH=src python auditagent_tools/atomic_output.py . \
  --target taller_observador.common:atomic_write_json \
  --json-output /tmp/auditagent-results/atomic_output.json
```

## Coherencia de resultados

```bash
python auditagent_tools/result_coherence.py \
  ~/Escritorio/scan.result.v3.json \
  ~/Escritorio/index.result.v3.json \
  --json-output /tmp/auditagent-results/result_coherence.json
```

## Informe agregado opcional

```bash
python auditagent_tools/assemble_report.py \
  /tmp/auditagent-results/*.json \
  --title "Auditoría modular del Taller Observador" \
  --output /tmp/auditagent-results/INFORME.md
```
