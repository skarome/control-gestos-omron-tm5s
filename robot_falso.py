# ======================================================================
#  robot_falso.py  -  ROBOT DE MENTIRA PARA PRUEBAS
#  Control por Gestos del Robot OMRON TM5S
#  UTH · Robótica Industrial · Equipo 3
#
#  ¿Para qué sirve este archivo?
#  Imita al Listen Node del robot TM5S en la misma computadora.
#  Así se puede probar que los mensajes por red están bien armados
#  SIN tener el robot. Escucha en el puerto 5890, revisa cada mensaje
#  y responde "OK" como lo haría el robot.
#
#  Cómo usarlo:
#    1) Ejecutar este archivo (o doble clic en probar_red.bat).
#    2) En config.py poner:  MODO_SIMULACION = False
#                            IP_DEL_ROBOT = "127.0.0.1"
#    3) Ejecutar main.py
# ======================================================================
import socket

from robot_tm import calcular_checksum

PUERTO = 5890     # el mismo puerto que usa el robot real


def revisar_mensaje(mensaje):
    """Revisa que el mensaje tenga el formato correcto:
         $TMSCT,largo,número,instrucción,*checksum
    Devuelve (número, instrucción) si está bien, o (None, motivo) si está mal."""
    if not mensaje.startswith("$TMSCT,") or "*" not in mensaje:
        return None, "formato incorrecto"

    cuerpo, checksum_recibido = mensaje[1:].rsplit("*", 1)
    if calcular_checksum(cuerpo) != checksum_recibido.upper():
        return None, "checksum incorrecto"

    _, largo, resto = cuerpo.split(",", 2)
    datos = resto[:-1]                         # quitar la coma final
    if len(datos.encode("utf-8")) != int(largo):
        return None, "largo incorrecto"

    numero, instruccion = datos.split(",", 1)
    return numero, instruccion


def main():
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    servidor.bind(("0.0.0.0", PUERTO))
    servidor.listen(1)
    print(f"Robot falso esperando conexión en el puerto {PUERTO}...")

    # Atiende conexiones una tras otra (se puede abrir y cerrar main.py varias veces)
    while True:
        conexion, direccion = servidor.accept()
        print("Conectado:", direccion)
        pendiente = ""
        with conexion:
            while True:
                datos = conexion.recv(1024)
                if not datos:
                    break
                pendiente += datos.decode("utf-8")
                while "\r\n" in pendiente:
                    mensaje, pendiente = pendiente.split("\r\n", 1)
                    numero, instruccion = revisar_mensaje(mensaje)
                    if numero is None:
                        print("  ERROR:", instruccion, "->", mensaje)
                        continue
                    print(f"  Orden {numero}: {instruccion}")
                    respuesta = f"TMSCT,{len(numero) + 3},{numero},OK,"
                    conexion.sendall(f"${respuesta}*{calcular_checksum(respuesta)}\r\n".encode())
        print("El programa se desconectó. Esperando otra conexión... (Ctrl+C para salir)")


if __name__ == "__main__":
    main()
