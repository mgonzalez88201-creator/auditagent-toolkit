# Validación del paquete

El paquete fue validado antes de su entrega mediante:

```bash
python validate_toolkit.py
python -m py_compile auditagent_tools/*.py examples/MODULE_TEMPLATE.py
```

También se ejecutó `--help` sobre cada módulo y se comprobó la integridad del ZIP.

Autopruebas realizadas sobre el propio toolkit:

- `inventory`: PASS
- `json_contracts`: PASS
- `test_runner`: PASS
- `score_module`: PASS
- `sensitive_data`: WARN esperado por cadenas de ejemplo y documentación
- `write_surface`: WARN esperado porque el toolkit contiene módulos que escriben resultados externos

La función `result_coherence` se ejecutó contra los resultados `v3` del Taller Observador y obtuvo:

```text
20 archivos de escaneo
20 documentos de índice
0 rutas exclusivas
0 divergencias de hash o tamaño
37.838 bytes recalculados
2.942 tokens recalculados
Estado: PASS
```

Los módulos dinámicos requieren una CLI auditada y una solicitud JSON suministradas por el usuario. No se ejecutaron contra el repositorio local del usuario desde este entorno.
