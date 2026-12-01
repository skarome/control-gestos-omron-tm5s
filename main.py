# ======================================================================
#  main.py  -  PROGRAMA PRINCIPAL
#  Control por Gestos del Robot OMRON TM5S
#  UTH · Robótica Industrial · Equipo 3
#
#  ¿Qué hace este programa? (los 5 pasos de la propuesta)
#
#   1. La cámara graba a la persona ............ (OpenCV)
#   2. Se detecta la mano y el cuerpo .......... (MediaPipe: 21 puntos de la
#                                                 mano y 33 del cuerpo)
#   3. Se reconoce el gesto .................... (archivo gestos.py)
#   4. El gesto se convierte en una orden ...... (clase ControlDelRobot,
#                                                 con reglas de seguridad)
#   5. La orden se envía al robot por la red ... (archivo robot_tm.py)
#
#  Cómo usarlo:
#     - En VS Code: abrir main.py y presionar el botón ▶ (Ejecutar).
#     - O doble clic en iniciar.bat
#
#  Teclas dentro de la ventana de la cámara:
#     Q o la X de la ventana = salir       ESPACIO = detener el robot
# ======================================================================

# ----------------------------------------------------------------------
# LIBRERÍAS
# ----------------------------------------------------------------------
import os                 # para manejar carpetas y archivos
import socket             # para evitar que el programa se abra dos veces
import sys                # para cerrar el programa
import time               # para medir los segundos que se sostiene un gesto
import urllib.request     # para descargar los modelos de MediaPipe

import cv2                                    # OpenCV: cámara y ventana
import mediapipe as mp                        # MediaPipe: detección de mano/cuerpo
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

# Nuestros propios archivos
import config
from gestos import (LINEAS_DEL_ESQUELETO, NOMBRE_EN_PANTALLA,
                    reconocer_gesto_de_mano, tiene_brazos_cruzados)
from robot_tm import RobotOmron, RobotSimulado


# ======================================================================
#  PARTE 1: PREPARACIÓN
# ======================================================================

# Carpeta donde está este archivo (para encontrar los modelos)
CARPETA_DEL_PROYECTO = os.path.dirname(os.path.abspath(__file__))
CARPETA_DE_MODELOS = os.path.join(CARPETA_DEL_PROYECTO, "modelos")

# Modelos de inteligencia artificial de MediaPipe.
# Se descargan solos la primera vez que se ejecuta el programa.
MODELOS = {
    "hand_landmarker.task":         # detecta los 21 puntos de la mano
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
        "hand_landmarker/float16/latest/hand_landmarker.task",
    "pose_landmarker_lite.task":    # detecta los 33 puntos del cuerpo
        "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
        "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
}

# Tabla: qué ORDEN corresponde a cada GESTO (igual a la tabla de la propuesta)
ORDEN_DE_CADA_GESTO = {
    "MANO_ABIERTA":     "DETENER",
    "PULGAR_ARRIBA":    "CONTINUAR",
    "PUNO":             "CERRAR_PINZA",
    "V":                "ABRIR_PINZA",
    "DERECHA":          "DERECHA",
    "IZQUIERDA":        "IZQUIERDA",
    "ARRIBA":           "ARRIBA",
    "ABAJO":            "ABAJO",
    "TRES_DEDOS":       "ADELANTE",
    "PULGAR_Y_MENIQUE": "ATRAS",
    "BRAZOS_CRUZADOS":  "HOME",
}

# Órdenes que son movimientos (se pueden repetir si se sostiene el gesto)
ORDENES_DE_MOVIMIENTO = set(config.MOVIMIENTO_POR_DIRECCION.keys())

# Puerto que se usa como "candado" para que no se abra dos veces
PUERTO_CANDADO = 50999

# Nombre de la ventana de la cámara
NOMBRE_DE_VENTANA = "Control por Gestos - OMRON TM5S - Equipo 3"

