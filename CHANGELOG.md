# Changelog

## [0.22.0](https://github.com/JoseloCelis/ODIN/compare/v0.21.0...v0.22.0) (2026-12-24)


### Features

* **ui:** aplicar Source Sans 3 y tamaños tipográficos ([#250](https://github.com/JoseloCelis/ODIN/issues/250)) ([#251](https://github.com/JoseloCelis/ODIN/issues/251)) ([865d171](https://github.com/JoseloCelis/ODIN/commit/865d1711706cc111b669e7514631588be78db11c))


### Bug Fixes

* **procesamiento:** eliminar matriz (N,K) de distancias_perpendiculares en pares_orillas ([#253](https://github.com/JoseloCelis/ODIN/issues/253)) ([d3ceb86](https://github.com/JoseloCelis/ODIN/commit/d3ceb86a360f16ba399a6f0588f2606fd1441d1e))

## [0.21.0](https://github.com/JoseloCelis/ODIN/compare/v0.20.0...v0.21.0) (2026-12-23)


### Features

* **trazos:** elegir umbral de trazos entre Otsu y Rosin automáticamente ([a6eca2a](https://github.com/JoseloCelis/ODIN/commit/a6eca2a8c6890959b52169d1fa18203088d82c6c))
* **trazos:** fusión por histéresis y pesos de magnitud en picos_de_rho ([f4a9ca8](https://github.com/JoseloCelis/ODIN/commit/f4a9ca8e7c984933c82b9ac383789be7cf040abc))
* **trazos:** magnitud/NMS y umbral automático en el flujo ⑩–⑪ ([28d6cbe](https://github.com/JoseloCelis/ODIN/commit/28d6cbe322ec12fedd8c2606cc568e43b0484ca6))
* **trazos:** votos de Hough ponderados por magnitud en ⑩ ([7d38a25](https://github.com/JoseloCelis/ODIN/commit/7d38a253d45b3a627ab5e63bcf7b9a8f907cbcce))

## [0.20.0](https://github.com/JoseloCelis/ODIN/compare/v0.19.0...v0.20.0) (2026-12-23)


### Features

* **ajustes:** usar circulo_robusto en la medición de círculo ⑨ con método seleccionable ([#241](https://github.com/JoseloCelis/ODIN/issues/241)) ([#243](https://github.com/JoseloCelis/ODIN/issues/243)) ([2f7781a](https://github.com/JoseloCelis/ODIN/commit/2f7781ae65e65478083c354545001be0678e191a))

## [0.19.0](https://github.com/JoseloCelis/ODIN/compare/v0.18.0...v0.19.0) (2026-12-23)


### Features

* **controlador:** medir y exportar todos los trazos de la corrida ([#237](https://github.com/JoseloCelis/ODIN/issues/237)) ([d19368b](https://github.com/JoseloCelis/ODIN/commit/d19368b685e72959caf58fe1f8bcb7fc1641447a))
* **procesamiento:** seleccionar todos los pares de orillas por trazo ([#237](https://github.com/JoseloCelis/ODIN/issues/237)) ([f8e6dd0](https://github.com/JoseloCelis/ODIN/commit/f8e6dd0e04c64f071cd0fd27ab406a3c16d62e46))
* **vista:** el overlay, la ventana y el operador publican todos los trazos ([#237](https://github.com/JoseloCelis/ODIN/issues/237)) ([044a52d](https://github.com/JoseloCelis/ODIN/commit/044a52d20bb6b2978beb19fd78ba119e71eef77c))


### Bug Fixes

* **procesamiento:** clasificador robusto ante outliers del recorte ([#239](https://github.com/JoseloCelis/ODIN/issues/239)) ([#240](https://github.com/JoseloCelis/ODIN/issues/240)) ([740bb47](https://github.com/JoseloCelis/ODIN/commit/740bb47d2b0ce361fe1427d8960b6ac673a91607))

## [0.18.0](https://github.com/JoseloCelis/ODIN/compare/v0.17.0...v0.18.0) (2026-12-22)


### Features

* **estado:** mostrar el aviso de corrida sin medición como texto en la caja de estado ([#231](https://github.com/JoseloCelis/ODIN/issues/231)) ([#235](https://github.com/JoseloCelis/ODIN/issues/235)) ([c3124cc](https://github.com/JoseloCelis/ODIN/commit/c3124cce72516e95f163c0670b45c31610ab3c01))

## [0.17.0](https://github.com/JoseloCelis/ODIN/compare/v0.16.0...v0.17.0) (2026-12-22)


### Features

* **visor:** visor en la pestaña «Original», ROI según modo y coordenadas del ratón ([#230](https://github.com/JoseloCelis/ODIN/issues/230)) ([8d7a078](https://github.com/JoseloCelis/ODIN/commit/8d7a0780cf70b9af9d480da82b4cdbc8965da774))

## [0.16.0](https://github.com/JoseloCelis/ODIN/compare/v0.15.0...v0.16.0) (2026-12-22)


### Features

* **overlay:** etiqueta del círculo con centro y radio como el board 06 ([45b8edb](https://github.com/JoseloCelis/ODIN/commit/45b8edb783d05b495b92c174c74f08b046dd3f10))
* **visor:** ROI de recorte persistente y editable con conversión única imagen↔widget ([ac4f4e0](https://github.com/JoseloCelis/ODIN/commit/ac4f4e094d9eee659c8050f416fe94409442ff64))
* **vistas:** aviso no modal de corrida sin medición y bitácora de fallos ([#223](https://github.com/JoseloCelis/ODIN/issues/223)) ([1e9e387](https://github.com/JoseloCelis/ODIN/commit/1e9e3876e68c776ec45f662b14f38d2bdc6073bb))


### Bug Fixes

* **procesamiento:** acotar la memoria del Hough de rectas por bloques ([#221](https://github.com/JoseloCelis/ODIN/issues/221)) ([fbbcbdf](https://github.com/JoseloCelis/ODIN/commit/fbbcbdf0ea39087f044848724faa0b540801b5d7))
* **pruebas:** descartar rotación con candidatas indistinguibles en el test de pares de orillas ([#226](https://github.com/JoseloCelis/ODIN/issues/226)) ([4daf415](https://github.com/JoseloCelis/ODIN/commit/4daf4155e94f8533f246638d7b475aeb37a490a0))

## [0.15.0](https://github.com/JoseloCelis/ODIN/compare/v0.14.0...v0.15.0) (2026-12-17)


### Features

* **vistas:** dashboard principal y operador compacto ([#140](https://github.com/JoseloCelis/ODIN/issues/140)) ([#218](https://github.com/JoseloCelis/ODIN/issues/218)) ([99fe440](https://github.com/JoseloCelis/ODIN/commit/99fe4407432230c7ec1e55682178e77a61a7e612))

## [0.14.0](https://github.com/JoseloCelis/ODIN/compare/v0.13.9...v0.14.0) (2026-12-16)


### Features

* **medicion:** declarar la definicion del ancho y exportarla al final ([#214](https://github.com/JoseloCelis/ODIN/issues/214)) ([e99c41a](https://github.com/JoseloCelis/ODIN/commit/e99c41a85206505a030888ac0d352c6d72b2a02d))
* **vistas:** pintar la geometria medida sobre la pestana bordes ([#215](https://github.com/JoseloCelis/ODIN/issues/215)) ([feb8ec7](https://github.com/JoseloCelis/ODIN/commit/feb8ec718c7d308b087ad9585ab6d39370fe6d35))

## [0.13.9](https://github.com/JoseloCelis/ODIN/compare/v0.13.8...v0.13.9) (2026-12-15)


### Bug Fixes

* **ajustes:** medir el ancho del trazo sobre el perfil a media altura ([#208](https://github.com/JoseloCelis/ODIN/issues/208)) ([#212](https://github.com/JoseloCelis/ODIN/issues/212)) ([8bf0127](https://github.com/JoseloCelis/ODIN/commit/8bf012723ec8caf1457cf6b3c4af0350e834094c))

## [0.13.8](https://github.com/JoseloCelis/ODIN/compare/v0.13.7...v0.13.8) (2026-12-15)


### Bug Fixes

* **procesamiento:** Hough de rectas mide el trazo correcto y 20x más rápido (divergencia deliberada del original) ([#209](https://github.com/JoseloCelis/ODIN/issues/209)) ([61a93b2](https://github.com/JoseloCelis/ODIN/commit/61a93b2dc062a02c503d212a11099fc9bc8ea450))

## [0.13.7](https://github.com/JoseloCelis/ODIN/compare/v0.13.6...v0.13.7) (2026-12-14)


### Bug Fixes

* **visor:** mostrar el fallo fatal de arranque en un diálogo GTK real ([#201](https://github.com/JoseloCelis/ODIN/issues/201)) ([#203](https://github.com/JoseloCelis/ODIN/issues/203)) ([e736878](https://github.com/JoseloCelis/ODIN/commit/e736878808be453f3f5c7fa58d2995dcdb01161b))

## [0.13.6](https://github.com/JoseloCelis/ODIN/compare/v0.13.5...v0.13.6) (2026-12-12)


### Bug Fixes

* **visor:** el except de main_window registra ERROR con traza y no atrapa errores de programación ([#199](https://github.com/JoseloCelis/ODIN/issues/199)) ([6c5289e](https://github.com/JoseloCelis/ODIN/commit/6c5289e1254e1af1fb09abd9178753d7b392990d))

## [0.13.5](https://github.com/JoseloCelis/ODIN/compare/v0.13.4...v0.13.5) (2026-12-11)


### Bug Fixes

* **visor:** rowstride de pixbuf por strides[0] ([#195](https://github.com/JoseloCelis/ODIN/issues/195)) ([e825bf2](https://github.com/JoseloCelis/ODIN/commit/e825bf2b7c5b23d86719e4c64a273031e02bf69e))

## [0.13.4](https://github.com/JoseloCelis/ODIN/compare/v0.13.3...v0.13.4) (2026-12-11)


### Performance Improvements

* **circulo:** desglosar y acelerar el barrido de radio de la etapa ⑦ ([2fd3b11](https://github.com/JoseloCelis/ODIN/commit/2fd3b117abd41a835600e3ded6dfdded4eb9d31f)), closes [#191](https://github.com/JoseloCelis/ODIN/issues/191)
* **circulo:** reusar el buffer del índice aplanado y probar el caché ([4733ea1](https://github.com/JoseloCelis/ODIN/commit/4733ea168fcea67b151aa75d589c6408f70542af))

## [0.13.3](https://github.com/JoseloCelis/ODIN/compare/v0.13.2...v0.13.3) (2026-12-11)


### Performance Improvements

* **tiempos:** medir e informar la duración de cada etapa del pipeline ([ddc5897](https://github.com/JoseloCelis/ODIN/commit/ddc5897efb0918aab4fc83ea5ec3a4b75ae6082f)), closes [#184](https://github.com/JoseloCelis/ODIN/issues/184)

## [0.13.2](https://github.com/JoseloCelis/ODIN/compare/v0.13.1...v0.13.2) (2026-12-11)


### Code Refactoring

* **vista:** mover la conversión a pixbuf a la capa de presentación ([#182](https://github.com/JoseloCelis/ODIN/issues/182)) ([fb3bf47](https://github.com/JoseloCelis/ODIN/commit/fb3bf472b5fd4fbfa07ced5e3d3241b5998e698d))

## [0.13.1](https://github.com/JoseloCelis/ODIN/compare/v0.13.0...v0.13.1) (2026-12-11)


### Code Refactoring

* **ui:** quitar el polígono no implementado y la fila muerta del recorte ([77e1b03](https://github.com/JoseloCelis/ODIN/commit/77e1b031ea23f8c291f37d11a4893d61ca1bcc01))
* **ui:** quitar el polígono no implementado y la fila muerta del recorte ([992fe23](https://github.com/JoseloCelis/ODIN/commit/992fe2305db057d27d0d7c164a6d5ecc13c7fc37))
* **vista:** dejar una sola definición del visor interactivo ([#178](https://github.com/JoseloCelis/ODIN/issues/178)) ([e314cec](https://github.com/JoseloCelis/ODIN/commit/e314cec6a1d2b6cd0ae57d557cbbd7e4800ac598))

## [0.13.0](https://github.com/JoseloCelis/ODIN/compare/v0.12.0...v0.13.0) (2026-12-10)


### Features

* **ui:** selector de tipo de área con radios visibles ([20782a8](https://github.com/JoseloCelis/ODIN/commit/20782a80d49e0a6fd9c08fa4737815ba695d218e))

## [0.12.0](https://github.com/JoseloCelis/ODIN/compare/v0.11.2...v0.12.0) (2026-12-10)


### Features

* **ui:** selector de geometría con radios visibles y reset al abrir archivo ([222aec1](https://github.com/JoseloCelis/ODIN/commit/222aec1a5ad2b8a60214ab973c1e555f2793ab60))
* **ui:** selector de geometría con radios visibles y reset al abrir archivo ([a236893](https://github.com/JoseloCelis/ODIN/commit/a236893ed2df9fe4afe8804ff892ebffef090288))

## [0.11.2](https://github.com/JoseloCelis/ODIN/compare/v0.11.1...v0.11.2) (2026-12-09)


### Bug Fixes

* **registro:** cerrar la deuda R2 de la revision de logging ([75a0d7d](https://github.com/JoseloCelis/ODIN/commit/75a0d7d8adaea19c7c3f0b5779e4e8bc8c20311e))
* **registro:** cerrar la deuda R2 de la revisión de logging ([63adff4](https://github.com/JoseloCelis/ODIN/commit/63adff4aa078fafa9c7a4c5a41ca36d36648d1b1))

## [0.11.1](https://github.com/JoseloCelis/ODIN/compare/v0.11.0...v0.11.1) (2026-12-09)


### Bug Fixes

* **histeresis:** reducir el kernel de dilatación de 5×5 a 3×3 ([e123431](https://github.com/JoseloCelis/ODIN/commit/e12343186fe2e75e24388490b6f42417bd506ba5))
* **histeresis:** reducir el kernel de dilatacion de 5x5 a 3x3 ([0a33378](https://github.com/JoseloCelis/ODIN/commit/0a33378de87c2cf2a7a0808f5f992f240e9a4574))

## [0.11.0](https://github.com/JoseloCelis/ODIN/compare/v0.10.7...v0.11.0) (2026-12-08)


### Features

* **registro:** configurar logging al arrancar y escribir log rotado en log/ ([c54d42b](https://github.com/JoseloCelis/ODIN/commit/c54d42b2bf8756e9125a23b027dba22bb11de4cc))
* **registro:** configurar logging al arrancar y escribir log rotado en log/ ([ace24a1](https://github.com/JoseloCelis/ODIN/commit/ace24a1a57688d5e3b26bfca030a9d366aacc6f9))


### Bug Fixes

* **registro:** degradar el nivel cuando el archivo de log no se puede abrir ([7b3a123](https://github.com/JoseloCelis/ODIN/commit/7b3a123fd09ce06332dc589a64fbfe0ad24c0b7b))

## [0.10.7](https://github.com/JoseloCelis/ODIN/compare/v0.10.6...v0.10.7) (2026-12-08)


### Bug Fixes

* **preprocesamiento:** rechazar índices de fila fuera de rango en ConvR ([2b38e67](https://github.com/JoseloCelis/ODIN/commit/2b38e6793f925b559063ec095384e6efbb324ef9))
* **preprocesamiento:** rechazar índices de fila fuera de rango en ConvR ([fe3d593](https://github.com/JoseloCelis/ODIN/commit/fe3d5933c09d47d2b367aeb5baab28ad92c8dc39)), closes [#157](https://github.com/JoseloCelis/ODIN/issues/157)

## [0.10.6](https://github.com/JoseloCelis/ODIN/compare/v0.10.5...v0.10.6) (2026-12-07)


### Performance Improvements

* **preprocesamiento:** vectorizar la convolución separable de la etapa 1 ([d1993c0](https://github.com/JoseloCelis/ODIN/commit/d1993c0275ecf64551816c4be44ace6f1a3da909))
* **preprocesamiento:** vectorizar la convolución separable de la etapa 1 ([b923ee3](https://github.com/JoseloCelis/ODIN/commit/b923ee3303e76a8b8a3580b59fe290d82591926f))

## [0.10.5](https://github.com/JoseloCelis/ODIN/compare/v0.10.4...v0.10.5) (2026-12-03)


### Bug Fixes

* **circulo:** no medir cuando el radio estimado no es dominante ([9bfa7b3](https://github.com/JoseloCelis/ODIN/commit/9bfa7b31623cbf0d26f2df9992d095c4f22b8a35))
* **circulo:** no medir cuando el radio estimado no es dominante ([10ee783](https://github.com/JoseloCelis/ODIN/commit/10ee78382e5c0cb64557651c36b6a6e0759c3d5c))
* **circulo:** olvidar el diámetro estimado cuando se rechaza medir ([e813507](https://github.com/JoseloCelis/ODIN/commit/e8135074aed28d9a163c1b271816aa1c49964dbe))

## [0.10.4](https://github.com/JoseloCelis/ODIN/compare/v0.10.3...v0.10.4) (2026-12-03)


### Bug Fixes

* **utils:** el recorte devuelve su marco en vez de escribirlo en la vista ([26a7286](https://github.com/JoseloCelis/ODIN/commit/26a7286839ed46940eee857a905eca5e11701a66))
* **utils:** el recorte devuelve su marco en vez de escribirlo en la vista ([d5f95dd](https://github.com/JoseloCelis/ODIN/commit/d5f95dd6646242923ad3208cc46f4ddffafc8cff))

## [0.10.3](https://github.com/JoseloCelis/ODIN/compare/v0.10.2...v0.10.3) (2026-12-03)


### Bug Fixes

* **ci:** endurecer el generador de notas de release contra evidencia falsa e inyección de prompt ([741b00b](https://github.com/JoseloCelis/ODIN/commit/741b00b9bbe13672aba40531db102baf4f2bebb9))

## [0.10.2](https://github.com/JoseloCelis/ODIN/compare/v0.10.1...v0.10.2) (2026-12-03)


### Bug Fixes

* **utils:** anular el marco del recorte al devolver la imagen completa ([462bfbc](https://github.com/JoseloCelis/ODIN/commit/462bfbca5196ec33f00d1e975e6e579ef876bcf1))
* **utils:** anular el marco del recorte al devolver la imagen completa ([6f0fd7b](https://github.com/JoseloCelis/ODIN/commit/6f0fd7b21132dbd7efe75a45e15c6b6207f8e53a))

## [0.10.1](https://github.com/JoseloCelis/ODIN/compare/v0.10.0...v0.10.1) (2026-12-03)


### Bug Fixes

* **Procesamiento:** medir el ruido por la magnitud del residual ([7a138b6](https://github.com/JoseloCelis/ODIN/commit/7a138b6c32734e92f80c7bd3a6295b0f20dd5518))
* **Procesamiento:** medir el ruido por la magnitud del residual, no por su diferencia ([1debb1f](https://github.com/JoseloCelis/ODIN/commit/1debb1f1ae29221e15e2229cce763a9655408222))

## [0.10.0](https://github.com/JoseloCelis/ODIN/compare/v0.9.1...v0.10.0) (2026-12-03)


### Features

* **UI:** agregar la exportación de mediciones al menú ([383a9ae](https://github.com/JoseloCelis/ODIN/commit/383a9aeb1f2bd54e41fd8647779852995ef39a20))
* **UI:** exportar la medición mostrada a CSV y XLSX ([b6285c6](https://github.com/JoseloCelis/ODIN/commit/b6285c6cdd61ac93e8ba86b6a19c126fbdfc79ea))


### Bug Fixes

* **controlador:** medir las rectas en el marco de la imagen completa ([c7be2d9](https://github.com/JoseloCelis/ODIN/commit/c7be2d91d0d961e1cba4a4ba1c0e8bb0182e114f))

## [0.9.1](https://github.com/JoseloCelis/ODIN/compare/v0.9.0...v0.9.1) (2026-12-02)


### Bug Fixes

* **ci:** corregir las notas de release que anunciaban lo no entregado ([3242473](https://github.com/JoseloCelis/ODIN/commit/324247338387632db73733e36984c6b777d3f751))
* **ci:** impedir que las notas afirmen superficie de usuario sin cambios en la UI ([0e81465](https://github.com/JoseloCelis/ODIN/commit/0e81465ce14f0d7dd4e64967cc38bd6c6465bdc2))
* **ci:** quitar la contradicción del prompt de notas de release ([a2306df](https://github.com/JoseloCelis/ODIN/commit/a2306dfef0adc8d4408ca5ded1f40c78482e5e97))

## [0.9.0](https://github.com/JoseloCelis/ODIN/compare/v0.8.0...v0.9.0) (2026-12-02)


### Features

* **utils:** exportar mediciones a XLSX ([2a707c3](https://github.com/JoseloCelis/ODIN/commit/2a707c336f57396a2d8f06c1b9b970fbf9ad1874))
* **utils:** exportar mediciones a XLSX ([43ebbd8](https://github.com/JoseloCelis/ODIN/commit/43ebbd8a1ffa45fa84bc3958b3b63e6cb8b237c2))

## [0.8.0](https://github.com/JoseloCelis/ODIN/compare/v0.7.0...v0.8.0) (2026-12-02)


### Features

* **utils:** exportar mediciones a CSV por geometría ([d2556f3](https://github.com/JoseloCelis/ODIN/commit/d2556f3827feb5101f24bdcf2427cb23a13f1d6c))

## [0.7.0](https://github.com/JoseloCelis/ODIN/compare/v0.6.0...v0.7.0) (2026-12-02)


### Features

* **Ajustes:** agregar MedicionCirculo con radio ajustado y calidad ([43da9be](https://github.com/JoseloCelis/ODIN/commit/43da9bec7283bb35e7a2e77cda8035f80d1f89fc))
* **Ajustes:** agregar MedicionCirculo con radio ajustado y calidad ([7db7bb8](https://github.com/JoseloCelis/ODIN/commit/7db7bb8d3a00d59d7ed521e1202456d96985a3b3))

## [0.6.0](https://github.com/JoseloCelis/ODIN/compare/v0.5.0...v0.6.0) (2026-12-02)


### Features

* **ajustes:** agregar circulo_mc con Gauss-Newton geométrico ([7e00c5a](https://github.com/JoseloCelis/ODIN/commit/7e00c5ad41a3b7705dc4d6eace197c53478d3171))
* **ajustes:** agregar circulo_mc con Gauss-Newton geométrico (Fase 1/3) ([345f252](https://github.com/JoseloCelis/ODIN/commit/345f25295fd5882bef2a051102e945411c365a40))

## [0.5.0](https://github.com/JoseloCelis/ODIN/compare/v0.4.10...v0.5.0) (2026-12-01)


### Features

* **design:** versionar el sistema de diseño y los seis artboards ([#95](https://github.com/JoseloCelis/ODIN/issues/95)) ([3307382](https://github.com/JoseloCelis/ODIN/commit/330738228fc95ce8c53d3eeea8b2e35070f92994))

## [0.4.10](https://github.com/JoseloCelis/ODIN/compare/v0.4.9...v0.4.10) (2026-11-30)


### Bug Fixes

* **docs:** cortar el ciclo de releases del sync automático + tests de sync_docs.py ([#90](https://github.com/JoseloCelis/ODIN/issues/90)) ([39d450f](https://github.com/JoseloCelis/ODIN/commit/39d450fbc03a5e10e08d07df6000b80025075886))

## [0.4.9](https://github.com/JoseloCelis/ODIN/compare/v0.4.8...v0.4.9) (2026-11-28)


### Documentation

* **agentes:** documentar los espejos de docs/ y sincronizar el CHANGELOG con 0.4.8 ([#66](https://github.com/JoseloCelis/ODIN/issues/66)) ([6ab6c0a](https://github.com/JoseloCelis/ODIN/commit/6ab6c0aa1d2c4b25558057db66de98d7264556c3))

## [0.4.8](https://github.com/JoseloCelis/ODIN/compare/v0.4.7...v0.4.8) (2026-11-28)


### Documentation

* **diseno:** actualizar el contrato del sistema de diseño al estado real ([#63](https://github.com/JoseloCelis/ODIN/issues/63)) ([48de38d](https://github.com/JoseloCelis/ODIN/commit/48de38d00ebb9a8ac067664a82704b183e8b4363))

## [0.4.7](https://github.com/JoseloCelis/ODIN/compare/v0.4.6...v0.4.7) (2026-11-28)


### Documentation

* **agentes:** corregir la regla de tokens y recortar la sección 10 al mínimo indispensable ([#61](https://github.com/JoseloCelis/ODIN/issues/61)) ([8b73deb](https://github.com/JoseloCelis/ODIN/commit/8b73debd29fe4b92ed4fbca17174133b48ead87e))

## [0.4.6](https://github.com/JoseloCelis/ODIN/compare/v0.4.5...v0.4.6) (2026-11-28)


### Documentation

* **agentes:** documentar el sistema de diseno, el tooling MCP y las decisiones durables ([#59](https://github.com/JoseloCelis/ODIN/issues/59)) ([ee97954](https://github.com/JoseloCelis/ODIN/commit/ee9795437c8cd9bba2a4c1c2da2f1bb19cb24337))

## [0.4.5](https://github.com/JoseloCelis/ODIN/compare/v0.4.4...v0.4.5) (2026-11-26)


### Bug Fixes

* **ci:** usar PAT en el auto-merge para que el push a main dispare Release-Please ([#56](https://github.com/JoseloCelis/ODIN/issues/56)) ([2067f7f](https://github.com/JoseloCelis/ODIN/commit/2067f7ffb95f033ee1e472b335bd272590738594))

## [0.4.4](https://github.com/JoseloCelis/ODIN/compare/v0.4.3...v0.4.4) (2026-11-26)


### Documentation

* **agentes:** Azure es espejo, main la unica rama de largo plazo ([#54](https://github.com/JoseloCelis/ODIN/issues/54)) ([4e34d0c](https://github.com/JoseloCelis/ODIN/commit/4e34d0ca94c46013f1f8fe7b98b233d2924a6aae))

## [0.4.3](https://github.com/JoseloCelis/ODIN/compare/v0.4.2...v0.4.3) (2026-11-26)


### Documentation

* versionar docs/ para Azure Wiki ([5cef2a4](https://github.com/JoseloCelis/ODIN/commit/5cef2a4f141a0a9d07c71f60df00a98badc98765))

## [0.4.2](https://github.com/JoseloCelis/ODIN/compare/v0.4.1...v0.4.2) (2026-11-25)


### Documentation

* **odd:** registrar la deuda de registro cerrada en 037db96 ([cba557d](https://github.com/JoseloCelis/ODIN/commit/cba557d3474ddbfdd6894c12e68be0d8e76fff64))

## [0.4.1](https://github.com/JoseloCelis/ODIN/compare/v0.4.0...v0.4.1) (2026-11-25)


### Bug Fixes

* **procesamiento:** no decidir la geometria por ruido de redondeo ([fbe96bb](https://github.com/JoseloCelis/ODIN/commit/fbe96bb21b1c32009c36e1838b104d6750aea82c))
* **procesamiento:** no decidir la geometria por ruido de redondeo ([01d2f65](https://github.com/JoseloCelis/ODIN/commit/01d2f6584bdd23f5b517951dbc343ed50579b46a))

## [0.4.0](https://github.com/JoseloCelis/ODIN/compare/v0.3.1...v0.4.0) (2026-11-25)


### Features

* **procesamiento:** acotar la medicion del trazo a las orillas de su par ([910424e](https://github.com/JoseloCelis/ODIN/commit/910424e04b1ef5185abcd90dbc3484d56390a27b))
* **procesamiento:** medir el trazo entre las orillas de su par de picos ([c231d57](https://github.com/JoseloCelis/ODIN/commit/c231d574e07c4bd11f49d5b5d9490a0d2d7519c1))
* **procesamiento:** refinar las orillas del trazo con cota subpíxel (±0.5 px) ([0651c4d](https://github.com/JoseloCelis/ODIN/commit/0651c4d8b2f0abd1d63a580d7e2b2c13a1a02d3c))
* **procesamiento:** seleccionar el trazo correcto por intensidad (franja oscura) ([87acfa9](https://github.com/JoseloCelis/ODIN/commit/87acfa952e2c5b41f71a840c3f82920c01eb5795))
* **procesamiento:** definir la orilla como región conexa del perfil, no como máximo local ([149b03a](https://github.com/JoseloCelis/ODIN/commit/149b03a68b0e6d2e8a3c1c6e10b5d8a7b1c2d3e4))

### Bug Fixes

* **procesamiento:** no decidir la geometria por ruido de redondeo ([fbe96bb](https://github.com/JoseloCelis/ODIN/commit/fbe96bb21b1c32009c36e1838b104d6750aea82c))
* **procesamiento:** no decidir la geometria por ruido de redondeo ([01d2f65](https://github.com/JoseloCelis/ODIN/commit/01d2f6584bdd23f5b517951dbc343ed50579b46a))

### Refactor

* **registro:** llevar el registro de la aplicación a logging ([037db96](https://github.com/JoseloCelis/ODIN/commit/037db9634a8e5b3c4d2e1f6a7b8c9d0e1f2a3b4c5))
* **procesamiento:** limpieza de ramas y sincronización de changelogs ([d420db4](https://github.com/JoseloCelis/ODIN/commit/d420db4))
