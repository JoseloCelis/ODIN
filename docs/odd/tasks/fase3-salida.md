# Fase 3 — salida de mediciones (CSV + XLSX)

Medir ya se mide: el pipeline entrega `MedicionTrazo` para la recta y descarta
radio y calidad para el círculo. Esta feature construye la **salida**, sin
superficie visual nueva (issue #100; el panel de resultados es del #58).

## Specs

- **S1** — «en este momento no tocamos nada que no este en la UI ya. para eso
  tenemos otro ISSUE #58». Nada de widgets, paneles ni ventanas nuevas: el
  export cuelga de controles existentes. El panel de resultados es #58.
- **S2** — «el separador decimal debe quedar es-MX»: punto `.`, sin separador
  de miles, sin notación científica.
- **S3** — «el separador de campos el que se recomiende canonicamente»: CSV
  según RFC 4180 — coma `,`, comilla `"` cuando el campo lo pide, `""` como
  escape, fin de línea `CRLF`, cabecera en la primera línea, sin filas vacías
  al final. Codificación UTF-8 sin BOM y cabeceras ASCII sin tildes.
- **S4** — «de momento radio ajustado. cuando lo cableemos podremos seleccionar
  cual reportar»: el archivo del círculo escribe el radio del ajuste
  (`Circulo_simple`, Kåsa). El radio de Hough no se escribe; el tipo de
  resultado sí lo conserva para poder elegirlo cuando `circulo_robusto` se
  cablee.
- **S5** — «de acuerdo con el menuButton para el export temporalmente»: un ítem
  nuevo en el `MenuButton` «Menú principal», que ya contiene «Cargar Imagen» y
  «Acerca de...».
- **S6** — «en la salida del codigo de matlab se exporta tambien a excel»:
  además del CSV, un `.xlsx` real, escrito con **XlsxWriter** (write-only, que
  es todo lo que hacemos; es además el motor que pandas usaría por debajo). El
  original lo hacía con `xlswrite` en `Escribe.m`, cuyas cuatro llamadas están
  comentadas; el flujo vivo sólo escribía `new.txt`.
- **S7** — «en las lineas si no mal recuerdo los cosenos directores de cada
  borde (orillas del trazo ancho)»: cada orilla aporta su punto, sus dos
  cosenos directores y su dispersión. Es lo que el original escribía en
  `circle_detector.m:341-342` (`pr1 = [x1, renglon, PLineas(1,3), PLineas(1,4), r(1)]`)
  y lo que el port ya tiene en `MedicionTrazo.linea_a`/`linea_b`
  (`[x0, y0, cos_x, cos_y]`).
- **S8** — «cada archivo de salida debe ser unico no deben estar mezclados»:
  dos archivos, dos esquemas disjuntos, y la mezcla imposible **por tipo**, no
  por convención: dos tipos de medición, dos escritores, ninguna fila unión ni
  columna `geometria`.
- **S9** — La geometría de una corrida ya está decidida antes de ejecutar:
  `PlanGeometria.geometria` con `origen` ∈ {`operador`, `automatico`} y
  `confianza` (de `clasificar_geometria`). Se escribe esa procedencia; no se
  vuelve a clasificar al exportar.
- **S10** — Sin decisión no hay archivo: si `PlanGeometria.geometria` es `None`
  (indeterminado) ninguna rama corrió, no hay medición y el ítem de export está
  insensible.
- **S11** — Precisión de escritura: 3 decimales fijos en píxeles. El
  refinamiento subpíxel está acotado a ±0.5 px; 3 decimales dejan ver el
  redondeo sin inventar resolución.
- **S12** — `models/` no importa `gi`, `Gtk`, `Gdk`, `Adw` ni `cairo`; el I/O de
  archivo vive fuera de `models/`.
- **S14** — «tanto para la medicion de circulos y trazos, si se realiza el recorte
  la medicion debe de ir al origen de la imagen completa. no al marco del recorte».
  Toda medición guardada y exportada —círculo y las dos rutas de recta— se expresa en
  el marco de la **imagen completa**: `centro`, orillas y puntos se trasladan juntos
  con el desplazamiento del recorte, y ese desplazamiento se define una sola vez
  (`_desplazamiento_recorte`). La orientación (`theta`) es invariante al traslado; el
  `rho` depende del origen y por eso cambia cuando hay recorte. Sin recorte el
  desplazamiento es cero y la medición no se copia.

## Tasks

| ID | Qué | Specs | Ruta | Commit | Estado |
|----|-----|-------|------|--------|--------|
| T1 | `MedicionCirculo` (frozen, numpy puro): centro, radio ajustado, radio de Hough, `pv`, cobertura, hueco, puntos aceptados. Test-first. | S4, S12 | `src/odin/Ajustes/models/` | `feat(Ajustes): agregar MedicionCirculo…` | **hecho** — #114 (`43da9be`, v0.7.0). El tipo existe pero **no está cableado**: nadie lo construye en producción todavía (lo cablea T5). |
| T2 | Escritores CSV, una función por tipo de medición, sin ruta compartida que admita ambas. Test de bytes exactos (`,` `.` CRLF). | S2, S3, S8, S11 | `src/odin/utils/` | `feat(utils): exportar mediciones…` | **hecho** — #115 (`d2556f3`, v0.8.0) |
| T3 | Escritor XLSX con import perezoso de `xlsxwriter`; test condicional (`importorskip`). | S6, S8 | `src/odin/utils/` | `feat(utils): exportar mediciones a XLSX` | **hecho** — #122 (`2a707c3`, v0.9.0), dos commits: implementación y arreglo del test |
| T4 | Ítem en el `MenuButton` existente, diálogo de guardado con nombre sugerido por geometría e imagen, sensibilidad según haya medición. | S1, S5, S10 | `src/odin/views/main_window.py` | `feat(UI): agregar la exportación de mediciones al menú` | **hecho** — issue #119 (merge `b6285c6`, v0.10.0). En GTK4 la sensibilidad de un ítem de `Gio.Menu` se cambia en su `Gio.SimpleAction` (`set_enabled`), no en el ítem; el ítem sigue a su acción. |
| T5 | Cableado: `_rama_circulo` deja de descartar `_r`/`_pv`; ambas ramas entregan su medición tipada a la capa de salida. Test de integración. | S4, S8, S9 | `src/odin/controllers/main_controller.py` | `feat(controlador): entregar la medición a la capa de salida` | **hecho** — issue #119 (merge `b6285c6`, v0.10.0). La cobertura se calcula con el centro del ajuste (el que se guarda) y centro y puntos se trasladan juntos al marco de la imagen completa; el *fallback* de recta reintenta `medir_trazo` sobre los sobrevivientes y, sin dos orillas medibles, **no** guarda medición (S10). Las dos geometrías guardan su medición en el **marco de la imagen completa**. |
| T6 | Verificar el círculo contra patrón conocido usando las listas de `Circulos Servicio Micrometrologia` (radio nominal en el nombre). | S13 | — (read-only: scripts en `/tmp`) | — | **hecho** — issue #120 (2026-12-03), medición read-only sin commits ni tests nuevos. 9/9 listas son **anillos completos** (cobertura 1,0 y hueco 0° en todas); calibración **afín** `r_px = 4,2997·n − 1,447` (rms 0,35 px, máx 0,52 px), mejor que la proporcional. Ver S13. |
| T7 | Definir `xRecorte`/`yRecorte` en **todos** los caminos de `recortar_imagen`: hoy los dos *return* de imagen completa los dejan con el valor del recorte anterior y la medición sale desplazada (S1, contrato de marco). | S1 | `src/odin/utils/handleImage.py` | — | pendiente (issue #127) — deuda pre-existente, acordada para después de mergear #126 |
| T8 | **Deuda acordada**: extender el pipeline para arcos — buscar más allá de `r0 = min(alto,ancho)/2` y admitir centros fuera del cuadro, para que los 44 disparos de arco de `Imagenes_círculo_DICLECI/` se puedan medir. Hoy el radio máximo medible es 192,6 µm (S15). | S15 | `src/odin/Procesamiento/models/hough_circles.py` | — | deuda: issue propio «Extender el pipeline para arcos» cuando el usuario lo decida |

**Lo que hoy se puede hacer y lo que no**: la app ya recorre el camino completo —mide,
guarda la medición tipada con su procedencia y la exporta a CSV o `.xlsx` desde el menú—
pero **sólo la última medición de la sesión**: no hay histórico, panel ni export por lotes
(eso es #58). Sin medición el ítem del menú está insensible y no se abre ningún diálogo.

- **S13** — Patrón para el círculo: en
  `src/data/images/Circulos Servicio Micrometrologia/` el nombre de cada lista
  lleva el **radio nominal** (`img-r30`…`img-r254`, con padding inconsistente).
  **Las 9 listas son anillos completos, no recortes de arco** (#120, 2026-12-03):
  cobertura angular **1,0** (72/72 bins, hueco **0,000°**) y `validar_anillo` →
  `True` en las nueve, medido con una implementación independiente de
  `cobertura_angular`. El ajuste `LSC` deja residuales de 1,3 a 2,8 px rms, muy
  por debajo de la dispersión radial de ±40 px del anillo grueso: los outliers
  son de la lista, no del centro.
  **Calibración**: el cociente px/nominal **no es constante** (sube de 4,2409 en
  n=30 a 4,2942 en n=254 y se satura), así que la recta por el origen está mal
  especificada. Modelo **afín** `r_px = 4,2997·n − 1,447` (rms **0,35 px**, máx
  |res| **0,52 px**) frente a `r_px = 4,2918·n` (rms 0,83 px, máx 1,53 px): el
  ancho de banda del patrón de radio queda por debajo de 1 px.
  **Marco**: los `.txt` corresponden a las imágenes de la misma carpeta (decisión
  del usuario, 2026-12-03) y sus bbox caen dentro de los 4608x3288 de la foto
  (máx 2217 px), así que no hay evidencia de que estén en coordenadas de recorte.
  En cualquier caso el **radio es invariante al traslado** y el resultado no
  depende de resolver el marco; el **centro** sí, y esa comparación sigue sin
  hacerse. **No confundir**: la lectura de «recortes de un círculo mayor tomado en
  partes» es de la otra serie, `Nueva carpeta/Imagenes_círculo_DICLECI/`
  (`0.050_1.bmp`…`0.508_5.bmp`), y **no** aplica a estas 9 listas. Cada lista trae
  anillo grueso con dispersión radial de ±40 px: es exactamente el tipo de dato
  con outliers que `circulo_robusto` resuelve.

- **S15** — La otra serie, `Nueva carpeta/Imagenes_círculo_DICLECI/`
  (66 BMP 4608x3288 24bpp), **sí** es la de "círculos grandes tomados por
  partes", y se parte en dos mitades por una frontera medida, no supuesta.
  **Sirven como patrón los 6 grupos completos en cuadro** — `30u`, `0.050`,
  `40u`, `100u`, `0.127`, `150u`, **27 tomas**: dispersión **intra-grupo
  0,02–0,27 %** (el radio es invariante al traslado, como el usuario aclaró), y
  escala **8,516 → 8,541 px/µm** a lo largo de un rango de radio de 5x. Modelo
  **afín** `r_px = 8,5486·r_µm − 1,21` (rms **0,218 px**, máx 0,367 px) frente a
  la proporcional `8,5374·r_µm` (rms 0,620 px, máx 0,876 px): vuelve a ganar la
  afín. `40u_2` queda fuera sola (cobertura 0,542).
  **Los 4 grupos de arco** — `0.254`, `0.508`, `0.889`, `1.575`, **44 tomas** —
  **no se pueden medir** con el pipeline actual, y es un límite estructural:
  `estimar_radio_dominante` barre hasta `r0 = min(alto, ancho)/2 = 1644 px`, o
  sea un **radio máximo medible de 192,6 µm**, mientras esos arcos necesitan
  2 169, 4 337, 7 590 y 13 446 px, con el **centro fuera del cuadro**. No es
  cuestión de umbrales.
  **Requisito que se desprende de la medición**: cuando no hay un pico real de
  radio, el estimador debe decirlo, no devolver uno espurio. Hoy `1.575_9`
  devuelve `r = 151,5 px` y **pasa `validar_anillo`** (cobertura 0,847) mientras
  el perfil radial del gradiente es plano: **−0,9 % sobre la mediana en ese
  radio, y ningún máximo local** en `r ∈ [40, 600]`; los anillos reales dan
  **+38,5 %** (`150u_1`) y **+41,4 %** (`100u_1`). El usuario lo confirmó
  mirando la imagen: «ya vi la imagen es un arco».
  **La compuerta no puede ser el arreglo**: desde los puntos solos el anillo
  falso es indistinguible de uno real (puntos/píxel de circunferencia **1,21**
  contra **1,17**; `pv` **11,5** contra 3,0–3,7 y 11,0 del `150u`; concentración
  radial de los bordes fuertes **22,6–28,0 %** contra **21,8–33,5 %**). Por eso
  el arreglo va en la etapa ⑦, que es quien tiene el perfil del acumulador.
  **Criterio implementado**: la `ambiguedad` que el estimador ya calculaba —el
  segundo candidato sobre el primero— separa los dos regímenes mejor que
  cualquier estadístico de puntos. Medida en 6 imágenes (dos barridos de Hough
  cada una, 7 min 25 s, 6 procesos en paralelo):

  | imagen | `ambiguedad` | prominencia `max/mediana` |
  |---|---|---|
  | `30u_1` | 0,206 | 9,67x |
  | `0.050_1` | 0,161 | 12,38x |
  | `100u_1` | 0,173 | 7,00x |
  | `0.127_1` | 0,159 | 10,50x |
  | `150u_1` | 0,207 | 8,64x |
  | `1.575_9` (arco) | **0,727** | 4,00x |

  `UMBRAL_AMBIGUEDAD` baja de **0,8 a 0,5**: queda entre los regímenes medidos,
  con 2,4x de margen sobre el real más alto y 1,45x por debajo del arco. Con 0,8
  el arco pasaba raspando (0,727 < 0,8), que es exactamente lo que se veía.
  Y **la app deja de medir un radio no dominante**: antes avisaba en la UI y
  medía igual; ahora reporta el fallo, no llama a `LSC` y sugiere declarar el
  diámetro a mano. El diámetro declarado por el operador no pasa por la
  estimación y nunca se rechaza (test propio). Al rechazar, la corrida **olvida
  el diámetro estimado** (`olvidar_detectado`): dejarlo en pantalla junto al
  error haría creer que describe esta toma. Lo señaló la revisión nativa y se
  comprobó que `EstadoDiametro` no se reinicia en ningún otro camino.
  **Alcance de la evidencia**: 5 anillos reales + 1 arco. El umbral es medido,
  no supuesto, pero la muestra de arcos es de una sola toma; ampliarla es parte
  de T8.

## Log

- **L22** (decisiones + evidencia, 2026-12-03) — Cerrada la medición DICLECI
  (66/66, 55 min con 10 procesos, sin un solo `Traceback`). Decisiones del
  usuario, verbatim: «Dejar como deuda para un issue mas adelante: "Extender el
  pipeline para arcos", mientras aceptar el limite y documentarlo. Dale coon
  usar sólo los 6 completos y finalmente el falso positivo», y sobre la compuerta
  «Corregirlo en esta sesión». Sobre el nombre de la etapa ①: «nada de Gabor», la
  etiqueta correcta es `derivgauss` (el código no implementa un Gabor: `DerivGauss`
  construye una derivada gaussiana sin portadora sinusoidal). El falso positivo
  se localizó primero en `validar_anillo` y se descartó **con medición**, no por
  opinión: ver S14. Los 66 BMP no se versionan (`.gitignore:42` ignora `data/`) y
  **no se borra ninguna imagen**. Deuda abierta como **T8**.

- **L21** (corrección + evidencia, 2026-12-03) — El usuario corrige la premisa de
  #120: «Los .txt corresponden a las imagenes en la misma carpeta. Son
  anillos(circulos) completos. Mi aclaracion va para Nueva
  carpeta/Imagenes_círculo_DICLECI/». La lectura de «recortes de un círculo de
  mucho más radio tomado en partes» era de la **otra serie** (`0.050_1.bmp`…
  `0.508_5.bmp`), no de las 9 listas. T6 se cierra read-only: 9/9 con cobertura
  1,0, hueco 0,000° y `validar_anillo` en `True`; `LSC` reproduce los valores ya
  hardcodeados en `tests/unit/Ajustes/test_etapa9_imagen_real.py`
  (`(503.8527, 509.3971, 428.2332)` y `(256.8915, 303.5525, 213.9477)`), que
  sirve de ancla externa. La calibración pasa de proporcional a **afín**
  (rms 0,83 → 0,35 px). Los 10 BMP de 15 MB no se decodificaron: las listas
  bastaron. Sin cambios de código ni de tests.

- **L20** (cierre, 2026-12-03) — Merge de #126 (`b6285c6`) y release **v0.10.0**
  (`787b933`, #128, publicada 2026-12-03T00:30:21Z); la rama
  `fase3/04-export-cableado` ya no existe en GitHub. El rojo histórico de invariancia
  (#129) tiene arreglo propuesto en el PR **#131**, todavía sin mergear; #127 sigue
  abierto como **T7**.
- **L19** (requisito, 2026-12-02) — El usuario fija el marco como requisito explícito:
  «tanto para la medicion de circulos y trazos, si se realiza el recorte la medicion debe
  de ir al origen de la imagen completa. no al marco del recorte». Pasa a **S14**. El
  comportamiento ya lo cumplía (círculo en `main_controller.py:477`, ambas rutas de recta
  en `:615` y `:673`); lo que faltaba era el `S#`: el docstring de
  `_trasladar_trazo_a_imagen_completa` citaba `(S4)`, que habla de radio ajustado, y ahora
  cita `S14`.
- **L18** (entrega, 2026-12-02) — PR **#126** abierto contra `main` con T4-T5, CI en
  verde (`check`, `security`, `test`). El registro de #127 queda como **T7**: al volver a
  «Imagen Completa», `recortar_imagen` retorna sin redefinir `xRecorte`/`yRecorte` y el
  controlador aplica el desplazamiento viejo, que es el mismo invariante de marco un nivel
  más abajo. Decisión del usuario: **issue ahora (#127), arreglo después de mergear #126**,
  no en esta rama. (Actualizado 2026-12-03: el PR **#126** se mergeó en `b6285c6` y la
  release publicada es v0.10.0.)
- **L17** (corrección, 2026-12-02) — La verificación independiente, posterior a la
  **primera revisión nativa aprobada**, encontró dos defectos que los revisores no vieron:
  (a) **ALTA**, las dos rutas de recta guardaban `medir_trazo` en el marco del recorte —con
  recorte activo el archivo exportado mentía— mientras el círculo ya trasladaba; (b) **MEDIA**,
  una corrida que termina sin medir dejaba vivo el estado de export de la corrida anterior.
  Arreglados en `c7be2d9` (un solo `_desplazamiento_recorte`, traslado antes de mostrar y de
  guardar, olvido al arrancar cada corrida con despacho por `GLib.idle_add`), con RED observado
  y cuatro tests nuevos, incluido uno con recorte 50/30 que exige las coordenadas de la imagen.
  **Segunda revisión nativa aprobada y quemada**: `review-af1a506bfb15248e`. Aparte, `2d306e6`
  corrige el lector de un test de arranque que partía la línea en U+2028 (defecto previo del
  test, no del log). Suite: **598 passed, 1 skipped, 1 xfailed** y **1 fallo previo ajeno**:
  `tests/unit/Procesamiento/test_geometria_prop.py::test_prop_invariancia_rotacion_y_reflexion`
  con una nube degenerada (20 copias del mismo punto) — invariante de rotación sin sentido ahí;
  queda para su propio issue, sin tocar.
- **L16** (corte de entrega, 2026-12-02) — T4 y T5 van en **un solo commit funcional**
  (`383a9ae`, 778 líneas: 250 de código, 528 de tests) más `00396cf` (tests del XLSX) y
  `67b8602`/este (documento y espejo). No se parte en rebanadas menores porque las dos
  mitades se sostienen una a la otra: sin la vista, el controlador llama a
  `_actualizar_export_sensible()` en cada medición y la ventana falla; sin el
  controlador, la vista lee `ultima_medicion` en el constructor y falla igual. Forma de
  entrega: **un PR contra `main`** con los tres commits, sin encadenar.

- **L15** (entrega, 2026-12-02) — **T4 y T5 cableados** en `fase3/04-export-cableado`
  (issue #119). Ítem «Exportar mediciones» en el `MenuButton` existente, `GtkFileDialog`
  con el nombre de `nombre_sugerido` y acción `win.exportar_mediciones` insensible sin
  medición (`set_enabled`, despachado con `GLib.idle_add` desde el hilo de fondo).
  La ruta de rectas del arranque anterior no pasaba un `MedicionTrazo`; ahora ambas
  usan `medir_trazo`, la única construcción del repo. **Efecto colateral deliberado**:
  `_registrar_acciones()` no se llamaba en `main`, así que los ítems «Cargar Imagen» y
  «Acerca de...» del menú estaban inertes; montar el menú con acciones vivas los activa.
  Dos tests débiles de XLSX endurecidos (el de tipos ahora lee la fila; el de CSV usa
  `csv.reader`), mutación comprobada: 1 en rojo. Suite: **595 passed, 1 skipped, 1 xfailed**.
- **L14** (decisión, 2026-12-02) — La cobertura angular del círculo se calcula con el
  **centro del ajuste de Kåsa** —el que se escribe en el archivo— y no con el centro de
  Hough, que sólo ancla la búsqueda y `validar_anillo`. La medición se guarda en el marco
  de la **imagen completa** (centro y puntos trasladados juntos) porque el operador lee
  coordenadas de la imagen, no del recorte; los ángulos son invariantes al traslado, así
  que calcular antes o después da lo mismo.
- **L13** (evidencia) — Revisión pedida por el usuario («¿estás seguro que T3
  quedó terminado?»): no lo estaba. El test que comprueba que los números se
  escriben como números cubría **sólo círculos**; en líneas, declarar
  `ancho_px` como texto no rompía ninguna aserción de tipo, y el único test que
  fallaba lo hacía de rebote, porque el camino de texto no redondea y el valor
  salía crudo (`58.3727` en vez de `58.373`). Mutación medida antes del arreglo:
  **1 en rojo**; con el test parametrizado por geometría, **2 en rojo**, uno de
  ellos `test_los_numeros_son_numeros_y_no_texto[lineas]`. Arreglo en `9888ce5`.
  Entrega final de la fase hasta aquí: #114 → `43da9be` (v0.7.0), #115 →
  `d2556f3` (v0.8.0), #122 → `2a707c3` (v0.9.0). T4-T6 siguen pendientes.
- **L1** — «vamos con la Fase 3. me interesa primero saber que generaba
  circle_detector.m a partir del %%Guarda, antes de decidir nada».
- **L2** — «Pasame un prompt para comenzar de nuevo porque estamos perdiendo
  mucho en las compactaciones y a partir de ahi trabajaremos con panel de
  resultados y export, aunque me llama poderosamente la atención que el
  círcculo se mi peor que la recta. Como quien dice la recta se mide mal?, y el
  circulo peor?».
- **L3** — «en este momento no tocamos nada que no este en la UI ya. para eso
  tenemos otro ISSUE #58, el separador decimal debe quedar es-MX y el separador
  de campos el que se recomiende canonicamente».
- **L4** — «de momento radio ajustado. cuando lo cableemos podremos seleccionar
  cual reportar. de acuerdo con el menuButton para el export temporalmente».
- **L5** — «Lo olvidaba en la salida del codigo de matlab se exporta tambien a
  excel y en las lineas si no mal recuerdo los cosenos directores de cada borde
  (orillas del trazo ancho)».
- **L6** — «Como podemos saber que estamos procesando: lineas o circulos, cada
  archivo de salida debe ser unico no deben estar mezclados».
- **L7** (evidencia) — Salida elegida: CSV canónico **+ `.xlsx` con
  **XlsxWriter**. Estado original medido con `apt-cache policy` el 2026-12-01:
  `python3-xlsxwriter` 3.1.9, `python3-openpyxl` 3.1.5 y `python3-pandas` 2.3.3
  disponibles pero **ninguno instalado**, y el sandbox sin `sudo`
  (`interactive authentication is required`). **Actualizado 2026-12-02**: el
  usuario instaló `python3-xlsxwriter` 3.1.9-2build1, así que el `.xlsx` se
  escribe de verdad; `openpyxl` y `pandas` quedan descartados y no se instalan.
  El `importorskip` del test sigue como red para un entorno sin la librería, no
  como estado actual.
- **L12** (evidencia) — T3, dos decisiones que no estaban escritas en la
  especificación y hubo que tomar al implementar:
  (a) **el libro guarda el número ya redondeado a tres decimales**, no el crudo.
  Con el crudo y un formato de celda, el `.xlsx` y el CSV de la misma medición
  decían `58.3727` y `58.373`: dos archivos, dos verdades. El formato `0.000` se
  mantiene, pero para mostrar, no para rectificar.
  (b) **el `.xlsx` se verifica abriéndolo como zip y leyendo su XML**
  (`zipfile` + `ElementTree`), no con el objeto de XlsxWriter que lo escribió:
  asertar sobre el escritor prueba que llamamos a una función, no que el archivo
  quedó bien. Evita además meter `openpyxl` sólo para el test.
  El orden de las columnas pasó a definirse una sola vez (`_celdas_circulos` /
  `_celdas_lineas`), con un test que compara el CSV y el libro fila a fila.
  Mutation testing: quitar el redondeo deja **2 tests en rojo**; declarar una
  columna numérica como texto deja **2 en rojo**.
- **L11** (evidencia) — Mutation testing del escritor, tres mutaciones y el
  resultado medido: quitar CRLF deja **7 tests en rojo**; quitar la guarda de
  tipo deja **1 en rojo**; quitar la normalización de `-0.000` dejó **0 en
  rojo**, o sea que el test no probaba nada (usaba `pv=abs(valor)`, siempre
  positivo) — se reescribió con una coordenada negativa que redondea a cero y
  pasó a dar 3 en rojo. Segundo defecto del mismo tipo: los tests de fin de
  línea leían con `Path.read_text`, que traduce CRLF a LF y escondía justo el
  contrato; ahora leen bytes.
- **L10** (evidencia) — Corte de la primera rebanada: T1 en un commit de 623
  líneas añadidas en 7 archivos (140 del modelo, 247 de tests, 111 del documento
  y su espejo, 8 de exports). El SHA queda en el PR y en `git log --grep`, no en
  esta tabla: escribir el SHA del propio commit dentro del mismo commit lo deja
  obsoleto en cuanto se enmienda. La rebanada siguiente lleva T2.
- **L9** (evidencia) — `src/data/images/Circulos Servicio Micrometrologia/`
  **no contiene ningún Excel**: 9 listas `*ListaBordesGabor*.txt` (ASCII de 2
  columnas separadas por tabulador, CRLF, sin cabecera), 10 fotos `.bmp` de
  4608x3288 y la subcarpeta `Nueva carpeta/Imagenes_círculo_DICLECI` con series
  `0.050_1.bmp`…`0.127_5.bmp`. Se leen con `numpy.loadtxt`; `calamine` no tiene
  qué leer ahí.
- **L8** (evidencia) — `%%Guarda` (`circle_detector.m:398-469`) escribía sólo
  `new.txt`; `xlswrite` aparece en `Escribe.m` (4 llamadas comentadas) y en
  `soloBordes1.m` (clasificado archivar). Con `anchos=0`, el par vertical
  `pr3`/`pr4` nunca se escribía.
