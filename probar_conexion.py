# ======================================================================
#  probar_conexion.py  -  PRUEBA DE CONEXIÓN CON EL ROBOT
#  Control por Gestos del Robot OMRON TM5S
#  UTH · Robótica Industrial · Equipo 3
#
#  ¿Para qué sirve este archivo?
#  Es lo PRIMERO que hay que ejecutar en el laboratorio, antes de usar
#  los gestos. Comprueba que la laptop se puede comunicar con el robot:
#
#    1. Se conecta a la IP de config.py, en el puerto 5890.
#    2. Le manda una orden que NO mueve el robot: StopAndClearBuffer(0)
#    3. Espera la respuesta del robot ("OK").
#
#  Si todo sale bien, ya se puede usar main.py con MODO_SIMULACION = False.
#  Antes de ejecutarlo: el proyecto en TMflow debe estar corriendo y
#  esperando en el bloque Listen Node.
# ======================================================================
import time

import config
from robot_tm import RobotOmron


def main():
    print("=" * 60)
    print(" PRUEBA DE CONEXIÓN CON EL ROBOT OMRON TM5S")
    print(f" IP: {config.IP_DEL_ROBOT}    Puerto: {config.PUERTO_DEL_ROBOT}")
    print("=" * 60)

    robot = RobotOmron(config.IP_DEL_ROBOT, config.PUERTO_DEL_ROBOT)
    if not robot.conectar():
        print("RESULTADO: NO se pudo conectar. Revisen los puntos de arriba.")
        return

    # Orden que no mueve nada: solo pide detener y vaciar la lista de órdenes
    robot.detener()

    # Esperamos hasta 3 segundos la respuesta del robot
    for _ in range(30):
        if robot.ultima_respuesta:
            break
        time.sleep(0.1)

    if robot.hubo_error:
        print("\nRESULTADO: hay conexión, pero el robot respondió con ERROR.")
        print("Revisen que el proyecto esté dentro del Listen Node.")
    elif robot.ultima_respuesta:
        print("\nRESULTADO: CONEXIÓN CORRECTA. El robot respondió:", robot.ultima_respuesta)
        print("Ya pueden usar main.py con MODO_SIMULACION = False.")
    else:
        print("\nRESULTADO: hay conexión pero el robot no respondió.")
        print("Revisen que el proyecto en TMflow esté en el Listen Node.")

    # Cerramos sin enviar ScriptExit, para que el Listen Node siga esperando
    # y después se pueda conectar main.py
    robot.desconectar(salir_del_listen_node=False)


if __name__ == "__main__":
    main()