# Colores (OpenCV usa el orden Azul, Verde, Rojo)
VERDE = (60, 170, 40)
VERDE_UTH = (80, 160, 30)
ROJO = (40, 40, 220)
BLANCO = (255, 255, 255)
GRIS = (170, 170, 170)
AMARILLO = (0, 210, 255)
FONDO_OSCURO = (35, 30, 25)


def evitar_doble_ventana():
    """Reserva un puerto de la computadora. Si ya está ocupado, quiere decir
    que el programa ya está abierto, y entonces este se cierra."""
    candado = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        candado.bind(("127.0.0.1", PUERTO_CANDADO))
    except OSError:
        print("El programa YA está abierto en otra ventana. Ciérrenlo primero (tecla Q).")
        sys.exit(1)
    return candado      # hay que guardarlo para que el candado no se suelte


def descargar_modelos():
    """Descarga los modelos de MediaPipe si todavía no están en la carpeta."""
    os.makedirs(CARPETA_DE_MODELOS, exist_ok=True)
    for nombre, enlace in MODELOS.items():
        ruta = os.path.join(CARPETA_DE_MODELOS, nombre)
        if not os.path.exists(ruta):
            print(f"Descargando modelo {nombre} (solo la primera vez)...")
            urllib.request.urlretrieve(enlace, ruta)


def crear_detectores():
    """Prepara los dos detectores de MediaPipe: uno para la MANO y otro
    para el CUERPO (este último solo se usa para los brazos cruzados)."""
    opciones_mano = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(
            model_asset_path=os.path.join(CARPETA_DE_MODELOS, "hand_landmarker.task")),
        running_mode=vision.RunningMode.VIDEO,   # modo video: usa los cuadros anteriores
        num_hands=1,                             # solo una mano (una persona controla)
        min_hand_detection_confidence=0.6,       # qué tan seguro debe estar (0 a 1)
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )
    opciones_cuerpo = vision.PoseLandmarkerOptions(
        base_options=mp_python.BaseOptions(
            model_asset_path=os.path.join(CARPETA_DE_MODELOS, "pose_landmarker_lite.task")),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
    )
    detector_de_mano = vision.HandLandmarker.create_from_options(opciones_mano)
    detector_de_cuerpo = vision.PoseLandmarker.create_from_options(opciones_cuerpo)
    return detector_de_mano, detector_de_cuerpo


