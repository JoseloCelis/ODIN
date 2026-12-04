# Plantilla: Reporte de Medición de Trazo

## Contexto
- **Imagen:** `{{nombre_archivo}}`
- **Pipeline:** ODIN 9 etapas
- **Versión:** `{{version_git}}`
- **Fecha:** `{{fecha_iso}}`

## Verdad de terreno (GT)

| Trazo | Orilla A (px) | Orilla B (px) | Ancho GT (px) | Fuente |
|-------|---------------|---------------|---------------|--------|
| 1 | `{{gt_a1}}` | `{{gt_b1}}` | `{{gt_w1}}` | Usuario a ojo |
| 2 | `{{gt_a2}}` | `{{gt_b2}}` | `{{gt_w2}}` | Usuario a ojo |

## Resultado ODIN

| Trazo | Orilla A (px) | Orilla B (px) | Ancho medido (px) | Δ vs GT (px) | Semianchura A (px) | Semianchura B (px) |
|-------|---------------|---------------|-------------------|--------------|--------------------|--------------------|
| 1 | `{{m_a1}}` | `{{m_b1}}` | `{{m_w1}}` | `{{d1}}` | `{{s_a1}}` | `{{s_b1}}` |
| 2 | `{{m_a2}}` | `{{m_b2}}` | `{{m_w2}}` | `{{d2}}` | `{{s_a2}}` | `{{s_b2}}` |

## Parámetros de pipeline

- `PASO_RHO`: `{{paso_rho}}` px
- `percent` (umbral región): `{{percent}}`
- `UMBRAL_AMBIGUEDAD` (Hough): `{{umbral_amb}}`

## Interpretación

- **Semianchura (HWHM):** proxy del desenfoque de la orilla. Valores < 1 px = orilla nítida; > 2 px = desenfoque significativo.
- **Ventana de pertenencia:** puntos asignados solo si distancia perpendicular ≤ semianchura del pico correspondiente.
- **Selección de trazo:** por intensidad interior (franja oscura = trazo).

## Conclusión

`{{conclusion}}`

---
*Generado automáticamente desde `reports/templates/medicion_trazo.md`*
