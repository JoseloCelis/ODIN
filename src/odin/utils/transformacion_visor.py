"""Transformación de coordenadas imagen↔widget bajo `ContentFit.CONTAIN` (S4).

Módulo puro: sin `gi`, sin GTK y sin E/A, así es probable sin display y no
arrastra GTK a `utils/`. Es la única definición de la conversión entre los
píxeles de la imagen y las coordenadas del widget:

  - `transformar_contain`: imagen → widget. Escala uniforme
    `min(w/img_w, h/img_h)` centrada (letterbox), la que aplica el
    `Gtk.Picture` con `ContentFit.CONTAIN` de ODIN.
  - `destransformar_contain`: widget → imagen, su inversa, con el resultado
    acotado a los límites de la imagen: un puntero caído en la banda del
    letterbox o arrastrado fuera del widget vuelve al borde pintado.

`views/overlay_medicion` reexporta `transformar_contain` para no romper los
imports existentes; `utils/handleImage.recortar_imagen` usa la inversa en
lugar de mantener una copia de la fórmula.

Identificadores, comentarios y textos en español.
"""

from __future__ import annotations

from typing import Any

Punto = tuple[float, float]

# Tolerancia con la que una coordenada casi entera se considera entera: en el
# round-trip imagen→widget→imagen el error de coma flotante deja valores como
# 49.999999999999996, que `int()` trunca a 49. Redondearlos cura el round-trip
# sin tocar las coordenadas fraccionarias reales que entrega el ratón.
_UMBRAL_ENTERO = 1e-9


def _escala_y_desplazamiento(
    tam_imagen: tuple[int, int],
    tam_widget: tuple[int, int],
) -> tuple[float, float, float]:
    """Escala uniforme y centrado del `ContentFit.CONTAIN` para estos tamaños."""
    ancho_img, alto_img = tam_imagen
    ancho, alto = tam_widget
    if ancho_img <= 0 or alto_img <= 0 or ancho <= 0 or alto <= 0:
        raise ValueError(
            "las dimensiones de imagen y widget deben ser positivas: "
            f"imagen={tam_imagen}, widget={tam_widget}"
        )
    escala = min(ancho / ancho_img, alto / alto_img)
    despl_x = (ancho - ancho_img * escala) / 2.0
    despl_y = (alto - alto_img * escala) / 2.0
    return escala, despl_x, despl_y


def transformar_contain(
    punto: Any,
    tam_imagen: tuple[int, int],
    tam_widget: tuple[int, int],
) -> Punto:
    """Punto de imagen → coordenadas de widget bajo `ContentFit.CONTAIN`.

    Escala uniforme `min(w/img_w, h/img_h)` con centrado (letterbox), la misma
    que aplica el `Gtk.Picture` de la pestaña «bordes». Las dimensiones deben
    ser positivas; `dibujar_medicion` las comprueba antes de dibujar.
    """
    escala, despl_x, despl_y = _escala_y_desplazamiento(tam_imagen, tam_widget)
    return (punto[0] * escala + despl_x, punto[1] * escala + despl_y)


def destransformar_contain(
    punto: Any,
    tam_imagen: tuple[int, int],
    tam_widget: tuple[int, int],
) -> Punto:
    """Coordenadas de widget → píxeles de imagen: la inversa de `transformar_contain`.

    Descuenta el centrado (letterbox) antes de dividir por la escala y acota el
    resultado a los límites de la imagen (`0..ancho` × `0..alto`): un punto
    dentro de la banda del letterbox vuelve al borde de la imagen pintada y uno
    arrastrado fuera del widget no produce píxeles negativos ni mayores que el
    borde. Es la única definición de widget→imagen: `recortar_imagen` y el ROI
    del visor la comparten (S4).
    """
    ancho_img, alto_img = tam_imagen
    escala, despl_x, despl_y = _escala_y_desplazamiento(tam_imagen, tam_widget)
    x = _entero_si_cerca((punto[0] - despl_x) / escala)
    y = _entero_si_cerca((punto[1] - despl_y) / escala)
    return (
        max(0.0, min(x, float(ancho_img))),
        max(0.0, min(y, float(alto_img))),
    )


def _entero_si_cerca(valor: float) -> float:
    """Redondea una coordenada que es entera salvo por el error de coma flotante."""
    redondeado = round(valor)
    if abs(valor - redondeado) < _UMBRAL_ENTERO:
        return float(redondeado)
    return valor
