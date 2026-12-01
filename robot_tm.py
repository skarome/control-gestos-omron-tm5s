# ======================================================================
#  robot_tm.py  -  COMUNICACIÓN CON EL ROBOT OMRON TM5S
#  Control por Gestos del Robot OMRON TM5S
#  UTH · Robótica Industrial · Equipo 3
#
#  ¿Para qué sirve este archivo?
#  Se encarga de HABLAR con el robot por el cable de red.
#
#  En TMflow, el bloque "Listen Node" deja al robot escuchando en el
#  puerto 5890. La computadora le manda mensajes con este formato:
#
#      $TMSCT,<largo>,<número>,<instrucción>,*<checksum>\r\n
#
#  Ejemplo real:
#      $TMSCT,46,1,Move_Line("CAP",0,0,20,0,0,0,50,200,0,false),*35
#
#   - TMSCT       = tipo de mensaje: "instrucción para el robot"
#   - largo       = cuántos caracteres tiene "<número>,<instrucción>"
#   - número      = número de orden (1, 2, 3...), para saber a cuál responde
#   - instrucción = lo que tiene que hacer el robot
#   - checksum    = número de control para saber que el mensaje llegó completo
#
#  El robot contesta, por ejemplo:   $TMSCT,4,1,OK,*5C
#  Si algo está mal contesta ERROR o CPERR (error de comunicación).
#
#  (Fuente: manual de OMRON "Expression Editor and Listen Node", cap. 8)
# ======================================================================
import socket
import threading
import time


def calcular_checksum(texto):
    """XOR de todas las letras del texto, escrito como 2 dígitos hexadecimales."""
    resultado = 0
    for letra in texto.encode("utf-8"):
        resultado ^= letra
    return f"{resultado:02X}"


def armar_mensaje(numero_de_orden, instruccion):
    """Arma el mensaje completo que entiende el robot."""
    datos = f"{numero_de_orden},{instruccion}"
    largo = len(datos.encode("utf-8"))
    cuerpo = f"TMSCT,{largo},{datos},"
    return f"${cuerpo}*{calcular_checksum(cuerpo)}\r\n"


