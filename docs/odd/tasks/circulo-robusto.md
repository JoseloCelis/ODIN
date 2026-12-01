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

Medido (`/tmp/medir_circulo_gn.py`, hueco 60°): converge en **1–3 iteraciones**.

Corrección medida después (20 semillas por caso, anillos de 800 puntos con 0–260° de
hueco): **en precisión de radio Gauss-Newton y Kåsa son indistinguibles** — σ=1, hueco 0°:
`2.87e-02` (Kåsa) vs `2.91e-02` (GN); hueco 210°: `1.21e-01` vs `1.23e-01`. La primera
medición (`1.02e-02` → `3.2e-03`) era de **una semilla** y no se sostiene como propiedad.

El valor comprobable de `circulo_mc` es otro, y es el que se prueba: en su resultado el
gradiente de la suma de cuadrados se anula — `‖Jᵀd‖/N = 1.9e-14` frente a `5.1e-03` de
Kåsa. Es el **óptimo geométrico**, y es lo que se necesita cuando `circulo_robusto` poda de
forma asimétrica: ahí el sesgo algebraico de Kåsa deja de ser inocuo.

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
- `banda ← max(banda · 0.6, piso)`; la vuelta que filtra ya en el piso es la última; tope
  32 iteraciones.
- Tres correcciones que la implementación exigió, todas medidas:
  - `σ̂` se calcula con residuales **firmados** (`‖p−c‖ − r`) y sobre **todos** los
    elegibles, no sobre los aceptados. Con residuales absolutos el MAD mide media
    dispersión y el piso queda en `0.74·σ`: retenía 2682 de 3600. Con el subconjunto
    aceptado, truncado por la propia banda, se realimenta el cierre: retenía 2366.
  - `piso ≥ 16 ULPs` de la extensión del conjunto. Con datos exactos el MAD es 0, el piso
    0, y la banda se cerraba hasta rechazar puntos limpios (332 de 500).
  - La banda inicial tampoco puede ser más fina que el piso: el cuantil 0.90 de un error
    gaussiano vale ~1.64σ y recortaba la cola limpia antes de poder aceptarla (450 de 500).
- Guarda de supervivientes: si los aceptados caen por debajo del 20 % de los iniciales,
  se detiene y devuelve lo último aceptado (`Circulo2.m:18`).
- `pv = max(res) - min(res)` sobre los aceptados, igual que `circulo_simple.py` y
  `Circulo2.m:46`.
- Los rechazos son **monótonos**: un punto descartado no vuelve, como en el original.

**S4 — La banda relativa se justifica con la medición, no con el gusto.**

| Política | Iteraciones | GN internas | Inliers retenidos (de 3000) | Error de radio σ=0.5 / 1 / 2 px |
|---|---|---|---|---|
| Heredada `65 → 0.3`, paso `0.1` | 647 | 2757–2789 | 1690 / 956 / 700 | `1.8e-02` / `2.7e-02` / `1.2e-01` |
| `q90`, `×0.5–0.7`, piso `2σ̂` (prototipo de medición) | 4–12 | 20–46 | 2661–2934 | `2.0e-03`–`2.8e-02` |
| **Port final, medido** (`/tmp/verif_real.py`, 3000 inliers + 20 % outliers) | ≤ 32 | — | 2964–2975 | `7.2e-03` / `7.8e-03` / `1.5e-02` |

El port final, con σ=4 px y sin el ruido del prototipo, da `2.1e-02` px de error de radio y
retiene `2969` puntos; con datos exactos retiene los 500 y acierta el radio a `1e-9`. La
invariancia de escala es exacta (mismos puntos ×1000: error `0.0` y misma fracción de
aceptados), que es lo que prueba que no quedó ninguna constante en píxeles.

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
| T1 | `circulo_mc`: Gauss-Newton centrado, tolerancia y tope | S1, S2 | worker + revisión | `427a03e` |
| T2 | `circulo_robusto`: poda por banda relativa sobre T1 | S3, S4, S5 | worker + revisión | `427a03e` + tests `a2bf75c` |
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

**L6** (revisión del agente, 2026-12-01): el worker entregó T1 y T2 con la suite verde, pero
los tests no probaban lo que decían y la poda tenía tres defectos que la suite del worker
tapaba: (a) `σ̂` salía de los residuales **absolutos** de los **aceptados**, sesgo doble que
cerraba la banda vuelta tras vuelta (retenía 2682 de 3600); (b) con datos exactos el piso
caía a 0 y descartaba 168 de 500 puntos limpios; (c) la banda inicial (cuantil 0.90 ≈ 1.64σ)
recortaba la cola antes de que el piso pudiera aceptarla (450 de 500). Corregido con
residuales firmados sobre todos los elegibles, piso en ULPs y banda inicial ≥ piso. Los
tests se reescribieron para probar el óptimo geométrico, la escala estricta, la banda
relativa al ruido y los datos exactos. Suite completa: 475 passed, 1 skipped, 1 xfailed.

**L7** (mutation testing, 2026-12-01): se reintrodujo cada defecto para comprobar que
algún test lo atrapa. `σ̂` desde residuales absolutos → 2 tests en rojo; sin piso en ULPs →
1 en rojo; **sin piso en la banda inicial → ningún test en rojo**. Ese hueco se cerró con
`test_circulo_robusto_banda_inicial_no_recorta_la_cola` (sin el piso: 450 de 500 puntos en
todas las semillas; con el piso: 468–485). Suite: 476 passed.
