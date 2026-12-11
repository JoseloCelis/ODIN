# Flujo de trabajo ODD (Organic Driven Development)

ODD es el proceso de trabajo de este proyecto para features con alcance propio.

## Los siete pasos

1. **Authorize** → 2. **Explore** → 3. **Resolve uncertainty** → 4. **Classify** → 5. **Track** → 6. **Implement** → 7. **Close**

## El documento de cada feature

Cada feature ODD tiene su `odd/tasks/<feature>.md`, con tres secciones y en ese orden:

- **Specs** (`S#`): los requisitos **verbatim del usuario**, numerados. Se citan tal
  como se pidieron —mensajes de error, ejemplos, cifras— y no se resumen.
- **Tasks** (`T#`): una línea por tarea, con el ID, los `S#` que cubre, la ruta y el
  commit que la entregó.
- **Log** (`L#`): el pedido original **verbatim** como `L1`, y después cada corrección
  del usuario, evidencia y decisión, en orden. El Log va al final del documento.

Una feature cuyo requisito cambia no se reescribe entera: se añade la entrada
verbatim al Log, se corrigen sólo los `S#` afectados y se reabren sólo sus tareas.

## Dónde vive el espejo

`odd/tasks/` es la fuente de verdad y se publica en `docs/tasks/` mediante
`scripts/sync_docs.py`. El espejo organiza `docs/` **por tipo**, así que no existe un
árbol `docs/odd/`: el prefijo de origen se pierde a propósito y la procedencia se marca
con el sufijo `-source` cuando dos orígenes alimentan el mismo tipo (`.kiro/specs/` →
`specs-source/`).

Los prompts de trabajo (`odd/prompts/`) no se espejan: son fuente tracked y no forman
parte de la documentación publicada.

## Relación con el resto de la documentación

- Las specs del pipeline viven en `odd/specs/` y se publican en `docs/specs/`.
- Las specs originales de Kiro, inmutables, en `.kiro/specs/` → `docs/specs-source/`.
- Las convenciones de código y el contrato técnico están en `AGENTS.md`.
