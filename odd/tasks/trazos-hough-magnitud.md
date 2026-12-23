# Trazos Hough con magnitud/NMS y umbral Otsu vs Rosin

Selección de trazos en ⑩–⑪ sobre Excell Med1-7 y fixtures existentes.

## Specs

S1. "Otsu queda en 0,0803 (49 464 bordes, 13 picos, 6 trazos falsos de 5,9–8,7 px); Rosin sube a 0,1357 pero solo deja 10 picos; con GNMaxS ≥ 0,18 aparecen los 2 picos reales (153,0 y 397,6 → par ≈244,6 px)."
S2. "Hay que evaluar Otsu vs Rosin y usar magnitud/NMS para filtrar/ponderar votos y picos, con tests sobre Excell y los fixtures existentes."

## Tasks

- T1 | S1-S2 | inline | Diagnóstico reproducible de Otsu vs Rosin + magnitud/NMS y tests RED (sintético y regresión) | diag16–diag18 en /tmp (sin commit; imagen no versionada)
- T2 | S2 | inline | Política automática de umbral Otsu vs Rosin con evidencia de magnitud | `33602bd`
- T3 | S1-S2 | inline | Magnitud/NMS en votos y picos de ⑩–⑪ y selección de trazos | `43a25fa`, `22b4ace`, `c29a1b7`
- T4 | S1-S2 | inline | Suite completa, smoke GTK, validación real Excell y fixtures, ledger | suite 875 passed, 1 xfailed; smoke GTK OK

## Log

L1: Fix de selección de trazos en ⑩–⑪ — odin-excell-med1-7-trazos-otsu-nms (obs 171): Otsu queda en 0,0803 (49 464 bordes, 13 picos, 6 trazos falsos de 5,9–8,7 px); Rosin sube a 0,1357 pero solo deja 10 picos; con GNMaxS ≥ 0,18 aparecen los 2 picos reales (153,0 y 397,6 → par ≈244,6 px). Hay que evaluar Otsu vs Rosin y usar magnitud/NMS para filtrar/ponderar votos y picos, con tests sobre Excell y los fixtures existentes.
L2: El usuario aprobó el plan completo (diagnóstico, tests RED, implementación en rama, suite y validación con Excell).
L3: Implementación: `elegir_umbral_trazos` (mayor de Otsu/Rosin, T2 `33602bd`); pesos por punto en `acumulador_lineas`/`candidatas_lineas`/`direcciones_candidatas`/`hough_lineas` con masa float y contrato int intacto sin pesos (`43a25fa`); `picos_de_rho` con `pesos` + `fusionar=True` (histéresis percent², une subpicos de una orilla) y `mejor_direccion_trazo(s)` propagando pesos/fusión/max_separacion (`22b4ace`); cableado en `_rama_recta` con máscara fuerte `bordes & GNMaxS >= umbral_elegido` (`c29a1b7`).
L4: Validación (2026-12-23): suite completa 875 passed, 1 xfailed; smoke GTK 4 OK. Excell Med1-7 recorte 550×1850 (X:1649,Y:30): umbral automático Rosin 0,1357, 9 810 puntos fuertes, dirección θ=0, picos 152,8 y 395,7 → trazo medido 231,5 px sin falsos de 5,9–8,7 px. Fixtures sin regresión: 600mm dos parés de 58,24/58,38 px; 500mm 37,45 px; HL3-1000 171,71/172,79 px; HL3-1000_0047 171,74/172,84 px.
L5: Limitación conocida: con la imagen completa (2748×3840) la dirección dominante es θ=−90° (borde horizontal largo y≈2556, masa 1 391 ponderada) y con `max_direcciones=3` no se prueba θ=0°; los bordes de banda verticales aportan ~100–200 votos/línea y quedan bajo el corte global 0,6·max del acumulador. El flujo de la app mide sobre recorte (caso S1/S2) y ahí funciona; la imagen completa completa se deja como mejora pendiente (fuera del alcance aprobado).
