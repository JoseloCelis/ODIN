# Procedencia de la definición del ancho del trazo (issue #214)

`MedicionTrazo` no registra qué definición produjo `ancho` y el export no lo
dice: un número sin su procedencia no es auditable.

## Specs

- **S1** — «**Modelo**: campo en `MedicionTrazo` que declare la definición usada (`"perfil"` | `"rectas"`), fijado por `medir_trazo` según el camino que tomó. Es capa pura: sin `gi` y sin I/O.»
- **S2** — «**Export**: agregar la definición a la fila de líneas, como **columna al final** (`_celdas_lineas` + `COLUMNAS_LINEAS`), para que quien lea las 15 columnas actuales por índice siga funcionando.»
- **S3** — «Dos mediciones sobre la misma imagen, una con `rhos`/`imagen` y otra sin, producen filas que **se distinguen** en la columna nueva.»
- **S4** — «Los valores numéricos de las 15 columnas existentes no cambian.»
- **S5** — «La cabecera nueva aparece en CSV y en XLSX, en la misma posición.»
- **S6** — «Un consumidor que lea por **índice** las 15 columnas actuales sigue leyendo lo mismo (verificado con un test que lee la fila por índice).»
- **S7** — «una fila exportada por cada definición, y el caso `None` sin fila.»
- **S8** — Fuera de alcance: «Mostrar los valores y la geometría en la UI» (épica #140) y «Cambiar la definición de la medida o el algoritmo».

## Tasks

| ID | Qué | Specs | Commit |
| --- | --- | --- | --- |
| T1 | Campo de definición en `MedicionTrazo`, fijado por `medir_trazo` en cada camino | S1 | — |
| T2 | Columna nueva al final en `COLUMNAS_LINEAS` y `_celdas_lineas` (CSV y XLSX) | S2, S5 | — |
| T3 | Tests: una fila por definición, `None` sin fila, lectura por índice de las 15 columnas actuales | S3, S4, S6, S7 | — |

## Log

- **L1** — Decisión del usuario (2026-12-16): «Hacer #214 primero» — aprueba el campo en `MedicionTrazo` y la columna nueva al final del export; después el overlay de #215 con la etiqueta de procedencia completa.
- **L2** — Implementado T1-T3 por `gentle-ai-worker` (RED 9 failed / 1 passed → GREEN 10 passed; `src/odin/Ajustes/models/trazo_linea.py`: `MedicionTrazo.definicion` obligatorio, `medir_trazo` fija `"perfil"` si `bordes is not None` y `"rectas"` en el resto; `salida_mediciones.py`: `definicion` última columna en `COLUMNAS_LINEAS`/`TIPOS_LINEAS`/`_celdas_lineas`; `main_controller.py`: la traslación de marco propaga `definicion`).
- **L3** — Los 3 archivos de test fuera de superficies que fijaban el contrato viejo de 15 columnas (`tests/unit/test_salida_mediciones.py`, `_prop.py`, `_xlsx.py`) se actualizaron en la misma rama: cabecera/fila byte-exactas a 16 columnas, fixtures con `definicion`, `_verificar_numeros` acotado a `fila[4:15]`, columna de texto al final en XLSX.
- **L4** — Verificación final (2026-12-16): `python3 -m pytest tests -q` → **731 passed, 1 xfailed**, exit 0 (0 skipped).
