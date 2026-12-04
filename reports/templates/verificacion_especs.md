# Plantilla: Verificación de Specs ODD

## Feature
- **Nombre:** `{{feature_nombre}}`
- **Archivo ODD:** `odd/tasks/{{feature_slug}}.md`
- **Commit(s):** `{{commits}}`

## Specs (S#)

| Spec | Descripción (verbatim) | Veredicto | Evidencia (archivo:línea) |
|------|------------------------|-----------|---------------------------|
| S1 | `{{s1_desc}}` | `{{s1_veredicto}}` | `{{s1_evidencia}}` |
| S2 | `{{s2_desc}}` | `{{s2_veredicto}}` | `{{s2_evidencia}}` |
| S3 | `{{s3_desc}}` | `{{s3_veredicto}}` | `{{s3_evidencia}}` |

## Tasks (T#)

| Task | Specs | Qué | Ruta | Commit | Estado |
|------|-------|-----|------|--------|--------|
| T1 | `{{t1_specs}}` | `{{t1_que}}` | `{{t1_ruta}}` | `{{t1_commit}}` | `{{t1_estado}}` |
| T2 | `{{t2_specs}}` | `{{t2_que}}` | `{{t2_ruta}}` | `{{t2_commit}}` | `{{t2_estado}}` |

## Tests

- Unitarios: `{{test_unit}}` passed
- Propiedades (Hypothesis): `{{test_prop}}` passed
- Integración: `{{test_int}}` passed
- Suite completa: `{{test_total}}` passed

## Riesgo

`{{riesgo}}`

---
*Generado automáticamente desde `reports/templates/verificacion_especs.md`*
