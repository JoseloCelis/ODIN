# Trazos Hough con magnitud/NMS y umbral Otsu vs Rosin

Selección de trazos en ⑩–⑪ sobre Excell Med1-7 y fixtures existentes.

## Specs

S1. "Otsu queda en 0,0803 (49 464 bordes, 13 picos, 6 trazos falsos de 5,9–8,7 px); Rosin sube a 0,1357 pero solo deja 10 picos; con GNMaxS ≥ 0,18 aparecen los 2 picos reales (153,0 y 397,6 → par ≈244,6 px)."
S2. "Hay que evaluar Otsu vs Rosin y usar magnitud/NMS para filtrar/ponderar votos y picos, con tests sobre Excell y los fixtures existentes."

## Tasks

- T1 | S1-S2 | inline | Diagnóstico reproducible de Otsu vs Rosin + magnitud/NMS y tests RED (sintético y regresión) | `—`
- T2 | S2 | inline | Política automática de umbral Otsu vs Rosin con evidencia de magnitud | `—`
- T3 | S1-S2 | inline | Magnitud/NMS en votos y picos de ⑩–⑪ y selección de trazos | `—`
- T4 | S1-S2 | inline | Suite completa, smoke GTK, validación real Excell y fixtures, ledger | `—`

## Log

L1: Fix de selección de trazos en ⑩–⑪ — odin-excell-med1-7-trazos-otsu-nms (obs 171): Otsu queda en 0,0803 (49 464 bordes, 13 picos, 6 trazos falsos de 5,9–8,7 px); Rosin sube a 0,1357 pero solo deja 10 picos; con GNMaxS ≥ 0,18 aparecen los 2 picos reales (153,0 y 397,6 → par ≈244,6 px). Hay que evaluar Otsu vs Rosin y usar magnitud/NMS para filtrar/ponderar votos y picos, con tests sobre Excell y los fixtures existentes.
L2: El usuario aprobó el plan completo (diagnóstico, tests RED, implementación en rama, suite y validación con Excell).