# ======================================================================
#  PARTE 2: CONTROL DEL ROBOT CON REGLAS DE SEGURIDAD
# ======================================================================
class ControlDelRobot:
    """Decide CUÁNDO se envía cada orden al robot.

    Reglas de seguridad (de la propuesta):
      1. El robot empieza PAUSADO. Se activa con PULGAR ARRIBA.
      2. MANO ABIERTA detiene el robot AL INSTANTE.
      3. Si la cámara deja de ver la mano, el robot se detiene.
      4. Los demás gestos se deben SOSTENER un momento (1 segundo).
      5. El robot no se aleja más de LIMITE_DE_DISTANCIA_MM de HOME.
      6. Si se pierde la conexión con el robot, todo se pausa.
    """

    def __init__(self, robot):
        self.robot = robot
        self.esta_activo = False            # regla 1: empieza pausado
        self.posicion_desde_home = [0, 0, 0]  # X, Y, Z en mm (lo que se ha movido)

        # Datos para saber cuánto tiempo se ha sostenido el gesto
        self.gesto_actual = None
        self.momento_en_que_empezo = 0.0
        self.momento_ultima_orden = 0.0
        self.ya_se_ejecuto = False
        self.momento_ultima_mano = time.time()

        self.mensaje = "Haz PULGAR ARRIBA para activar"

    # ------------------------------------------------------------------
    def detener(self, motivo):
        """Detiene el robot y lo deja en pausa."""
        self.robot.detener()
        if self.esta_activo:
            print(f"[SEGURIDAD] Robot detenido: {motivo}")
        self.esta_activo = False
        self.mensaje = f"DETENIDO: {motivo}"

    def avance_del_gesto(self, ahora):
        """Qué tanto se ha sostenido el gesto: de 0.0 (nada) a 1.0 (listo).
        Se usa para dibujar la barra verde."""
        if self.gesto_actual is None or self.ya_se_ejecuto:
            return 0.0
        return min(1.0, (ahora - self.momento_en_que_empezo) / config.SEGUNDOS_PARA_CONFIRMAR)

    # ------------------------------------------------------------------
    def revisar_gesto(self, gesto, se_ve_la_mano, ahora):
        """Se llama en cada imagen de la cámara con el gesto reconocido."""

        # --- Regla 6: si se perdió la conexión con el robot, pausar ---
        if not self.robot.conectado:
            self.esta_activo = False
            self.mensaje = "SIN CONEXION con el robot"
            return

        # --- Regla 3: si no se ve la mano, detener ---
        if se_ve_la_mano or gesto == "BRAZOS_CRUZADOS":
            self.momento_ultima_mano = ahora
        elif self.esta_activo and ahora - self.momento_ultima_mano > config.SEGUNDOS_SIN_MANO:
            self.detener("no se ve la mano")

        # --- Regla 2: mano abierta detiene AL INSTANTE ---
        if gesto == "MANO_ABIERTA":
            if self.esta_activo or self.gesto_actual != "MANO_ABIERTA":
                self.detener("mano abierta")
            self.gesto_actual = gesto
            self.ya_se_ejecuto = True
            return

        # --- Regla 4: si el gesto cambió, empezamos a contar el tiempo ---
        if gesto != self.gesto_actual:
            self.gesto_actual = gesto
            self.momento_en_que_empezo = ahora
            self.ya_se_ejecuto = False
            return
        if gesto is None:
            return

        # ¿Ya se sostuvo el tiempo suficiente?
        if ahora - self.momento_en_que_empezo < config.SEGUNDOS_PARA_CONFIRMAR:
            return

        orden = ORDEN_DE_CADA_GESTO.get(gesto)
        if self.ya_se_ejecuto:
            # Solo los movimientos se repiten mientras se sostiene el gesto
            es_movimiento = orden in ORDENES_DE_MOVIMIENTO
            toca_repetir = ahora - self.momento_ultima_orden >= config.SEGUNDOS_PARA_REPETIR
            if not (es_movimiento and toca_repetir):
                return

        self.ejecutar_orden(orden)
        self.ya_se_ejecuto = True
        self.momento_ultima_orden = ahora

    # ------------------------------------------------------------------
    def ejecutar_orden(self, orden):
        """Convierte la orden en una instrucción para el robot."""

        # CONTINUAR: activa el robot (regla 1)
        if orden == "CONTINUAR":
            self.esta_activo = True
            self.mensaje = "ACTIVO: listo para recibir gestos"
            print("[ORDEN] Continuar: robot activo")
            return

        # Todas las demás órdenes solo funcionan con el robot ACTIVO
        if not self.esta_activo:
            self.mensaje = "Primero haz PULGAR ARRIBA"
            return

        # MOVER: derecha, izquierda, arriba, abajo, adelante, atrás
        if orden in ORDENES_DE_MOVIMIENTO:
            mover_x, mover_y, mover_z = config.MOVIMIENTO_POR_DIRECCION[orden]
            nueva_posicion = [self.posicion_desde_home[0] + mover_x,
                              self.posicion_desde_home[1] + mover_y,
                              self.posicion_desde_home[2] + mover_z]
            # Regla 5: no pasar el límite de distancia
            if any(abs(valor) > config.LIMITE_DE_DISTANCIA_MM for valor in nueva_posicion):
                self.mensaje = f"LIMITE: no se puede mover mas hacia {orden}"
                print(f"[SEGURIDAD] Bloqueado: pasaría el límite de {config.LIMITE_DE_DISTANCIA_MM} mm")
                return
            if self.robot.mover(mover_x, mover_y, mover_z,
                                config.VELOCIDAD_MM_POR_SEGUNDO, config.TIEMPO_DE_ACELERACION_MS):
                self.posicion_desde_home = nueva_posicion
                self.mensaje = f"Mover {orden}"

        # HOME: regresar a la posición inicial
        elif orden == "HOME":
            if self.robot.ir_a_home(config.ANGULOS_HOME, config.VELOCIDAD_HOME_PORCENTAJE,
                                    config.TIEMPO_DE_ACELERACION_MS):
                self.posicion_desde_home = [0, 0, 0]
                self.mensaje = "Regresando a posicion inicial"

        # PINZA: cerrar o abrir
        elif orden in ("CERRAR_PINZA", "ABRIR_PINZA"):
            if not config.HAY_PINZA:
                self.mensaje = "La pinza esta desactivada en config.py"
                return
            if orden == "CERRAR_PINZA":
                self.robot.mover_pinza(config.INSTRUCCION_CERRAR_PINZA)
                self.mensaje = "Cerrar pinza"
            else:
                self.robot.mover_pinza(config.INSTRUCCION_ABRIR_PINZA)
                self.mensaje = "Abrir pinza"

        print("[ORDEN]", self.mensaje)


