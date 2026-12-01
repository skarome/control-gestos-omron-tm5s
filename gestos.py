# ======================================================================
#  gestos.py  -  RECONOCIMIENTO DE GESTOS
#  Control por Gestos del Robot OMRON TM5S
#  UTH · Robótica Industrial · Equipo 3
#
#  ¿Para qué sirve este archivo?
#  MediaPipe nos entrega 21 puntos de la mano (como un esqueleto).
#  Este archivo mira esos puntos y decide QUÉ GESTO está haciendo la
#  persona: mano abierta, puño, V, pulgar arriba, dedo apuntando, etc.
#  También revisa los puntos del cuerpo para saber si tiene los brazos
#  cruzados.
#
#  Los 21 puntos de la mano (números de MediaPipe):
#
#                 8   12  16  20      <- puntas de los dedos
#                 |   |   |   |
#                 7   11  15  19
#           4     |   |   |   |
#           |     6   10  14  18
#           3     |   |   |   |
#            \    5---9---13--17      <- nudillos
#             2    \         /
#              \    \       /
#               1    \     /
#                \    \   /
#                 0 (muñeca)
#
#   Pulgar: 1-2-3-4    Índice: 5-6-7-8    Medio: 9-10-11-12
#   Anular: 13-14-15-16    Meñique: 17-18-19-20
# ======================================================================
import math


# ----------------------------------------------------------------------
# NÚMEROS DE LOS PUNTOS DE LA MANO
# Cada dedo se guarda como (nudillo, articulación media, articulación de
# arriba, punta).
# ----------------------------------------------------------------------
MUNECA = 0
DEDO_PULGAR = (1, 2, 3, 4)
DEDO_INDICE = (5, 6, 7, 8)
DEDO_MEDIO = (9, 10, 11, 12)
DEDO_ANULAR = (13, 14, 15, 16)
DEDO_MENIQUE = (17, 18, 19, 20)

# Pares de puntos que se unen con una línea para dibujar el esqueleto
# de la mano en la pantalla.
LINEAS_DEL_ESQUELETO = [
    (0, 1), (1, 2), (2, 3), (3, 4),            # pulgar
    (0, 5), (5, 6), (6, 7), (7, 8),            # índice
    (5, 9), (9, 10), (10, 11), (11, 12),       # medio
    (9, 13), (13, 14), (14, 15), (15, 16),     # anular
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),  # meñique y palma
]

# Puntos del cuerpo que usamos (números de MediaPipe Pose).
HOMBRO_IZQUIERDO = 11
HOMBRO_DERECHO = 12
MUNECA_IZQUIERDA = 15
MUNECA_DERECHA = 16

# Texto que se muestra en la ventana para cada gesto.
# (OpenCV no puede escribir tildes ni ñ, por eso van sin ellas.)
NOMBRE_EN_PANTALLA = {
    "MANO_ABIERTA": "Mano abierta",
    "PUNO": "Puno cerrado",
    "V": "Dos dedos en V",
    "PULGAR_ARRIBA": "Pulgar arriba",
    "DERECHA": "Apunta a la derecha",
    "IZQUIERDA": "Apunta a la izquierda",
    "ARRIBA": "Apunta arriba",
    "ABAJO": "Apunta abajo",
    "TRES_DEDOS": "Tres dedos",
    "PULGAR_Y_MENIQUE": "Pulgar y menique",
    "BRAZOS_CRUZADOS": "Brazos cruzados",
}


# ----------------------------------------------------------------------
# FUNCIONES DE AYUDA (cálculos de geometría)
# ----------------------------------------------------------------------
def distancia(punto_a, punto_b):
    """Distancia en línea recta entre dos puntos de la imagen."""
    return math.hypot(punto_a.x - punto_b.x, punto_a.y - punto_b.y)


def angulo_en_punto(punto_a, punto_centro, punto_b):
    """Ángulo (en grados) que se forma en 'punto_centro'.
    180 grados = los tres puntos están en línea recta (dedo estirado).
    Un ángulo pequeño = el dedo está doblado."""
    vector_1 = (punto_a.x - punto_centro.x, punto_a.y - punto_centro.y)
    vector_2 = (punto_b.x - punto_centro.x, punto_b.y - punto_centro.y)
    largo_1 = math.hypot(*vector_1)
    largo_2 = math.hypot(*vector_2)
    if largo_1 == 0 or largo_2 == 0:
        return 0
    coseno = (vector_1[0] * vector_2[0] + vector_1[1] * vector_2[1]) / (largo_1 * largo_2)
    coseno = max(-1.0, min(1.0, coseno))   # evita errores por redondeo
    return math.degrees(math.acos(coseno))


# ----------------------------------------------------------------------
# ¿QUÉ DEDOS ESTÁN ESTIRADOS?
# ----------------------------------------------------------------------
def dedo_esta_estirado(puntos, dedo):
    """Un dedo está estirado si está casi recto en sus dos articulaciones.
    Medimos el ángulo y no la altura, así funciona aunque la mano apunte
    hacia arriba, hacia abajo o a los lados."""
    nudillo, medio, arriba, punta = dedo
    recto_en_medio = angulo_en_punto(puntos[nudillo], puntos[medio], puntos[arriba]) > 150
    recto_arriba = angulo_en_punto(puntos[medio], puntos[arriba], puntos[punta]) > 140
    return recto_en_medio and recto_arriba


