# Círculo robusto (Fase 1 de `odd/specs/roadmap-migracion.md`)

Migra `CodigoMatlab/Circulo_MC.m` y `CodigoMatlab/Circulo2.m` como modelos puros de
`Ajustes`, con la política de banda derivada de residuales medidos en vez de heredar
`banda=65` y `step=0.1`.

## Specs

**S1 — `circulo_mc` es Gauss-Newton geométrico con la nube centrada.**
Replica `Circulo_MC.m`: centra en el centroide, inicializa con `Circulo_simple`, y aplica
`J = [-Δx/r, -Δy/r, -1]`, `sol = (JᵀJ)⁻¹Jᵀ(-d)`, hasta `‖(px,py,pr)‖ ≤ 1e-10` con **tope
32 iteraciones** (`Circulo_MC.m:25` no tiene tope: es un `while` que puede no terminar).
Devuelve `(x, y, r)` en coordenadas originales.

Medido (`/tmp/medir_circulo_gn.py`, anillos de 3000 puntos, hueco 60°): converge en **1–3
iteraciones**; el radio gana en sesgo, no en RMS — con σ=2 px el error de radio baja de
`1.02e-02` (Kåsa) a `3.2e-03` px, y el RMS radial es idéntico en los dos métodos porque
optimizan la misma familia de objetivo.

**S2 — `circulo_mc` valida y falla ruidoso, nunca en silencio.**
Reusa las guardas de `Circulo_simple`: `TypeError` si no es `np.ndarray`, `ValueError` si
la forma no es `(N, 2)`, si `N < 3`, o si los puntos son colineales (número de condición
normalizado > `UMBRAL_CONDICION_NORMALIZADA`). Las propaga sin envolverlas. Nunca devuelve
`NaN` ni `inf`: si `r` deja de ser finito o positivo en alguna iteración, `ValueError`.

**S3 — `circulo_robusto` poda por banda sin constantes en px.**
Firma `circulo_robusto(puntos_iniciales, puntos_totales) -> (x, y, r, aceptados, pv)`,
equivalente a `Circulo2(puntos0, puntos1)`. La banda se deriva del dato, nunca de una
constante:

- `banda ← cuantil 0.90` de los residuales del ajuste inicial. Se usa el cuantil y no el
  MAD porque el sesgo del ajuste inicial **no es ruido**: con 20 % de outliers el radio
  inicial se desvía 8 px y su MAD sigue en 0.7 px; una banda de `3·MAD` no acepta nada
  (medido, primera política de `medir2.py`).
- `piso ← 2·σ̂` con `σ̂ = 1.4826 · MAD(residuales)` recalculado por iteración.
- `banda ← max(banda · 0.6, piso)`; tope 32 iteraciones.
- Guarda de supervivientes: si los aceptados caen por debajo del 20 % de los iniciales,
  se detiene y devuelve lo último aceptado (`Circulo2.m:18`).
- `pv = max(res) - min(res)` sobre los aceptados, igual que `circulo_simple.py` y
  `Circulo2.m:46`.
- Los rechazos son **monótonos**: un punto descartado no vuelve, como en el original.

**S4 — La banda relativa se justifica con la medición, no con el gusto.**

| Política | Iteraciones | GN internas | Inliers retenidos (de 3000) | Error de radio σ=0.5 / 1 / 2 px |
|---|---|---|---|---|
| Heredada `65 → 0.3`, paso `0.1` | 647 | 2757–2789 | 1690 / 956 / 700 | `1.8e-02` / `2.7e-02` / `1.2e-01` |
| `q90`, `×0.5–0.7`, piso `2σ̂` | 4–12 | 20–46 | 2661–2934 | `2.0e-03`–`2.8e-02` |

La banda heredada **no es sólo lenta: es incorrecta**. Su piso de 0.3 px es menor que el
ruido del sensor, así que en cada imagen descarta inliers reales y el error de radio
**crece con el ruido** (0.119 px con σ=2). La banda relativa retiene el 89–98 % de los
puntos verdaderos y se detiene en el ruido, no en un número fijo: ~60–130× menos cómputo y
hasta 40× menos error de radio.

**S5 — `puntos_iniciales` y `puntos_totales` no se confunden.**
`puntos_iniciales` es el subconjunto ya filtrado por `find_circle` (anillo de tolerancia) y
es el que hace el primer ajuste; `puntos_totales` son todos los bordes y es el que se poda
en cada vuelta. Es la semántica de `circle_detector.m:233`. Si `puntos_iniciales` trae
menos de 3 puntos, `ValueError` (no hay ajuste posible).

**S6 — Esta tarea no toca la UI ni el controlador.**
El modelo entra solo, con sus tests. El cableado al selector de geometría y a `main_controller.py`
es tarea aparte, cuando exista el panel de ajuste de círculo.

## Tasks

| ID | Tarea | Specs | Ruta | Commit |
|---|---|---|---|---|
| T1 | `circulo_mc`: Gauss-Newton centrado, tolerancia y tope | S1, S2 | worker | pendiente |
| T2 | `circulo_robusto`: poda por banda relativa sobre T1 | S3, S4, S5 | worker | pendiente |
| T3 | `Circulo_3P`: círculo exacto por 3 puntos | S6 (fase 1, diferido) | diferido | — |

T3 queda **diferido**: `Circulo_3P.m` sirve al modo interactivo de tres puntos
(`circle_detector.m:187`) y la UI no tiene ese modo. Sería modelo sin consumidor.

## Log

**L1** (usuario, 2026-12-01): "Vamos en este orden Fase 3, Fase 4, Fase 5, Fase 2. Ahora
solo reenumeralas. despues busca las diferencias entre canny_detector y canny_detector2.
esto para ver que si vale la pena migrar y que no. A bote pronto deberiamos iniciar con
Circulo2.m, pero verificando que lo que se hace ahi no lo hemos hecho ya"

**L2** (usuario, 2026-12-01): "Perdon es circle_detector.m vs canny_detector2.m.
circle_detector era mi principal"

**L3** (usuario, 2026-12-01): "Hay que dejar escrito como odd/specs/roadmap-migracion.md +
espejo en docs/odd/. Seguido de esto establecemos el alcance de la Fase 1"

**L4** (usuario, 2026-12-01, elección de alcance): "MC + Circulo2 ahora; 3P cuando la UI lo
use" — T1 y T2 entran, T3 se difiere.

**L5** (medición, 2026-12-01): la banda heredada de `Circulo2.m` retiene 1690 de 3000
inliers con σ=0.5 y 700 con σ=2, y su error de radio sube a 0.119 px. La política relativa
retiene 2661–2934 con 4–12 iteraciones. Números completos en S4.
