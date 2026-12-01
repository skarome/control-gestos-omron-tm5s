# ======================================================================
#  config.py  -  CONFIGURACIÓN DEL PROYECTO
#  Control por Gestos del Robot OMRON TM5S
#  UTH · Robótica Industrial · Equipo 3
#
#  ¿Para qué sirve este archivo?
#  Aquí están TODOS los valores que se pueden cambiar sin tocar el resto
#  del programa: si se usa o no el robot, la IP, la velocidad, el tamaño
#  de la ventana, etc. Los demás archivos leen estos valores.
# ======================================================================


# ----------------------------------------------------------------------
# 1. MODO DE TRABAJO
# ----------------------------------------------------------------------
# True  -> NO se conecta a ningún robot. Solo se muestran en la Terminal
#          las órdenes que se enviarían. Sirve para practicar los gestos.
# False -> Se conecta al robot real (o al simulador) por cable de red.
MODO_SIMULACION = True


# ----------------------------------------------------------------------
# 2. CONEXIÓN CON EL ROBOT
# ----------------------------------------------------------------------
# Dirección IP del robot. Se ve en TMflow (System > Network) o en el
# Notice Log cuando el proyecto llega al bloque "Listen Node".
# Para probar con robot_falso.py en la misma computadora: "127.0.0.1"
IP_DEL_ROBOT = "192.168.1.10"

# Puerto del Listen Node. OMRON siempre usa el 5890.
PUERTO_DEL_ROBOT = 5890


# ----------------------------------------------------------------------
# 3. CÁMARA Y VENTANA
# ----------------------------------------------------------------------
# Número de la cámara: 0 = cámara de la laptop, 1 = cámara USB externa.
NUMERO_DE_CAMARA = 0

# True = la imagen se ve como un espejo (más natural para la persona).
MODO_ESPEJO = True

# Tamaño de la ventana de la cámara (ancho en píxeles).
# El alto se calcula solo para que la imagen no se deforme.
ANCHO_DE_VENTANA = 720


# ----------------------------------------------------------------------
# 4. MOVIMIENTO DEL ROBOT (siempre lento y corto, por seguridad)
# ----------------------------------------------------------------------
# Cuántos milímetros se mueve el robot con cada orden.
PASO_EN_MM = 20

# Velocidad de los movimientos cortos, en milímetros por segundo.
VELOCIDAD_MM_POR_SEGUNDO = 50

# Velocidad para regresar a la posición inicial (HOME), en porcentaje.
VELOCIDAD_HOME_PORCENTAJE = 10

# Tiempo que tarda el robot en acelerar, en milisegundos.
TIEMPO_DE_ACELERACION_MS = 200

# Límite de seguridad: el robot nunca se alejará más de esta distancia
# (en milímetros) de la posición inicial, en ningún eje.
LIMITE_DE_DISTANCIA_MM = 150

# Qué movimiento hace el robot con cada dirección: (X, Y, Z) en milímetros.
#   X = adelante / atrás
#   Y = izquierda / derecha
#   Z = arriba / abajo
# Si en el laboratorio el robot se mueve al lado contrario del gesto,
# solo hay que cambiar el signo (por ejemplo -PASO_EN_MM por PASO_EN_MM).
MOVIMIENTO_POR_DIRECCION = {
    "DERECHA":   (0, -PASO_EN_MM, 0),
    "IZQUIERDA": (0,  PASO_EN_MM, 0),
    "ARRIBA":    (0, 0,  PASO_EN_MM),
    "ABAJO":     (0, 0, -PASO_EN_MM),
    "ADELANTE":  ( PASO_EN_MM, 0, 0),
    "ATRAS":     (-PASO_EN_MM, 0, 0),
}

# Posición inicial (HOME): ángulos de las 6 articulaciones, en grados.
# IMPORTANTE: es un ejemplo. Hay que cambiarlo por la posición segura
# que usen en el laboratorio (se lee en TMflow).
ANGULOS_HOME = (0, 0, 90, 0, 90, 0)


# ----------------------------------------------------------------------
# 5. PINZA
# ----------------------------------------------------------------------
# True si el robot tiene pinza. False si no tiene.
HAY_PINZA = True

# Instrucción que se le manda al robot para cerrar y abrir la pinza.
# Depende de la pinza del laboratorio: preguntar al catedrático qué
# salida digital (DO) usa.
INSTRUCCION_CERRAR_PINZA = 'IO["EndModule"].DO[0]=1'
INSTRUCCION_ABRIR_PINZA = 'IO["EndModule"].DO[0]=0'


# ----------------------------------------------------------------------
# 6. TIEMPOS DE LOS GESTOS (seguridad contra órdenes por accidente)
# ----------------------------------------------------------------------
# Segundos que hay que mantener un gesto para que se ejecute.
SEGUNDOS_PARA_CONFIRMAR = 1.0

# Si se mantiene un gesto de movimiento, cada cuántos segundos se repite.
SEGUNDOS_PARA_REPETIR = 1.0

# Si la cámara no ve la mano durante este tiempo, el robot se detiene.
SEGUNDOS_SIN_MANO = 0.5

# Gestos extra para mover adelante y atrás (tres dedos / pulgar y meñique).
# Poner False si confunden al programa.
USAR_GESTOS_EXTRA = True
