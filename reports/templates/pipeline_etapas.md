# Plantilla: Ejecución de Pipeline por Etapas

## Imagen
- **Archivo:** `{{nombre_archivo}}`
- **Dimensiones:** `{{ancho}}x{{alto}}` px
- **Tipo:** `{{tipo_imagen}}`

## Etapas

| # | Etapa | Entrada | Salida | Métrica clave | Estado |
|---|-------|---------|--------|---------------|--------|
| ① | Kernel derivada-gaussiana | Imagen gris | Gx, Gy | σ = `{{sigma}}` | `{{s1}}` |
| ② | Magnitud y fase | Gx, Gy | Mag, Fase | Mag max = `{{mag_max}}` | `{{s2}}` |
| ③ | NMS (subpíxel) | Mag, Fase | GNMaxS | Puntos borde = `{{n_puntos}}` | `{{s3}}` |
| ④ | Otsu/Rosin | GNMaxS | uOtsu, uRosin | uOtsu = `{{uotsu}}` | `{{s4}}` |
| ⑤ | Doble umbral | GNMaxS, uOtsu | HighE, LowE | Fuertes/Débiles = `{{n_f}}/{{n_d}}` | `{{s5}}` |
| ⑥ | Histéresis | HighE, LowE | DetectedEdges | Finales = `{{n_final}}` | `{{s6}}` |
| ⑦ | Hough círculos | DetectedEdges | Centro aprox | (cx, cy) = `{{cx}}, {{cy}}` | `{{s7}}` |
| ⑧ | Filtro anillo ±10px | Centro + bordes | Puntos filtrados | N = `{{n_filtrados}}` | `{{s8}}` |
| ⑨ | Ajuste círculo (LSC) | Puntos filtrados | (x, y, r) | r = `{{radio}}` px | `{{s9}}` |

## Medición de trazo (si aplica)

- **Theta dominante:** `{{theta}}` rad
- **Orillas detectadas:** `{{orillas}}`
- **Anchos medidos:** `{{anchos}}` px
- **Semianchuras:** `{{semianchuras}}` px

## Observaciones

`{{observaciones}}`

---
*Generado automáticamente desde `reports/templates/pipeline_etapas.md`*