class RobotOmron:
    """Representa al robot real. Se conecta por la red y le manda órdenes."""

    def __init__(self, ip, puerto=5890):
        self.ip = ip
        self.puerto = puerto
        self.conexion = None            # el "cable" de red (socket)
        self.numero_de_orden = 0        # cuenta las órdenes enviadas
        self.conectado = False
        self.ultima_respuesta = ""      # lo último que dijo el robot
        self.hubo_error = False         # True si el robot respondió con error
        self._candado = threading.Lock()    # evita enviar dos mensajes a la vez

    # ------------------------------------------------------------------
    # CONECTAR
    # ------------------------------------------------------------------
    def conectar(self, intentos=3):
        """Intenta conectarse al Listen Node. Si no puede, devuelve False
        y explica en la Terminal qué revisar (no cierra el programa)."""
        for intento in range(1, intentos + 1):
            try:
                print(f"[ROBOT] Conectando a {self.ip}:{self.puerto} (intento {intento} de {intentos})...")
                self.conexion = socket.create_connection((self.ip, self.puerto), timeout=3)
                # Envía los mensajes de inmediato, sin juntarlos (respuesta más rápida)
                self.conexion.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.conexion.settimeout(None)
                self.conectado = True
                # Un "hilo" aparte se queda escuchando lo que responde el robot,
                # así el programa principal no se queda esperando.
                threading.Thread(target=self._escuchar_respuestas, daemon=True).start()
                print("[ROBOT] Conectado al Listen Node")
                return True
            except OSError as error:
                print(f"[ROBOT] No se pudo conectar: {error}")
                time.sleep(1)

        print("\n[ROBOT] NO HAY CONEXIÓN. Revisen:")
        print("   1. Que el proyecto en TMflow esté corriendo y llegó al Listen Node.")
        print(f"   2. Que la IP del robot sea {self.ip} (config.py -> IP_DEL_ROBOT).")
        print("   3. Que el cable de red esté conectado y la laptop tenga una IP")
        print("      de la misma red (ejemplo: robot 192.168.1.10 / laptop 192.168.1.20).")
        print("   4. Probar primero con:  python probar_conexion.py\n")
        return False

    # ------------------------------------------------------------------
    # ESCUCHAR LAS RESPUESTAS DEL ROBOT (corre en un hilo aparte)
    # ------------------------------------------------------------------
    def _escuchar_respuestas(self):
        pendiente = ""
        while self.conectado:
            try:
                datos = self.conexion.recv(1024)
                if not datos:
                    break      # el robot cerró la conexión
                pendiente += datos.decode("utf-8", errors="ignore")
                # Cada respuesta termina en \r\n; las separamos una por una
                while "\r\n" in pendiente:
                    respuesta, pendiente = pendiente.split("\r\n", 1)
                    self._revisar_respuesta(respuesta.strip())
            except OSError:
                break
        if self.conectado:
            print("[ROBOT] Se perdió la conexión con el robot")
        self.conectado = False

    def _revisar_respuesta(self, respuesta):
        if not respuesta:
            return
        self.ultima_respuesta = respuesta
        if "ERROR" in respuesta or "CPERR" in respuesta:
            self.hubo_error = True
            print("[ROBOT responde ERROR]", respuesta)
        else:
            print("[ROBOT responde]", respuesta)

    # ------------------------------------------------------------------
    # DESCONECTAR
    # ------------------------------------------------------------------
    def desconectar(self, salir_del_listen_node=True):
        """Cierra la conexión con el robot.
        salir_del_listen_node=True  -> le manda ScriptExit() para que TMflow
                                       termine el Listen Node y siga su flujo.
        salir_del_listen_node=False -> solo se desconecta; el Listen Node se
                                       queda esperando otra conexión."""
        if self.conectado and salir_del_listen_node:
            self.enviar("ScriptExit()")
            time.sleep(0.3)      # tiempo para que el mensaje alcance a salir
        self.conectado = False
        if self.conexion is not None:
            try:
                # shutdown "despierta" al hilo que escucha, para que termine
                # de verdad y no se quede leyendo la siguiente conexión
                self.conexion.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self.conexion.close()
            except OSError:
                pass
            self.conexion = None

    # ------------------------------------------------------------------
    # ENVIAR UNA INSTRUCCIÓN
    # ------------------------------------------------------------------
    def enviar(self, instruccion):
        """Manda una instrucción. Si la conexión falla, avisa y devuelve False."""
        if not self.conectado:
            print("[ROBOT] Sin conexión, no se envió:", instruccion)
            return False
        with self._candado:
            self.numero_de_orden += 1
            mensaje = armar_mensaje(self.numero_de_orden, instruccion)
            try:
                self.conexion.sendall(mensaje.encode("utf-8"))
                print("[ENVIADO]", mensaje.strip())
                return True
            except OSError as error:
                print("[ROBOT] Error al enviar:", error)
                self.conectado = False
                return False

    # ------------------------------------------------------------------
    # ÓRDENES QUE USA EL PROGRAMA
    # ------------------------------------------------------------------
    def mover(self, x_mm, y_mm, z_mm, velocidad, aceleracion):
        """Mueve la pinza en línea recta, desde donde está, la cantidad de
        milímetros indicada.  "CAP" = respecto a la base del robot,
        velocidad en mm/s, sin curvas entre movimientos."""
        return self.enviar(
            f'Move_Line("CAP",{x_mm},{y_mm},{z_mm},0,0,0,{velocidad},{aceleracion},0,false)')

    def detener(self):
        """Detiene el robot AL INSTANTE y borra las órdenes pendientes."""
        return self.enviar("StopAndClearBuffer(0)")

    def ir_a_home(self, angulos, velocidad_porcentaje, aceleracion):
        """Lleva el robot a la posición inicial usando los ángulos de sus
        6 articulaciones.  "JPP" = ángulos de articulaciones."""
        texto_angulos = ",".join(str(angulo) for angulo in angulos)
        return self.enviar(
            f'PTP("JPP",{texto_angulos},{velocidad_porcentaje},{aceleracion},0,false)')

    def mover_pinza(self, instruccion):
        """Abre o cierra la pinza (la instrucción viene de config.py)."""
        return self.enviar(instruccion)


class RobotSimulado(RobotOmron):
    """Hace lo mismo que RobotOmron pero SIN red: solo escribe en la
    Terminal el mensaje que le mandaría al robot. Sirve para practicar."""

    def conectar(self, intentos=1):
        self.conectado = True
        print("[SIMULACION] Sin robot: solo se mostrarán las órdenes")
        return True

    def enviar(self, instruccion):
        self.numero_de_orden += 1
        print("[SIMULACION]", armar_mensaje(self.numero_de_orden, instruccion).strip())
        return True

    def desconectar(self):
        self.conectado = False