# ======================================================================
#  PARTE 3: VENTANA Y DIBUJOS EN PANTALLA
# ======================================================================
def tamano_de_pantalla():
    """Devuelve el ancho y alto de la pantalla (en Windows)."""
    try:
        import ctypes
        return (ctypes.windll.user32.GetSystemMetrics(0),
                ctypes.windll.user32.GetSystemMetrics(1))
    except Exception:
        return 1366, 768     # tamaño común de laptop, por si falla


def preparar_ventana(ancho, alto):
    """Crea la ventana con un tamaño fijo y la pone en el centro."""
    cv2.namedWindow(NOMBRE_DE_VENTANA, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
    cv2.resizeWindow(NOMBRE_DE_VENTANA, ancho, alto)
    pantalla_ancho, pantalla_alto = tamano_de_pantalla()
    x = max(0, (pantalla_ancho - ancho) // 2)
    y = max(0, (pantalla_alto - alto) // 2 - 30)    # 30 px por la barra de título
    cv2.moveWindow(NOMBRE_DE_VENTANA, x, y)


def ventana_fue_cerrada():
    """True si la persona cerró la ventana con la X."""
    try:
        return cv2.getWindowProperty(NOMBRE_DE_VENTANA, cv2.WND_PROP_VISIBLE) < 1
    except cv2.error:
        return True


def achicar_imagen(imagen, ancho_deseado):
    """Cambia el tamaño de la imagen de la cámara sin deformarla."""
    alto, ancho = imagen.shape[:2]
    if ancho == ancho_deseado:
        return imagen
    alto_nuevo = int(alto * ancho_deseado / ancho)
    return cv2.resize(imagen, (ancho_deseado, alto_nuevo), interpolation=cv2.INTER_AREA)


def caja_transparente(imagen, esquina_1, esquina_2, color, opacidad=0.65):
    """Dibuja un rectángulo semitransparente (para las barras de texto)."""
    copia = imagen.copy()
    cv2.rectangle(copia, esquina_1, esquina_2, color, -1)
    cv2.addWeighted(copia, opacidad, imagen, 1 - opacidad, 0, imagen)


def escribir(imagen, texto, posicion, tamano=0.55, color=BLANCO):
    """Escribe texto en la imagen (sin tildes: OpenCV no las soporta)."""
    cv2.putText(imagen, texto, posicion, cv2.FONT_HERSHEY_DUPLEX,
                tamano, color, 1, cv2.LINE_AA)


def dibujar_esqueleto_de_mano(imagen, puntos):
    """Dibuja los 21 puntos de la mano y las líneas que los unen."""
    alto, ancho = imagen.shape[:2]
    # MediaPipe da los puntos de 0 a 1; los pasamos a píxeles de la imagen
    en_pixeles = [(int(p.x * ancho), int(p.y * alto)) for p in puntos]
    for inicio, fin in LINEAS_DEL_ESQUELETO:
        cv2.line(imagen, en_pixeles[inicio], en_pixeles[fin], VERDE_UTH, 2, cv2.LINE_AA)
    for punto in en_pixeles:
        cv2.circle(imagen, punto, 4, BLANCO, -1, cv2.LINE_AA)


def dibujar_panel(imagen, control, robot, gesto, ahora):
    """Dibuja la información arriba y abajo de la imagen."""
    alto, ancho = imagen.shape[:2]

    # ----- Barra de arriba: estado, gesto y mensaje -----
    caja_transparente(imagen, (0, 0), (ancho, 62), FONDO_OSCURO)

    texto_estado = "ACTIVO" if control.esta_activo else "PAUSADO"
    color_estado = VERDE if control.esta_activo else ROJO
    cv2.rectangle(imagen, (12, 12), (122, 40), color_estado, -1)
    (ancho_texto, _), _ = cv2.getTextSize(texto_estado, cv2.FONT_HERSHEY_DUPLEX, 0.55, 1)
    escribir(imagen, texto_estado, (12 + (110 - ancho_texto) // 2, 32))

    nombre_gesto = NOMBRE_EN_PANTALLA.get(gesto, "---") if gesto else "Sin gesto"
    escribir(imagen, "Gesto:", (138, 32), 0.5, GRIS)
    escribir(imagen, nombre_gesto, (195, 32), 0.6)
    escribir(imagen, control.mensaje, (14, 55), 0.42, AMARILLO)

    # Barra verde que se llena mientras se sostiene el gesto
    avance = control.avance_del_gesto(ahora)
    if avance > 0:
        inicio_x, fin_x = ancho - 150, ancho - 14
        cv2.rectangle(imagen, (inicio_x, 20), (fin_x, 32), GRIS, 1)
        cv2.rectangle(imagen, (inicio_x + 2, 22),
                      (inicio_x + 2 + int((fin_x - inicio_x - 4) * avance), 30), VERDE_UTH, -1)

    # ----- Barra de abajo: conexión, posición y teclas -----
    caja_transparente(imagen, (0, alto - 30), (ancho, alto), FONDO_OSCURO)
    if config.MODO_SIMULACION:
        texto_conexion, color_conexion = "SIMULACION", BLANCO
    elif robot.conectado:
        texto_conexion, color_conexion = f"ROBOT {robot.ip} OK", VERDE
    else:
        texto_conexion, color_conexion = f"ROBOT {robot.ip} SIN CONEXION", ROJO
    if robot.hubo_error:
        texto_conexion += "  (el robot respondio ERROR)"
        color_conexion = AMARILLO
    escribir(imagen, texto_conexion, (12, alto - 10), 0.42, color_conexion)

    x, y, z = control.posicion_desde_home
    escribir(imagen, f"X {x}  Y {y}  Z {z} mm", (ancho - 330, alto - 10), 0.42)
    escribir(imagen, "Q salir", (ancho - 75, alto - 10), 0.42, GRIS)


# ======================================================================
#  PARTE 4: PROGRAMA PRINCIPAL
# ======================================================================
def main():
    candado = evitar_doble_ventana()

    # --- Preparar MediaPipe ---
    descargar_modelos()
    detector_de_mano, detector_de_cuerpo = crear_detectores()

    # --- Conectar con el robot (o usar el simulado) ---
    if config.MODO_SIMULACION:
        robot = RobotSimulado(config.IP_DEL_ROBOT, config.PUERTO_DEL_ROBOT)
    else:
        robot = RobotOmron(config.IP_DEL_ROBOT, config.PUERTO_DEL_ROBOT)
    robot.conectar()      # si falla, el programa sigue y muestra "SIN CONEXION"
    control = ControlDelRobot(robot)

    # --- Abrir la cámara ---
    camara = cv2.VideoCapture(config.NUMERO_DE_CAMARA, cv2.CAP_DSHOW)   # CAP_DSHOW abre más rápido en Windows
    if not camara.isOpened():
        camara = cv2.VideoCapture(config.NUMERO_DE_CAMARA)
    if not camara.isOpened():
        print("No se pudo abrir la cámara. Cambien NUMERO_DE_CAMARA en config.py")
        robot.desconectar()
        return

    ventana_lista = False
    momento_de_inicio = time.time()
    ultimo_tiempo_ms = -1

    try:
        # Este ciclo se repite con cada imagen de la cámara (unas 30 por segundo)
        while True:
            # PASO 1: tomar una imagen de la cámara
            se_leyo, imagen = camara.read()
            if not se_leyo:
                print("No llega imagen de la cámara")
                control.detener("falla de camara")
                break
            if config.MODO_ESPEJO:
                imagen = cv2.flip(imagen, 1)
            imagen = achicar_imagen(imagen, config.ANCHO_DE_VENTANA)

            if not ventana_lista:
                preparar_ventana(imagen.shape[1], imagen.shape[0])
                ventana_lista = True

            # PASO 2: MediaPipe busca la mano y el cuerpo.
            # Necesita la imagen en colores RGB y el tiempo en milisegundos.
            imagen_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)
            imagen_mediapipe = mp.Image(image_format=mp.ImageFormat.SRGB, data=imagen_rgb)
            tiempo_ms = int((time.time() - momento_de_inicio) * 1000)
            if tiempo_ms <= ultimo_tiempo_ms:
                tiempo_ms = ultimo_tiempo_ms + 1
            ultimo_tiempo_ms = tiempo_ms

            resultado_mano = detector_de_mano.detect_for_video(imagen_mediapipe, tiempo_ms)
            resultado_cuerpo = detector_de_cuerpo.detect_for_video(imagen_mediapipe, tiempo_ms)

            puntos_mano = resultado_mano.hand_landmarks[0] if resultado_mano.hand_landmarks else None
            puntos_cuerpo = resultado_cuerpo.pose_landmarks[0] if resultado_cuerpo.pose_landmarks else None

            # PASO 3: reconocer el gesto (primero brazos cruzados, luego la mano)
            if tiene_brazos_cruzados(puntos_cuerpo):
                gesto = "BRAZOS_CRUZADOS"
            elif puntos_mano is not None:
                gesto = reconocer_gesto_de_mano(puntos_mano, config.USAR_GESTOS_EXTRA)
            else:
                gesto = None

            # PASOS 4 y 5: decidir la orden y enviarla al robot
            ahora = time.time()
            control.revisar_gesto(gesto, puntos_mano is not None, ahora)

            # Dibujar todo y mostrar la ventana
            if puntos_mano is not None:
                dibujar_esqueleto_de_mano(imagen, puntos_mano)
            dibujar_panel(imagen, control, robot, gesto, ahora)
            cv2.imshow(NOMBRE_DE_VENTANA, imagen)

            # Teclas: Q = salir, ESPACIO = detener. La X de la ventana también cierra.
            tecla = cv2.waitKey(1) & 0xFF
            if tecla in (ord("q"), ord("Q")) or ventana_fue_cerrada():
                break
            if tecla == ord(" "):
                control.detener("tecla ESPACIO")

    finally:
        # Al salir (de cualquier forma) se detiene el robot y se cierra todo
        control.detener("programa cerrado")
        robot.desconectar()
        camara.release()
        cv2.destroyAllWindows()
        detector_de_mano.close()
        detector_de_cuerpo.close()
        candado.close()
        print("Programa cerrado.")


if __name__ == "__main__":
    main()
