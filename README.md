# Control por Gestos del Robot OMRON TM5S
**UTH · Robótica Industrial · Equipo 3**
Enrique Midence · Yudith Rodríguez · Carlos Padilla

Este programa usa la cámara de la computadora para reconocer gestos de la mano
y los convierte en órdenes para el robot OMRON TM5S.

La propuesta del proyecto está en [`docs/Propuesta_Control_por_Gestos_TM5S_Equipo3.pdf`](docs/Propuesta_Control_por_Gestos_TM5S_Equipo3.pdf).

**Descargar el proyecto:** botón verde *Code > Download ZIP*, descomprimir y hacer doble clic en `instalar.bat`.

---

## 1. Qué hay en la carpeta

| Archivo | Para qué sirve |
|---|---|
| `main.py` | El programa principal: abre la cámara, reconoce gestos y manda las órdenes |
| `gestos.py` | Decide qué gesto se está haciendo con los puntos de la mano |
| `robot_tm.py` | Arma los mensajes y se los manda al robot por la red |
| `config.py` | **Aquí se cambian los valores**: IP del robot, velocidad, pasos, pinza |
| `robot_falso.py` | Imita al robot para probar la red sin tener el robot |
| `probar_conexion.py` | **Primer paso en el laboratorio:** comprueba que la laptop se comunica con el robot real |
| `requirements.txt` | Lista de librerías que hay que instalar |

---

## 2. Instalación (una sola vez)

**Forma fácil (Windows):** doble clic en **`instalar.bat`**. Instala Python 3.12 si no está,
crea el entorno del proyecto, instala MediaPipe y OpenCV y descarga los modelos.
Después, para abrir el programa: doble clic en **`iniciar.bat`**.

**Con Visual Studio Code:** *Archivo > Abrir carpeta* y elegir esta carpeta. Ya viene
configurado para usar el Python del proyecto (`.venv`). Para ejecutar: pestaña
*Ejecutar y depurar* (Ctrl+Shift+D) y elegir **"Control por Gestos (main.py)"**, luego F5.
(Si VS Code lo pide, instalar la extensión **Python** de Microsoft.)

## 3. Etapas de prueba (de lo más seguro a lo real)

### Etapa 1: Practicar los gestos sin robot
En `config.py` dejar `MODO_SIMULACION = True` y ejecutar:
```
python main.py
```
Se abre la cámara. Arriba se ve el estado (**PAUSADO** en rojo o **ACTIVO** en verde),
el gesto reconocido y una barra que se llena mientras se sostiene el gesto.
En la ventana de comandos aparecen las órdenes que se mandarían al robot.

### Etapa 2: Probar la conexión de red con el robot falso
Abrir **dos** ventanas:
1. Doble clic en `probar_red.bat` (abre el robot falso)
2. En `config.py` poner `MODO_SIMULACION = False` y `IP_DEL_ROBOT = "127.0.0.1"`
3. Doble clic en `iniciar.bat`

El robot falso muestra cada orden que recibe y avisa si algún mensaje viene mal armado.

### Etapa 3: Robot real (o simulador de OMRON), siempre con supervisión
1. Conectar la laptop al robot con el cable de red.
2. Poner a la laptop una **IP fija de la misma red** que el robot
   (Windows: *Configuración > Red > Ethernet > Asignación de IP > Manual*).
   Ejemplo: robot `192.168.1.10`, laptop `192.168.1.20`, máscara `255.255.255.0`.
3. Preparar el proyecto en **TMflow** (sección 4) y darle Play: debe quedar esperando en el Listen Node.
4. En `config.py`: poner la IP del robot en `IP_DEL_ROBOT`.
5. **Probar la conexión:** ejecutar `probar_conexion.py` (en VS Code con ▶, o doble clic en `probar_conexion.bat`).
   No mueve el robot. Debe decir **CONEXIÓN CORRECTA**.
6. Revisar `ANGULOS_HOME` y la instrucción de la pinza (sección 7).
7. En `config.py`: `MODO_SIMULACION = False` y ejecutar `main.py`.
   Abajo a la izquierda de la ventana debe decir **ROBOT ... OK** en verde.

## 4. Proyecto en TMflow

Armar un proyecto sencillo con estos bloques:

```
START  →  Point "HOME" (posición segura)  →  Listen Node
```

- **Point HOME:** el robot va a una posición segura antes de empezar. El programa
  cuenta los movimientos a partir de ese punto, por eso es importante.
- **Listen Node:** deja al robot "escuchando" las órdenes de la computadora
  por el puerto **5890**.
- Al iniciar el proyecto, la IP del robot aparece en el *Notice Log*
  (también en *System > Network*).
- Revisar en *System > Network* que la laptop y el robot estén en la misma red
  (por ejemplo, robot `192.168.1.10` y laptop `192.168.1.20`).
- En las propiedades del **Listen Node**, revisar el tiempo de espera (*Connection Timeout*):
  si es muy corto, el nodo se cierra solo antes de conectarse. Para las pruebas conviene ponerlo alto o desactivarlo.

---

## 5. Gestos

| Gesto | Orden | Cómo funciona |
|---|---|---|
| ✋ Mano abierta | **Detener / pausar** | Funciona **al instante**, sin esperar |
| 👍 Pulgar arriba | Continuar | Activa el robot (al inicio y después de una pausa) |
| ✊ Puño cerrado | Cerrar pinza | Sostener 1 segundo |
| ✌️ Dos dedos en V | Abrir pinza | Sostener 1 segundo |
| 👉 Índice a la derecha / izquierda | Mover a la derecha / izquierda | Un paso de 20 mm; si se mantiene, repite cada segundo |
| 👆 Índice arriba / abajo | Subir / bajar | Igual que el anterior |
| 🙅 Brazos cruzados | Regresar a HOME | Sostener 1 segundo |
| 🤟 Tres dedos (extra) | Adelante | Se puede apagar con `USAR_GESTOS_EXTRA = False` |
| 🤙 Pulgar y meñique (extra) | Atrás | Igual que el anterior |