def pulgar_esta_estirado(puntos):
    """El pulgar se mueve distinto a los otros dedos. Lo consideramos
    estirado si su punta se aleja de la palma (del meñique y del índice)."""
    punta = puntos[4]
    lejos_del_menique = distancia(punta, puntos[17]) > distancia(puntos[3], puntos[17]) * 1.1
    lejos_del_indice = distancia(punta, puntos[5]) > distancia(puntos[2], puntos[5]) * 0.9
    return lejos_del_menique and lejos_del_indice


def revisar_dedos(puntos):
    """Devuelve 5 valores True/False: pulgar, índice, medio, anular, meñique."""
    return (
        pulgar_esta_estirado(puntos),
        dedo_esta_estirado(puntos, DEDO_INDICE),
        dedo_esta_estirado(puntos, DEDO_MEDIO),
        dedo_esta_estirado(puntos, DEDO_ANULAR),
        dedo_esta_estirado(puntos, DEDO_MENIQUE),
    )


def hacia_donde_apunta_el_indice(puntos):
    """Mira la línea que va del nudillo del índice (5) a su punta (8)
    y dice hacia dónde apunta: ARRIBA, ABAJO, DERECHA o IZQUIERDA.
    Si apunta en diagonal devuelve None, para no confundirse."""
    cambio_x = puntos[8].x - puntos[5].x
    cambio_y = puntos[8].y - puntos[5].y   # en las imágenes, 'y' crece hacia ABAJO
    angulo = math.degrees(math.atan2(-cambio_y, cambio_x))   # 0 = derecha, 90 = arriba

    if -30 <= angulo <= 30:
        return "DERECHA"
    if 60 <= angulo <= 120:
        return "ARRIBA"
    if angulo >= 150 or angulo <= -150:
        return "IZQUIERDA"
    if -120 <= angulo <= -60:
        return "ABAJO"
    return None


# ----------------------------------------------------------------------
# FUNCIÓN PRINCIPAL: ¿QUÉ GESTO HACE LA MANO?
# ----------------------------------------------------------------------
def reconocer_gesto_de_mano(puntos, usar_gestos_extra=True):
    """Recibe los 21 puntos de la mano y devuelve el nombre del gesto.
    Si la mano no hace ninguno de los gestos conocidos, devuelve None."""
    pulgar, indice, medio, anular, menique = revisar_dedos(puntos)
    cuatro_dedos = (indice, medio, anular, menique)

    # Mano abierta: los 5 dedos estirados  ->  DETENER el robot
    if pulgar and all(cuatro_dedos):
        return "MANO_ABIERTA"

    # Puño: ningún dedo estirado  ->  CERRAR la pinza
    if not pulgar and not any(cuatro_dedos):
        return "PUNO"

    # Pulgar arriba: solo el pulgar, y su punta más arriba que su base
    #   ->  CONTINUAR (activar el robot)
    if pulgar and not any(cuatro_dedos):
        punta_mas_arriba = puntos[4].y < puntos[2].y - 0.05 and puntos[4].y < puntos[5].y
        return "PULGAR_ARRIBA" if punta_mas_arriba else None

    # V: índice y medio estirados  ->  ABRIR la pinza
    if indice and medio and not anular and not menique:
        return "V"

    # Solo el índice: apunta a una dirección  ->  MOVER el robot
    if indice and not medio and not anular and not menique:
        return hacia_donde_apunta_el_indice(puntos)

    # Gestos extra para adelante y atrás
    if usar_gestos_extra:
        if indice and medio and anular and not menique:
            return "TRES_DEDOS"
        if pulgar and menique and not indice and not medio and not anular:
            return "PULGAR_Y_MENIQUE"

    return None


# ----------------------------------------------------------------------
# BRAZOS CRUZADOS (usa los puntos del CUERPO, no de la mano)
# ----------------------------------------------------------------------
def tiene_brazos_cruzados(puntos_cuerpo):
    """Revisa si la persona cruzó los brazos frente al pecho.
    Cuando los brazos se cruzan, cada muñeca pasa al lado contrario
    de su hombro."""
    if puntos_cuerpo is None:
        return False

    hombro_izq = puntos_cuerpo[HOMBRO_IZQUIERDO]
    hombro_der = puntos_cuerpo[HOMBRO_DERECHO]
    muneca_izq = puntos_cuerpo[MUNECA_IZQUIERDA]
    muneca_der = puntos_cuerpo[MUNECA_DERECHA]

    # Si MediaPipe no ve bien alguno de estos puntos, no decidimos nada
    for punto in (hombro_izq, hombro_der, muneca_izq, muneca_der):
        if getattr(punto, "visibility", 1.0) < 0.5:
            return False

    # Comparamos el orden izquierda-derecha de los hombros y de las muñecas.
    # Si el orden de las muñecas es el contrario, los brazos están cruzados.
    orden_hombros = hombro_izq.x - hombro_der.x
    orden_munecas = muneca_izq.x - muneca_der.x
    estan_cruzadas = (orden_hombros * orden_munecas) < 0

    # Además las muñecas deben estar a la altura del pecho (bajo los hombros)
    altura_hombros = (hombro_izq.y + hombro_der.y) / 2
    a_la_altura_del_pecho = (muneca_izq.y > altura_hombros - 0.05 and
                             muneca_der.y > altura_hombros - 0.05)

    return estan_cruzadas and a_la_altura_del_pecho