La propuesta incluía mover adelante y atrás pero no tenía gestos para eso,
así que agregamos esos dos como extra.

**Consejos para que reconozca mejor:** buena luz, fondo sin muchas cosas,
la mano a unos 50–80 cm de la cámara y con la palma mirando a la cámara.

---

## 6. Medidas de seguridad que ya trae el programa

- El robot **empieza en PAUSADO**: hay que hacer pulgar arriba para activarlo.
- **Mano abierta** detiene el robot al instante.
- Si la cámara **deja de ver la mano** por medio segundo, el robot se detiene.
- Cada gesto se debe **sostener 1 segundo** para evitar órdenes por accidente.
- Movimientos **cortos (20 mm) y lentos (50 mm/s)**.
- **Límite de 150 mm** desde HOME en cada eje: si se pasa, el programa no manda el movimiento.
- La tecla **ESPACIO** también detiene el robot, y al cerrar el programa (Q o la X) se manda la orden de parar.
- Si se **pierde la conexión** con el robot, todo pasa a PAUSADO y la ventana muestra *SIN CONEXION* en rojo.
- El programa **no se puede abrir dos veces** al mismo tiempo.
- ⚠️ **Nada de esto reemplaza el botón de paro de emergencia del robot.** Siempre debe haber
  alguien con la mano en él durante las pruebas con el robot real.

---

## 7. Qué hay que confirmar en el laboratorio

Estos valores dependen del robot de la universidad. Están en `config.py`:

1. **`IP_DEL_ROBOT`**: la IP del robot.
2. **`ANGULOS_HOME`**: los 6 ángulos de la posición segura. El valor
   `(0, 0, 90, 0, 90, 0)` es solo un ejemplo; se debe cambiar por el que usen en el laboratorio.
3. **`INSTRUCCION_CERRAR_PINZA` / `INSTRUCCION_ABRIR_PINZA`**: dependen de la pinza que tenga el robot.
   Preguntar al catedrático qué salida digital (DO) usa. Si no hay pinza: `HAY_PINZA = False`.
4. **`MOVIMIENTO_POR_DIRECCION`**: si el robot se mueve al lado contrario del gesto, cambiar el signo del valor.

---

## 8. Cómo funciona por dentro (para el informe)

1. **La cámara graba a la persona:** OpenCV toma cada imagen.
2. **El programa detecta la mano:** MediaPipe marca 21 puntos en la mano
   (y 33 en el cuerpo para los brazos cruzados).
3. **Se reconoce el gesto:** el programa mide si cada dedo está recto o doblado
   (con el ángulo de sus articulaciones) y hacia dónde apunta el índice.
4. **El gesto se convierte en orden:** el programa revisa las reglas de seguridad
   y decide qué instrucción mandar.
5. **El robot recibe la orden:** se manda por la red al Listen Node con este formato:
   ```
   $TMSCT,46,1,Move_Line("CAP",0,0,20,0,0,0,50,200,0,false),*35
   ```
   - `TMSCT` = tipo de mensaje (instrucción para el robot)
   - `46` = cantidad de caracteres del mensaje
   - `1` = número de orden
   - `Move_Line("CAP",...)` = moverse en línea recta 20 mm en Z, respecto a su posición actual
   - `*35` = checksum, un número de control para saber que el mensaje llegó completo

Instrucciones del robot que usa el programa:

| Orden | Instrucción |
|---|---|
| Mover | `Move_Line("CAP", x, y, z, 0, 0, 0, velocidad, aceleración, 0, false)` |
| Detener | `StopAndClearBuffer(0)` |
| HOME | `PTP("JPP", j1, j2, j3, j4, j5, j6, velocidad%, aceleración, 0, false)` |
| Pinza | `IO["EndModule"].DO[0]=1` (o la que se configure) |
| Terminar | `ScriptExit()` |

---

## 9. Problemas comunes

| Problema | Solución |
|---|---|
| "No se pudo abrir la cámara" | Cambiar `NUMERO_DE_CAMARA` a 1 o 2 en `config.py` |
| No conecta con el robot | Ejecutar `probar_conexion.py`; revisar que TMflow esté en el Listen Node, la IP del robot, la IP fija de la laptop y el cable |
| Dice *SIN CONEXION* en rojo | Se cortó la red o TMflow salió del Listen Node: cerrar el programa, volver a dar Play en TMflow y abrir de nuevo |
| "El programa YA está abierto" | Hay otra ventana del programa abierta: cerrarla con Q |
| La ventana es muy grande o muy pequeña | Cambiar `ANCHO_DE_VENTANA` en `config.py` (por ejemplo 640 o 800) |
| Error al descargar los modelos | Conectarse a internet la primera vez |
| Confunde gestos | Más luz, alejar la mano un poco o apagar los gestos extra |
| El robot se mueve al lado contrario | Cambiar el signo en `MOVIMIENTO_POR_DIRECCION` |
| El robot responde con `CPERR` o `ERROR` | La instrucción no es válida en ese robot; revisar la de la pinza o HOME |

**Referencia:** OMRON, *TM Expression Editor and Listen Node Reference Manual* (I848),
capítulo 8 (Listen Node) y capítulo 9 (instrucciones de movimiento).
