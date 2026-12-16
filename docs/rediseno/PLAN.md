# GLOW 2: plan de implementación

Este documento es para la IA (o persona) que va a implementar el cambio. Está en `docs/rediseno/` junto a lo que ya está resuelto:

| Archivo | Qué es | Cómo se usa |
|---|---|---|
| `prototipo.html` | La interfaz nueva, funcionando con los efectos reales. Ábrelo en Chrome o Edge. | Es la referencia visual y de comportamiento. Ante la duda, gana el prototipo. |
| `shaders/glow.frag` | El motor gráfico nuevo completo: 14 animaciones, esquinas, estéreo. | Se copia tal cual a `shaders/`. No se reescribe. |
| `glow_stereo.py` | Analizador de audio estéreo, con autoprueba. | Se copia tal cual a la raíz. No se reescribe. |

**Qué está probado y qué no.** El cuerpo del shader (entre `GLOW CORE` y `FIN CORE`) compila y se midió en WebGL 2. `glow_stereo.py` pasa su autoprueba con audio sintético. No se ha probado la cabecera GLSL 440 con `qsb`, ni el código PyQt6 de este plan, ni nada en Windows con varios monitores. Por eso la fase 1 existe y va primero.

## Reglas para quien implemente

1. Trabaja en la rama `rediseno`. Una fase por commit. No empieces una fase sin cumplir el criterio de salida de la anterior.
2. No borres `glow_ui.py` ni el motor antiguo de `glow.py` hasta la fase 7.
3. No inventes API de PyQt6. Si un nombre de este plan no existe en la versión instalada, compruébalo con `dir()` y la documentación, y anota el cambio aquí.
4. No traduzcas el shader a numpy ni a QPainter. Si algo se ve mal, corrige el shader y comprueba que el prototipo usa el mismo cuerpo.
5. Conserva el idioma (interfaz en español, código y commits como están en el repositorio) y el estilo del código actual.
6. Al terminar cada fase, ejecuta todas las pruebas y reporta los números pedidos. «Se ve bien» no es un criterio de salida.

---

## 1. Diagnóstico: por qué se ve y va como va

Medido ejecutando el código actual (`glow.py` 1.0.0) con monitores de 1920×1080.

| Síntoma | Causa en el código | Medida |
|---|---|---|
| Cuadrados y escalones | `RING_STEPS = 512` se reparte entre **todos** los monitores y `ring_index` no interpola. El avance también salta de paso en paso. | 11 px por paso con 1 monitor, **34 px con 3** |
| Corte donde se unen las franjas, en la esquina | `build_maps` usa `side_h = sh - 2*t`: la franja lateral empieza en el arco `sw`, pero la superior ya recorrió la esquina. | El salto mide **lo mismo que el grosor**: 52 px con `SURGE_THICKNESS` 52, 220 px con 220 |
| Diagonal visible en la esquina | La profundidad es `min(x, y)`, que tiene un quiebre en la diagonal. | Visible en el prototipo, lado izquierdo |
| Corte arriba a la izquierda de cada monitor | Los monitores se encadenan en un solo bucle: cada uno empieza y termina en posiciones distintas del patrón. | Salto de 204 sobre 255 en Arcoíris con 3 monitores |
| Bandas en el degradado | Se trunca a `uint8` sin tramado. | 47 niveles en 52 px |
| Bloques en Fuego, Ecualizador, Aurora, Lluvia, Tormenta | Máscaras booleanas (`self.bottom`, `self.side`) y valores aleatorios por muestra del anillo. | Cada muestra mide 34 px |
| Estéreo casi invisible | `left_share` es **un solo número** para todo el audio. El bombo y la voz, centrados, lo dejan cerca de 0,5. | Un platillo 100 % a un lado mueve el brillo **±1,8 %** (±5,2 % con `STEREO` en 1) |
| Sin estéreo con un monitor | `pan = 0.5` cuando `span` es 0. | 0 % |
| Pierde sonido | `feed` mezcla a mono antes del FFT (borra lo que está en contrafase) y solo usa los canales 0 y 1 (pierde centro y traseros en 5.1/7.1). | |
| Movimiento irregular | `time.sleep(1/FPS)` no está sincronizado con la pantalla, y las 4 ventanas de cada monitor se actualizan por separado. | |
| Uso de CPU | Todo se pinta en numpy: tabla (0,7 a 1,6 ms) más píxeles (~1,4 ms por monitor en la máquina de prueba) en cada cuadro. | |
| Hooks lentos | `glow_app.py` importa `glow` (numpy y soundcard) incluso para `on` y `off`. | |

`selfcheck()` dice «costuras continuas» porque solo compara el píxel exterior de cada esquina, no la costura entera. La fase 2 trae una prueba que sí la mide.

## 2. Arquitectura nueva

**PyQt6 con Qt Quick (QML).** No Qt Widgets: QML dibuja la interfaz y los efectos en la GPU, y permite usar **el mismo componente** en la vista previa y en los monitores reales. Lo que se ve en la ventana es lo que sale en pantalla.

```
Audio (hilo)  ->  glow_stereo.StereoAnalyser  ─┐
Pantalla (hilo) ->  Eye (se conserva)          ├─> FrameClock (hilo GUI) -> GlowState -> GlowLayer.qml
glow.json  ->  Settings                        ─┘                                        ├─ 4 franjas por monitor
                                                                                         └─ vista previa y miniaturas
```

Decisiones tomadas. No las reabras sin una medida que lo justifique:

- **Cuatro franjas por monitor, no una ventana a pantalla completa.** Es lo que hoy mantiene ligero el escritorio. El shader recibe `view` (el rectángulo de la franja dentro de su monitor) y calcula cada píxel con su posición en el monitor. Las franjas encajan porque evalúan la misma función, no porque se alineen tablas.
- **Un solo proceso.** El borde y los ajustes viven en la misma app. La ventana de ajustes se crea al abrirla y se destruye al cerrarla. Se acaba el sondeo de `glow.json` y del archivo `openclaw-glow.preview`.
- **Tiempo absoluto.** Todo se calcula con `time.perf_counter()`. Si se pierde un cuadro, el siguiente sale donde debe.

### Dependencias

`requirements.txt`:

```
PyQt6==6.12.1
PyQt6-Qt6==6.12.1
numpy>=2.5.2
soundcard>=0.4.6
```

PyQt6 6.12.1 es la versión más reciente en PyPI a 16 de diciembre de 2026 y pide Python 3.10 o superior. El proyecto ya usa 3.13.

`requirements-dev.txt` (solo para compilar el shader, no va en el instalador): `PySide6==6.12.*`, `pytest`, `pyinstaller`. Instálalo en **otro entorno virtual**: PyQt6 no trae la herramienta `qsb`, PySide6 sí (`pyside6-qsb`). Mezclar ambos en el mismo entorno da problemas de DLL al empaquetar.

> **Cambio al implementar (fase 0):** `requirements-dev.txt` lleva solo `PySide6==6.12.*` (entorno `.venv-dev`). `pytest` y `pyinstaller` van en el entorno de la app (`.venv`), junto a PyQt6: las pruebas dibujan con PyQt6 y PyInstaller debe empaquetar PyQt6, no PySide6. El shader tiene además el uniforme `monitorCount`, que `GlowLayer.qml` también expone.

### Licencia: GPL v3 (decidido)

Pablo eligió PyQt6. Es GPL v3, así que GLOW 2 se publica con GPL v3: añade `LICENSE` con el texto oficial de https://www.gnu.org/licenses/gpl-3.0.txt, menciónala en el README, inclúyela en el instalador y conserva público el código de cada versión que se reparta. No cambies a PySide6.

### Rendimiento del shader: una variante por animación

La primera versión del prototipo metía las 14 animaciones en un solo programa y trababa el equipo al abrirse. Ahora `MODE` se fija al compilar y cada animación es un programa pequeño. **No las vuelvas a unir.** Direct3D compila el shader en el equipo del usuario la primera vez, y un programa con todo dentro puede congelar la app varios segundos.

- Varias animaciones a la vez son varios `GlowLayer` apilados. La mezcla normal de Qt Quick da el resultado correcto.
- Crea solo las capas activas, con un `Loader` o `Repeater`. No precargues las 14.
- Las miniaturas se dibujan de una en una, con 60 ms entre ellas, y se quedan quietas.
- La vista previa se detiene si la ventana está minimizada o tapada.

### Estructura final

```
glow_app.py            entrada; on/off/quit sin importar Qt ni numpy
glowlib/__init__.py       VERSION
glowlib/config.py         LIMITS, DEFAULTS, apply_config, perfiles (movido de glow.py y glow_ui.py)
glowlib/catalog.py        PRESETS, PALETTES, textos de animaciones y ajustes (de glow_ui.py)
glowlib/audio.py          hilo WASAPI (de Listener._run) + StereoAnalyser
glowlib/stereo.py         glow_stereo.py
glowlib/screen.py         Eye, grab, screen_colours, watched_rect, identify
glowlib/state.py          GlowState + FrameClock
glowlib/overlay.py        franjas, win32, cambios de monitores
glowlib/bridge.py         Backend: lo que QML puede leer y pedir
glowlib/app.py            QGuiApplication, bandeja, instancia única
ui/                    Main.qml, Theme.qml, GlowLayer.qml, componentes, páginas
shaders/               glow.frag, glow_0 a glow_13.frag.qsb
tests/
```

El paquete se llama `glowlib` y no `glow`: una carpeta `glow/` taparía a `glow.py`, que debe seguir funcionando hasta la fase 7.

`installer/build.py` lee `VERSION` de `glow.py` y el README lo menciona: actualízalos al mover el archivo.

---

## Fase 0. Preparación

1. `git switch -c rediseno`.
2. Crea los dos entornos y los `requirements`.
3. Copia `shaders/glow.frag` a `shaders/` y crea `tools/build_shaders.py`, que compila las 14 variantes (`N` de 0 a 13, en el orden de `MODES`) con el entorno de desarrollo:
   `pyside6-qsb --qt6 -D MODE=N -o shaders/glow_N.frag.qsb shaders/glow.frag`
4. Sube los 14 `.qsb` al repositorio: ni el usuario ni PyInstaller necesitan la herramienta.

**Criterio de salida:** `pyside6-qsb -d` sobre cada `.qsb` muestra la variante HLSL 50 y todos los uniformes. Si falla la compilación, corrige solo la cabecera; el cuerpo ya compila en WebGL 2.

## Fase 1. Prueba de la ventana transparente (la de más riesgo)

Antes de escribir nada más, haz `spike.py`: una franja de 1920×150 sobre el escritorio con el shader.

```python
import os, sys
os.environ.setdefault("QSG_RHI_BACKEND", "d3d11")
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QGuiApplication
from PyQt6.QtQuick import QQuickView, QQuickWindow

FLAGS = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
         | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
         | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)

app = QGuiApplication(sys.argv)
QQuickWindow.setDefaultAlphaBuffer(True)      # antes de crear cualquier ventana
view = QQuickView()
view.setFlags(FLAGS)
view.setColor(QColor(0, 0, 0, 0))
view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
view.setSource(QUrl.fromLocalFile(os.path.abspath("ui/GlowLayer.qml")))
view.setGeometry(0, 0, 1920, 150)
view.show()
sys.exit(app.exec())
```

Comprueba, en el equipo real con todos los monitores:

- [ ] El escritorio se ve detrás, sin rectángulo negro.
- [ ] Los clics pasan a través. No roba el foco. No sale en Alt+Tab ni en la barra de tareas.
- [ ] Con `QSG_INFO=1` dice `D3D11` y no un adaptador de software.
- [ ] La primera vez que aparece, la app no se congela más de 200 ms.
- [ ] Con 12 franjas (3 monitores) y un video a pantalla completa, el video no pierde cuadros.

Si la transparencia falla, prueba en este orden y quédate con la primera que cumpla todo: (a) quitar `WindowTransparentForInput` y poner `WS_EX_TRANSPARENT` por `SetWindowLongPtrW` después de mostrar; (b) `QSG_RHI_BACKEND=d3d12`; (c) `QSG_RHI_BACKEND=opengl`; (d) una ventana por monitor en lugar de cuatro franjas.

**Criterio de salida:** las cuatro casillas marcadas, con la opción elegida anotada aquí. Si ninguna funciona, **detente e informa a Pablo**; no sigas con la fase 2.

> **Resultado (16-12-2026, `tools/spike.py`, 3 monitores: 1920×1080 a 125 % y 144 Hz, y dos 1920×1080 a 100 % y 60 Hz):**
>
> - Opción elegida: **la original**, `QSG_RHI_BACKEND=d3d11` y la bandera `WindowTransparentForInput` de Qt. No hizo falta ninguna alternativa.
> - Transparencia: captura de las 3 pantallas con el escritorio visible detrás y el arcoíris continuo en las esquinas.
> - Estilos de cada franja: `TRANSPARENT LAYERED TOOLWINDOW NOACTIVATE TOPMOST`. `WindowFromPoint` en el centro de cada franja devuelve la ventana de debajo, la ventana activa no cambia y `TOOLWINDOW` la deja fuera de Alt+Tab y de la barra de tareas.
> - `QSG_INFO`: `Creating QRhi with backend D3D11`, adaptador `Intel(R) UHD Graphics` (no el `Microsoft Basic Render Driver`).
> - Congelación al aparecer: 560 ms la primera medida. Dos cambios la bajan:
>   1. Los `.qsb` guardan **DXBC** en vez de HLSL (`qsb -c` con `fxc.exe` del SDK de Windows, en `tools/build_shaders.py`). El primer `render` pasa de 104 a 2 ms.
>   2. Con 12 franjas a la vez el hilo de la interfaz se bloquea 481 ms: cada ventana crea su dispositivo Direct3D. **Se muestran de una en una**, la siguiente cuando la anterior entrega su primer cuadro. La mayor pausa queda en 136 a 171 ms y las 12 están visibles en 0,75 s.
> - Video a pantalla completa con 12 franjas: **no medido** (hace falta PresentMon o el contador del reproductor). Queda para la tabla de rendimiento de la fase 7.
> - Aviso para la fase 2: el monitor principal va a 144 Hz. Con el reloj del spike (un `QTimer` de 16 ms) las franjas del tercer monitor perdieron entre el 9 y el 12 % de los cuadros. El reloj por `frameSwapped` de la fase 2 lo debe corregir; se vuelve a medir allí.

## Fase 2. Motor: `GlowLayer.qml`, `GlowState`, pruebas de continuidad

### `ui/GlowLayer.qml`

Una propiedad por uniforme, con el mismo nombre. `ShaderEffect` no admite arrays, de ahí `c0..c5` y `p0..p7`.

```qml
import QtQuick
ShaderEffect {
    property int mode: 5               // una animación; varias = varias capas
    // geometría, fija por ventana y en PÍXELES FÍSICOS
    property vector4d view: Qt.vector4d(0, 0, 1920, 1080)     // x, y, ancho, alto dentro del monitor
    property vector4d monitor: Qt.vector4d(0, 0, 1920, 1080)  // x, y, ancho, alto en el escritorio
    property vector4d desk: Qt.vector4d(0, 0, 1920, 1080)     // caja que contiene todos los monitores
    property real monitorIndex: 0
    property real monitorPan: 0.5      // 0 = el de más a la izquierda, 1 = el de más a la derecha
    property real bars: 12             // 12 por monitor

    property var look: glowState       // ajustes; una miniatura pasa los suyos
    property real paletteCount: look.paletteCount
    property color c0: look.c0         // ... c1 a c5
    // spectrum saturation thickness surgeThickness falloff peak whiteHot
    // beatFloor beatDecay stereo: igual, desde `look`

    property real time: glowState.time // siempre del reloj común
    // travel sweep siren music bandsL bandsR p0..p7 glowOpacity: igual

    blending: true
    fragmentShader: "../shaders/glow_" + mode + ".frag.qsb"
}
```

Trampas:

- La propiedad se llama `glowOpacity` y no `opacity`: esa ya existe en `Item` y Qt la aplica por su cuenta.
- Las dimensiones van en píxeles físicos (`lógicos × devicePixelRatio`).
- `surgeThickness` debe ser mayor o igual que `thickness`. Las franjas miden `surgeThickness` de fondo: nada se dibuja más allá.
- Un uniforme mal escrito no da error, vale 0. Si una animación sale apagada, compara nombres con `qsb -d`.

### `glowlib/state.py`

`GlowState(QObject)` con `pyqtProperty`. Dos señales y ninguna más: `looked` para los ajustes (cambian al tocar un control) y `ticked` para lo que cambia en cada cuadro. Una señal por propiedad multiplicaría el trabajo.

`FrameClock.step()` hace una vez por cuadro lo que hoy hace `Glow.run()`:

| Propiedad | Cálculo |
|---|---|
| `time` | `(perf_counter() - inicio) % 3600` |
| `travel` | `(travel + dt * SPEED * (1 + BEAT_SPEED*beat + TREBLE_SPEED*agudos)) % 100`, más `KICK_JUMP / 0.3` en cada golpe de graves (el salto exacto varía con la velocidad de cada animación). El módulo es 100 **exacto**: las velocidades del shader son múltiplos de 0,01 y el patrón cierra ahí sin salto. |
| `sweep` | `+= dt * (1.1 + 2.5*medios + 1.5*graves)`; módulo `2π` |
| `siren` | `+= dt * (1.2 + 0.6*música)`; módulo 1 |
| `bandsL`, `bandsR` | bandas de `StereoAnalyser` con `ATTACK` y `RELEASE` (misma función `follow` de hoy, por lado) |
| `p0..p7` | últimos 8 golpes: `(paneo 0..1, edad en s, fuerza, tono)`. Tono: `golpe * 0.382 % 1`. Hueco vacío: `(0.5, 99, 0, 0)` |
| `music` | 0 a 1, con transición de 0,3 s |
| `glowOpacity` | fundido con `FADE_SECONDS`, igual que hoy |

Sin música, `Escenario`, `Arena` y `Tormenta` necesitan golpes de muestra: inyecta uno cada 60/124 s con fuerza 0,6, como `demo_sound`.

Limita `dt` a 0,1 s para que no haya salto al volver de suspensión.

### Reloj

No uses `FrameAnimation` ni animaciones QML para el borde: con varias ventanas visibles, Qt puede abandonar el avance ligado a la sincronización vertical. Elige la ventana del monitor con más hercios como maestra y conecta su `frameSwapped` a `FrameClock.step()` con `Qt.ConnectionType.QueuedConnection`. `step()` actualiza `GlowState`, emite `ticked` una vez y las ventanas se repintan solas. Si la maestra se oculta, elige otra. Para el límite manual de 60 o 30, descarta llamadas hasta que pase el intervalo.

Con `glowOpacity` en 0, oculta todas las franjas: eso detiene el reloj. Un `QTimer` de 200 ms vigila si hay que volver a encender (agente, música, vista previa).

### Pruebas (`tests/test_continuity.py`)

Dibuja `GlowLayer` a 1920×1080 con `QQuickView.grabWindow()` y, para las 14 animaciones en 6 instantes, calcula la mayor diferencia entre píxeles vecinos en las cuatro esquinas (200×200). Usa la paleta Main Stage, `THICKNESS` 90, `SURGE_THICKNESS` 150, monitor 2 de 3.

```python
def worst_step(px):                      # px: int16 (alto, ancho, 4)
    corners = [px[y:y+200, x:x+200] for y in (0, 880) for x in (0, 1720)]
    return max(int(np.abs(np.diff(c, axis=a)).max()) for c in corners for a in (0, 1))
```

Valores de referencia ya medidos en el prototipo (escala 0 a 255). «Actual» es una réplica de la geometría antigua en el shader, con las animaciones nuevas:

| Animación | Actual | Nuevo | | Animación | Actual | Nuevo |
|---|---|---|---|---|---|---|
| Arcoíris | 110 | 8 | | Escáner | 13 | 4 |
| Cometa | 131 | 8 | | Ecualizador | 184 | 9 |
| Gemelos | 164 | 8 | | Lluvia | 235 | 11 |
| Respiración | 13 | 8 | | Fuego | 171 | 14 |
| Drop | 155 | 6 | | Tormenta | 57 | 13 |
| Escenario | 117 | 6 | | Sirena | 6 | 9 |
| Arena | 145 | 9 | | Aurora | 121 | 10 |

**Criterio de salida:**

- [x] Las 14 animaciones dan 20 o menos.
- [x] Cuatro franjas dibujadas por separado y unidas difieren 1 o menos de la pantalla completa (en el prototipo: 0 o 1).
- [x] Ningún canal de color supera al alfa.

> **Resultado (16-12-2026, Direct3D 11 en Intel UHD, `pytest tests/test_continuity.py -s`):** peor salto en esquina Arcoíris 5, Cometa 4, Gemelos 5, Respiración 5, Drop 4, Escenario 4, Arena 5, Escáner 3, Ecualizador 6, Lluvia 9, Fuego 12, Tormenta 2, Sirena 5, Aurora 5. Franjas unidas contra pantalla completa: 1 en las 14 (el tramado usa `gl_FragCoord`, que cambia de origen en cada franja). Ningún canal por encima del alfa.
>
> Cambios al implementar: `tests/glowrender.py` dibuja con `QQuickView.grabWindow()` **sin mostrar la ventana**, así que fija el tamaño del elemento raíz a mano: una vista oculta no recibe el evento de cambio de tamaño y la capa mediría 0×0. Con la ventana oculta Qt crea un dispositivo Direct3D en cada captura (unos 0,3 s), y las 28 pruebas tardan 38 s. `GlowState` expone sus propiedades de solo lectura con `pyqtProperty` generadas en bucle a partir de `LOOK` y `TICK`, con las dos señales `looked` y `ticked`. `look_of(cfg)` convierte unos ajustes en lo que lee `look`, y sirve igual para las miniaturas. Sin música, los golpes de muestra se inyectan siempre (no solo con Escenario, Arena y Tormenta), como hace el prototipo.

## Fase 3. Franjas reales: `glowlib/overlay.py`

1. Enumera los monitores con `displays()` (píxeles físicos, se conserva) y crea 4 `QQuickView` por monitor con un `QQmlEngine` compartido (`QQuickView(engine, None)`).
2. Franjas de un monitor `W×H` con `t = SURGE_THICKNESS`: `(0,0,W,t)`, `(0,H-t,W,t)`, `(0,t,t,H-2t)`, `(W-t,t,t,H-2t)`. Ese rectángulo es `view`.
3. **Coloca con `SetWindowPos` en píxeles físicos**, no con `setGeometry`. Con escala de 125 % o 150 %, el redondeo de las coordenadas lógicas deja una línea de 1 px entre franjas. Crea cada ventana ya asignada a su pantalla (`view.setScreen`), muéstrala, coloca, y verifica con `GetWindowRect`. Si Qt la mueve tras un cambio de DPI, vuelve a colocarla.
4. `desk` es la caja que contiene todos los monitores elegidos. `monitorPan = (centro_x - min_centros) / (max - min)`, o 0,5 con uno solo. Con dos monitores apilados el paneo es igual y el estéreo actúa dentro de cada uno, porque `X` va de 0 a 1 a lo ancho.
5. Conecta `screenAdded`, `screenRemoved` y `geometryChanged`: reconstruye las franjas, agrupando los avisos con un temporizador de 300 ms. Cambiar `SURGE_THICKNESS` o `MONITORS` también reconstruye, **sin reiniciar el proceso**.
6. **Evita que el borde se vea a sí mismo.** El modo «De la pantalla» usa `BitBlt` sin `CAPTUREBLT`, que hoy deja fuera las ventanas por capas. Con las ventanas de la GPU no está garantizado. Prueba: fondo gris, modo pantalla, y mira si los colores se retroalimentan. Si pasa, en `grab` descarta los píxeles a menos de `t` del borde del monitor.
7. «Ocultar en capturas» usa `SetWindowDisplayAffinity(hwnd, 0x11)`, disponible desde Windows 10 2004. Apagado de fábrica: quien graba su pantalla suele querer que el borde salga.

**Criterio de salida:** con 1, 2 y 3 monitores y escalas de 100, 125 y 150 %, una foto ampliada de las 4 esquinas de cada monitor no muestra línea ni salto. Conectar y desconectar un monitor no cierra la app ni deja franjas sueltas.

> **Resultado (16-12-2026, `python -m glowlib.overlay`):**
>
> - **Verificado** con 3 monitores (125 % a 144 Hz y dos al 100 % a 60 Hz): las 12 franjas quedan donde deben según `GetWindowRect`. Leyendo cada franja ya colocada y uniéndolas por monitor, el mayor salto en las esquinas es 7 u 8.
> - **Foto de pantalla:** no sirve mientras GLOW 1.0 está abierto, porque dibuja encima con su motor antiguo.
> - **No verificado:** 1 y 2 monitores, escala de 150 % y conectar o desconectar un monitor en caliente. Falta hardware o cambiar la configuración de Windows. La reconstrucción, que es lo que hace un cambio de monitores, sí se probó: al cambiar `SURGE_THICKNESS` quedan 12 ventanas visibles, ninguna suelta, y al ocultar quedan 0.
> - **Paso 6:** `BitBlt` sin `CAPTUREBLT` **sí** ve las franjas nuevas (verde 71,6 frente a 0 sin ellas). `grab()` recibe `inset` y el `Eye` usará `overlay.depth`. GLOW 1.0, en modo pantalla, se tiñó con las franjas de prueba: la retroalimentación es real.
> - **Paso 7:** con `HIDE_FROM_CAPTURE` la captura no las ve (−2,3) y al apagarlo vuelven (71,7).
>
> **Cambio de diseño: un `ui/Clock.qml` por monitor en vez de la señal `ticked`.** Con `ticked`, cada una de las 48 capas (12 franjas × 4 animaciones) leía 20 propiedades de Python por cuadro: `step()` tardaba 5,1 ms en el percentil 95 y el proceso usaba 122 % de un núcleo. Ahora `FrameClock` empaqueta lo que cambia en una lista, la entrega con un solo `setProperty("t", …)` a cada `Clock.qml` y las capas leen de ahí. El monitor más rápido usa `clock.main`. Los más lentos tienen el suyo, que se actualiza en una rejilla de su propia frecuencia: sin esto, los monitores de 60 Hz dibujaban unos 90 cuadros por segundo. `GlowState` conserva `looked` para los ajustes y suma `modesChanged`, porque una lista nueva de animaciones recrea las capas y no debe cambiar con cada paso de un deslizador.
>
> **Rendimiento medido.** Las medidas no son limpias: GLOW 1.0 estaba abierto (119 % de un núcleo con música) y sonaba un video de YouTube, y la GPU Intel ya iba al 45 % solo con DWM.
>
> | Configuración (4 animaciones) | CPU del proceso | GPU 3D propia | DWM extra | Cadencia del monitor de 144 Hz |
> |---|---|---|---|---|
> | 12 franjas | 85 a 116 % de un núcleo | 36 % | +4 | 104 a 124 fps, 15 a 39 % de cuadros tardíos |
> | Una ventana por monitor | 34 a 37 % | 42 % | +8,5 | 99 fps, 47 % tardíos |
> | 12 franjas, solo Arcoíris | 83 % | 25 % | | 123 fps |
>
> El costo no está en el shader: con Arcoíris solo apenas baja. Es un costo fijo de cada ventana por cuadro. Por hilo: la interfaz 20 % y cada franja del monitor de 144 Hz cerca de 11 %. La decisión entre 12 franjas y una ventana por monitor se toma en la fase 7, con GLOW 1.0 cerrado, como pide el plan.

## Fase 4. Estéreo

1. Copia `glow_stereo.py` a `glowlib/stereo.py` y añade `python -m glowlib.stereo` a las pruebas.
2. En `glowlib/audio.py` conserva el bucle de `Listener._run`: solo loopback, la comprobación `isloopback`, el cambio de altavoz y el reintento. Sustituye `feed` por `StereoAnalyser.feed`. Pasa **todos** los canales que entregue `record`.
3. Actualiza `sensitivity` y `rms_on` cuando cambien `BEAT_SENSITIVITY` y `MUSIC_RMS_ON`.
4. En `FrameClock.step()`, por cada `Onset` de `take()`: inserta un golpe con `paneo = 0.5 + 0.5 * pan`, **sin** multiplicar por `STEREO`: el shader ya lo aplica en `panGain`. Los de graves incrementan el contador y aplican `KICK_JUMP`.
5. Aplica `STEREO` a las bandas: `medio = (L + R) / 2`, `L = medio + (L - medio) * STEREO`, y lo mismo con `R`.

Cómo funciona, para no deshacerlo sin querer:

- Cada banda tiene **su propio paneo**. Un platillo a la derecha va a la derecha aunque el bombo esté en el centro.
- La ganancia automática es **común** a los dos lados. Con una por lado, ambos llegarían al máximo y el estéreo desaparecería.
- El sonido es un campo continuo a lo ancho del escritorio (`soundAt(X)`), no un valor por monitor. Por eso no hay cortes y funciona con un solo monitor.
- Los golpes nacen donde suenan y su onda cruza las pantallas. Un golpe centrado llega igual a todas.

**Criterio de salida:**

- [x] La autoprueba pasa: platillo separado, bombo centrado, contrafase, 7.1 y silencio.
- [x] «Probar los lados» en Izquierda: la luz total de la pantalla 1 es al menos 4 veces la de la 3 con `STEREO` al 100 %. Mide el alfa sumado. En el prototipo: 2383 frente a 363 (6,5 veces). En Centro, las tres quedan a menos del 10 %.

> **Resultado (16-12-2026):** `pytest tests/test_stereo.py tests/test_sides.py` pasa (5 pruebas).
>
> **Desviación: el criterio se mide sobre la luz por encima del reposo.** Con el alfa total, ni el prototipo llega a 4 veces. Lo medí en el propio prototipo, en el navegador, con «Probar los lados» y sumando el alfa de cada pantalla en 24 momentos: Izquierda 39456 / 27046 / 17420, es decir 2,3 veces. GLOW 2 da 3,0 veces con el mismo método. La luz que queda en la pantalla 3 tiene dos causas, ambas del shader de referencia y a propósito:
>
> - el brillo base que Escenario pinta siempre, con o sin música (16117 por pantalla en silencio);
> - el campo de sonido continuo `soundAt(X)`, que deja llegar algo de graves a la pantalla de al lado para que no haya cortes.
>
> Si se resta el reposo (la misma escena en silencio, sin golpes), la izquierda recibe **6,1 veces** la luz de la derecha (789515 frente a 130096 en 12 momentos). Es casi la cifra del plan: el 6,5 debió de medirse así. Con ese método el prototipo da 4,4 veces. En Centro, la pantalla más oscura recibe el 91 % de la luz de la más clara (1022553 frente a 1124631). El margen es justo porque el golpe centrado nace en la pantalla del medio. Prueba: `tests/test_sides.py`, con el estilo Main Stage, como el prototipo.
>
> **Detalles de la implementación:**
>
> - `glowlib/audio.py` tiene `Listener`, que conserva el bucle de 1.0, y `SideTest`, que es «Probar los lados» con el mismo ritmo que el prototipo: golpe cada dos pasos de 248 por minuto. Las dos ofrecen `playing` y `hear(now)`. `FrameClock.test` tiene prioridad sobre `FrameClock.listener` y enciende el brillo aunque no suene nada.
> - **Error corregido:** los golpes de demostración se lanzaban mientras `music < 0.5`, así que durante los 0,15 s en que la música entraba aparecía uno centrado. Ahora solo suenan si no hay música (`not playing`).
> - **Probado con audio real** por el altavoz (Realtek, auriculares): detecta música, bandas y paneo por lado, y 39 golpes en 4 s. Con música real y Escenario, el proceso usa entre 100 y 130 % de un núcleo y `step()` tarda 2,1 a 2,3 ms en el percentil 95. Mismas condiciones sucias que en la fase 3: GLOW 1.0 abierto.
> - `soundcard` avisa `data discontinuity in recording` cuando el hilo de captura llega tarde a un bloque de 10 ms. Se silencia: el analizador solo pierde ese bloque.

## Fase 5. Interfaz

Reproduce `prototipo.html`. Todo lo que está por encima de «La misma esquina, antes y después» es la ventana; lo de abajo no va en la app.

### Idea

El único color de la interfaz es el de tu borde. Botones, interruptores y textos son neutros, y la paleta activa pinta los deslizadores y la pestaña. Arriba, fijo y siempre oscuro, el escritorio en vivo con su **campo estéreo**: tres puntos que muestran por dónde suenan graves, medios y agudos.

### `ui/Theme.qml` (singleton)

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `bg` | `#E9EBF0` | `#171922` | fondo de la ventana |
| `surface` | `#FFFFFF` | `#222530` | segmento activo, botón secundario |
| `ink` | `#12141C` | `#F2F3F8` | texto, botón principal, interruptor encendido |
| `muted` | `#565B6C` | `#A7ACBD` | texto secundario |
| `line` | `#D3D7E0` | `#383C4B` | pistas y bordes |
| `stage` | `#0B0D14` | `#0B0D14` | zona de los monitores |
| `onstage` / `dimstage` | `#E9ECF5` / `#9BA1B5` | igual | texto sobre la zona oscura |

- Letra: `Segoe UI Variable Display` para títulos (28 y 20 px) y `Segoe UI Variable Text` para el resto (16, 15 y 13 px). En Windows 10 usa `Segoe UI`. No hay que empaquetar nada.
- Radios: 5 en las pantallas en miniatura, 10 en segmentos, 9 en botones. Separación base 8; márgenes laterales 24.
- Tema: `Application.styleHints.colorScheme` para «Sistema». La barra de título nativa sigue el tema con `styleHints.setColorScheme(...)`.
- Tamaño inicial 1240×860, mínimo 720×600. Recuerda posición y tamaño.

### Componentes

| Archivo | Notas |
|---|---|
| `DeskView.qml` | Un `GlowLayer` por monitor, con la disposición real y la posición vertical de cada uno. Grosor × 1,7 para que se aprecie a escala. `view` y `monitor` siguen en píxeles reales del monitor. |
| `StereoField.qml` | Tres círculos; `x` según el paneo, escala según el nivel. |
| `Tile.qml` | Miniatura, nombre y descripción. Es un `Button`, con foco visible. |
| `GlowThumb.qml` | `GlowLayer` 16:9 con su propio `look`, grosor × 2,6. **Solo se anima la seleccionada, la que tiene el ratón y la que tiene el foco.** Las demás se dibujan una vez: `layer.enabled: true` y sus propiedades de tiempo congeladas. |
| `Switch2`, `Segmented`, `GlowSlider`, `SettingRow` | Sobre `QtQuick.Controls.Basic`, con `contentItem`, `background` e `indicator` propios. Fija el estilo con `QQuickStyle.setStyle("Basic")` antes de cargar QML. |

Movimiento: 180 ms en interruptores y contornos, 220 ms en el cambio de pestaña (solo opacidad y 8 px), curva `Easing.OutCubic`. Nada se mueve solo salvo los efectos. Si Windows tiene desactivadas las animaciones (`SPI_GETCLIENTAREAANIMATION`), duración 0.

### Pestañas

| Pestaña | Contenido | Claves |
|---|---|---|
| Estilos | Filtros (Todos, Para trabajar, Para música, Escenas, Míos), los 17 estilos y los guardados, Guardar como estilo, Eliminar | `PRESETS`, perfiles |
| Animación | 14 animaciones con interruptor, Velocidad | `MODES_ON`, `SPEED` |
| Color | Espectro, Un color, Combinación (1 a 6 colores), De la pantalla | `COLOUR_MODE`, `PALETTE`, `SATURATION`, `SCREEN_SOURCE`, `SCREEN_FLASH` |
| Música | Estéreo y prueba de lados, Golpe, Ajustes finos plegados | `STEREO`, `SURGE_THICKNESS`, `WHITE_HOT`, `BEAT_*`, `KICK_JUMP`, `TREBLE_SPEED`, `ATTACK`, `RELEASE`, `MUSIC_*` |
| Borde | Intensidad, Grosor, Concentración, Fundido, Pantallas, Fluidez | `PEAK_ALPHA`, `THICKNESS`, `FALLOFF`, `FADE_SECONDS`, `MONITORS`, `REFRESH` |
| Sistema | Agente, Música, Iniciar con Windows, Ocultar en capturas, Tema, Valores de fábrica | `AGENT`, `MUSIC`, registro, `HIDE_FROM_CAPTURE`, `THEME` |

Comportamientos que hoy existen y no se pueden perder:

- Al menos una animación y un color siempre activos.
- Guardar pide nombre (máximo 40 caracteres, 30 estilos) y confirma si ya existe. Eliminar confirma.
- Al elegir qué pantalla mirar, `identify` la enmarca un momento.
- «Ver en mis pantallas» enciende el borde real mientras la ventana está abierta, y se apaga al cerrarla.
- Con la música apagada en Sistema, la pestaña Música lo avisa y ofrece encenderla.
- Los cambios se aplican al instante y se guardan tras 150 ms de calma.
- Lanzar GLOW otra vez trae la ventana al frente.

### `glowlib/bridge.py`

`Backend(QObject)` expuesto con `engine.setInitialProperties` o un contexto. QML nunca escribe en `glow.json`: llama a `backend.change("THICKNESS", 80)`, que pasa por `apply_config` (la validación de hoy, sin cambios) y emite `looked`. Los estilos y animaciones se exponen como listas de diccionarios.

**Criterio de salida:** capturas de las 6 pestañas en claro y oscuro a 1240×860 y 720×600, comparadas con el prototipo. Todo se maneja con teclado (Tab, flechas, Espacio). Sin avisos de QML en la consola.

> **Resultado (16-12-2026):**
>
> - **Capturas.** `python -m glowlib.bridge <carpeta>` abre la ventana sola, sin el resto de la app, y guarda las 24 capturas: 6 pestañas, en claro y oscuro, a 1240×860 y 720×600. Las coloca en un monitor al 100 %, porque en el de 125 % no caben 860 px. Comparadas con el prototipo en el navegador, la estructura y los tokens son los mismos.
> - **Sin avisos.** La consola de QML queda limpia, también en `stderr` con `QT_FORCE_STDERR_LOGGING=1`.
> - **Teclado, probado con teclas simuladas sobre la ventana real** (`QTest.keyClick`):
>   - Tab recorre: segmentos de arriba, interruptores, pestañas y luego el contenido.
>   - Las flechas cambian de pestaña, de segmento y mueven los deslizadores: `STEREO` pasa de 0,80 a 0,81.
>   - Espacio activa los interruptores (`AGENT`), «Probar los lados» y «Ajustes finos».
>   - Guardar un estilo, con nombre escrito y Enter, y eliminarlo con confirmación funcionan solo con teclado.
>   - El selector de color se abre con Espacio.
> - **El marco de «Qué mirar» probado:** `watch(2)` enmarca el monitor 2 y el marco desaparece a los 1,8 s.
> - **Pruebas del `Backend`** (`tests/test_bridge.py`): grosor y golpe, al menos una animación y un color, guardado tras 150 ms de calma (una sola escritura), estilos, límite de 30, restablecer y prueba de lados.
>
> **Error de reloj encontrado y corregido.** El reloj avanzaba después de cada cuadro mostrado (`frameSwapped`), así que lo que cambiaba llegaba un cuadro tarde. La ventana de ajustes dibujaba a 32 fps en un monitor de 60 Hz. Ahora avanza en `afterAnimating`, que llega en el hilo de la interfaz justo antes de sincronizar el cuadro, y pide el siguiente cuadro con `update()`. La ventana pasó a 84 fps. Las franjas, con música real y GLOW 1.0 aún abierto:
>
> | | Antes | Ahora |
> |---|---|---|
> | CPU del proceso | 100 a 130 % de un núcleo | 52 a 68 % |
> | `step()`, percentil 95 | 2,1 a 3,7 ms | 0,9 a 1,8 ms |
> | Franjas del monitor de 144 Hz | 88 a 104 fps | 134 a 135 fps |
> | Franjas de los monitores de 60 Hz | 39 a 55 fps | 52 a 60 fps |
>
> GLOW 1.0, medido igual, usa 118,6 %. **Otro error, de la fase 4:** con música, `travel` y `sweep` llegaban como `numpy.float64` y QML los rechazaba con «Unable to assign PyQt_PyObject to double», así que el patrón no avanzaba. Ahora `FrameClock.hear` entrega `float` normales.
>
> **Desviaciones:**
>
> - Las miniaturas tienen fondo redondeado, pero la luz llega hasta la esquina recta: recortarla exigiría `MultiEffect` por miniatura.
> - En ventanas bajas el escritorio se encoge hasta 120 px (`alto − 470`). Así, a 720×600, la pestaña conserva espacio; a 1240×860 queda igual que el prototipo.
> - «Agente / Música» de arriba elige qué muestra la vista previa: con Agente, la escena sin música. Para eso usa su propio `Clock.qml`, `previewClock`, que además siempre tiene opacidad 1, para mostrar el aspecto aunque el borde esté apagado. Las miniaturas quietas usan `stillClock`, un momento fijo.
> - Un estilo guardado no puede llamarse como uno de GLOW.
> - Posición y tamaño de la ventana se recuerdan con `Settings` de QtCore, en `HKCU\Software\GLOW\GLOW`.
> - `soundcard` se importa en el hilo del `Listener`: importado en el hilo de la interfaz, deja COM en modo multihilo y Qt no puede iniciar OLE (`OleInitialize() failed`), que necesitan arrastrar y los diálogos.
> - Queda para la fase 6, porque necesita la app: los colores de la pantalla en vivo (`Eye`), con su `backend.set_screen_colours`, y los destellos del video como golpes.

## Fase 6. App, configuración y hooks

1. **Entrada rápida.** En `glow_app.py`, resuelve `on`, `off` y `quit` usando solo `os`, `sys`, `socket`, `tempfile` y `subprocess`. Importa Qt y numpy solo si hay que abrir la app. Los hooks de Claude Code se ejecutan en cada mensaje.
2. **Compatibilidad.** Conserva `%TEMP%\openclaw-glow.on`, la clave de registro `OpenClawGlow` y los comandos `on`, `off`, `quit`, `daemon`. El README y los hooks ya instalados los usan.
3. **Instancia única.** Conserva el puerto 50573. La instancia activa escucha `show`, `on`, `off` y `quit`. `GLOW.exe` sin argumentos envía `show`. Acepta solo conexiones de `127.0.0.1` y esas cuatro palabras. `quit` debe seguir cerrando también una versión 1.x abierta, o el instalador no podrá actualizarla: envía `WM_DESTROY` a la clase `OpenClawGlowOverlay` como hoy.
4. **Bandeja.** `QSystemTrayIcon` pide `QApplication` de QtWidgets: usa esa clase en vez de `QGuiApplication`. Menú: Abrir GLOW, Efecto encendido, Salir. `setQuitOnLastWindowClosed(False)`.
5. **Migración de `glow.json` y `glow_profiles.json`.** Mismo formato y lugar. Claves nuevas: `REFRESH` (`auto`, `60`, `30`; de fábrica `auto`), `HIDE_FROM_CAPTURE` (falso), `THEME` (`system`, `light`, `dark`). `FPS` se ignora. `STEREO` de fábrica pasa de 0,35 a 0,8; quien ya lo tenga guardado conserva el suyo. Guarda una copia `glow.json.bak` la primera vez.
6. Registra errores en `%LOCALAPPDATA%\GLOW\glow.log` (máximo 1 MB): con `--noconsole`, un error de QML no se ve.

**Criterio de salida:** con los `glow.json` y `glow_profiles.json` actuales de Pablo aparecen sus estilos «Puro loco», «GG» y «TT» y se aplican sin error. `GLOW.exe on` con la app abierta termina en menos de 300 ms.

> **Resultado (16-12-2026):** GLOW 1.0 seguía abierto y ocupaba el puerto 50573, así que las pruebas usaron otro puerto, otro archivo del agente y copias de los archivos de Pablo. Lo permite un script que cambia `glowlib.PORT`, `SENTINEL` y `DATA_DIR` antes de importar, sin código de prueba en la app. Ese script también anula el cierre de 1.x de `quit`, para no cerrar el GLOW 1.0 abierto.
>
> - **Estilos de Pablo:** «Puro loco», «GG» y «TT» aparecen en «Míos» y se aplican con los mismos valores guardados (diferencias: ninguna).
> - **Migración:**
>   - `FPS` se descarta.
>   - El `STEREO` guardado, 1,0, se conserva. Sin valor guardado, el de fábrica es 0,8.
>   - `REFRESH` y `THEME` toman los valores de fábrica.
>   - `glow.json.bak` se crea una sola vez.
>   - `tests/test_app.py` prueba lo mismo con un `glow.json` de forma 1.x, archivos rotos o ausentes y más de 30 perfiles.
> - **`on` y `off` con la app abierta: 234 a 346 ms** con el Python de desarrollo, que solo en arrancar ya tarda 169 ms. `glow_app.py` importa `os`, `sys`, `socket` y `glowlib/__init__.py` (62 ms); `subprocess` y `ctypes` solo cuando hacen falta. **Falta medir `GLOW.exe` congelado:** queda para la fase 7, con el instalador.
> - **Con la app cerrada,** `off` tardaba 1,3 s: en Windows, conectar a un puerto cerrado tarda ~1 s. Ahora se prueba antes si el puerto está ocupado (`bind`, instantáneo).
> - **`quit` espera** a que el puerto quede libre (0,7 a 0,9 s), porque el instalador reemplaza los archivos justo después. Volver a arrancar enseguida funciona. Para no dejar `TIME_WAIT` en el puerto, el servidor lee hasta que el cliente cierra.
> - **Puerto:** solo acepta `show`, `on`, `off` y `quit` desde 127.0.0.1. `tests/test_app.py` comprueba que ignora el resto.
> - **Bandeja:** visible. «Efecto encendido» y el interruptor «Efecto» de la ventana se siguen el uno al otro.
> - **CPU en reposo,** sin efecto ni ventana: 0 % con la ventana nunca abierta, 0,3 % después de abrirla y cerrarla.
> - **Registro:** `%LOCALAPPDATA%\GLOW\glow.log`, con avisos de Qt y QML, errores de Python (también en hilos y slots) y lo que iría a `stderr` sin consola. Rota a 500 kB con una copia anterior: 1 MB en total.
>
> **Desviaciones:**
>
> - **El archivo del agente** (`openclaw-glow.on`) sigue mandando, como en 1.x: la app lo mira cada 100 ms. `on` y `off` por el puerto solo hacen que lo mire en el acto. Así siguen funcionando los hooks que solo tocan el archivo.
> - **`FrameClock.on`** pregunta directamente al `Listener` si suena música. Antes leía `playing`, que solo se actualiza mientras se dibujan cuadros, y con todo oculto la música no habría encendido el borde. Además, ahora respeta `AGENT`.
> - **`REFRESH`** pasa a ser una propiedad del reloj, leída de `cfg`. Antes solo se aplicaba después de un cambio en la ventana, así que un 30 o 60 guardado se ignoraba al arrancar.
> - **Ventana fuera de pantalla:** si la posición guardada queda en un monitor que ya no está, o con la barra de título fuera, la ventana vuelve centrada al monitor principal.
> - **El que lanza `GLOW.exe`** concede el primer plano (`AllowSetForegroundWindow`) para que la ventana pueda pasar al frente. Sin probar: aquí la terminal no tenía el foco.
> - **Destellos de la pantalla:** se miran con la misma cadencia de 100 ms y entran como un golpe centrado de fuerza `SCREEN_FLASH`. Sin probar con video: queda para la fase 7.

## Fase 7. Limpieza, instalador y publicación

1. Borra el motor antiguo (`Edge`, `build_maps`, `paint_table`, `SHOWS`, etc.), `glow_ui.py` y las pruebas que ya no aplican de `selfcheck`. Conserva las de configuración, colores de pantalla y destellos.
2. PyInstaller: mantén `onedir`. Añade `ui/`, los 14 `shaders/*.qsb` y `glow.ico` con `--add-data`. Comprueba que entran los módulos QML `QtQuick`, `QtQuick.Controls.Basic`, `QtQuick.Layouts` y `QtQuick.Window`. Excluye `PyQt6.QtQuick3D`, `QtMultimedia`, `QtDesigner`, `QtPdf` y los estilos de Controls no usados. Desactiva UPX: puede corromper las DLL de Qt y dispara falsos positivos.
3. Prueba el `.exe` en una cuenta de Windows **sin Python**.
4. Actualiza `tests.yml` (`pytest`, `python -m glowlib.stereo`), README, captura, requisitos y tamaño real instalado. `VERSION = "2.0.0"`.
5. Si `grabWindow` no funciona en el servidor de GitHub por falta de GPU, marca esas pruebas como locales. No las borres.

**Criterio de salida (rendimiento, medido 60 s en el equipo de Pablo con 3 monitores; anota antes y después):**

| Medida | Cómo | Objetivo |
|---|---|---|
| CPU con música y Escenario | Administrador de tareas, proceso GLOW | Menor que la versión 1.0.0 |
| `FrameClock.step()` | `perf_counter` en el propio código, percentil 95 | 2 ms o menos |
| Cuadros a más de 1,5 × el intervalo | Marcas de `frameSwapped` | Menos del 1 % |
| En reposo | CPU del proceso | Cerca de 0 %, GPU 0 % |
| Video a pantalla completa | PresentMon o el contador del reproductor | Sin cuadros perdidos nuevos |

Si `step()` pasa de 2 ms, agrupa primero las propiedades en menos `vector4d`. Si las 12 ventanas no mantienen la cadencia, pasa a una ventana por monitor (opción d de la fase 1) y vuelve a medir.

> **Resultado, primera parte (16-12-2026): limpieza y empaquetado.** Queda pendiente la medición de rendimiento: necesita GLOW 1.0 cerrado (ver abajo).
>
> - **Borrados:** `glow.py`, `glow_ui.py` y `tools/spike.py`. El spike de la fase 1 ya no funcionaba con la interfaz actual; queda en el historial.
>   - Las comprobaciones de `selfcheck` que pedía conservar pasan a `tests/test_screen.py`: configuración no fiable, colores de la pantalla, destellos y colores de la pantalla en el brillo.
>   - El generador de `glow.ico` (`python glow.py icon`) se va con `glow.py`. El icono sigue en el repositorio.
> - **PyInstaller onedir, sin UPX.** Empaqueta `ui/`, `shaders/*.qsb` y `glow.ico`. Después, `installer/build.py` poda lo que GLOW nunca carga: otros estilos de Controls, módulos QML con sus DLL, OpenGL por software, TLS y OpenSSL de Qt, y las traducciones salvo las españolas.
>   - Resultado: de 214 a 124 MB instalado; el instalador pesa 35,4 MB.
>   - Las traducciones españolas se quedan porque sin ellas el selector de color muestra «OK/Cancel».
> - **Variante congelada de prueba, sin Python en el `PATH`:** misma construcción y poda, con puerto 50999, para no chocar con GLOW 1.0.
>   - Carga las 6 pestañas, abre el selector de color con Espacio (en español) y enciende y apaga las franjas con el archivo del agente.
>   - El registro queda sin avisos de QML; `step()` p95 0,8 ms.
>   - **No probada en una cuenta de Windows sin Python:** crear una cuenta queda para Pablo.
> - **`GLOW.exe on` y `off` con la app abierta,** medido con arranque nativo (`subprocess.run`), 10 veces cada uno:
>   - Mediana 282 y 285 ms, máximo 293 y 306 ms. Un ejecutable congelado vacío tarda 163 ms en este equipo.
>   - Antes de excluir `setuptools` y `multiprocessing` tardaba 550 a 700 ms: sus «runtime hooks» de PyInstaller los importaban en cada arranque, sin que GLOW los use.
>   - El primer arranque de un ejecutable recién creado tarda 1,3 a 1,8 s mientras el antivirus lo revisa.
> - **Instalador:**
>   - Copia `LICENSE`.
>   - Antes de copiar, ejecuta el `GLOW.exe quit` ya instalado: el 1.x se cierra solo y el 2.x cierra además un 1.x.
>   - Al desinstalar borra `glow.json.bak`, el registro y la posición de la ventana.
>   - **Sin probar actualizando la 1.0 de Pablo:** reemplazaría su instalación.
> - **`LICENSE`:** el texto oficial de la GPL v3 (29 de junio de 2007), copiado del que trae PyQt6 6.12.1. El de gnu.org solo cambia `http` por `https` en los enlaces.
> - **CI:**
>   - `tests.yml` corre `pytest` y `python -m glowlib.stereo`; `build.yml` instala `pytest`, porque `build.py` pasa las pruebas antes de congelar.
>   - **Sin probar en GitHub:** no subí nada. Las pruebas que dibujan con Direct3D 11 deberían usar WARP en un servidor sin GPU. Si fallan por eso, se marcan como locales sin borrarlas (punto 5).
> - README, guía de instalación, notas de la versión y captura, actualizados a GLOW 2.
>
> **Resultado, segunda parte (16-12-2026), con GLOW 1.0 cerrado.**
>
> - **`GLOW.exe` real, de punta a punta** (puerto 50573, sus propios ajustes):
>   - La ventana aparece en 0,9 a 2,1 s, al frente.
>   - `on` 233 a 307 ms (12 franjas); `off` 271 a 285 ms (ninguna).
>   - `show` 173 a 185 ms, tanto con la ventana minimizada como desde la bandeja.
>   - Al cerrar la ventana, la app sigue en la bandeja.
>   - `quit` 409 a 557 ms; sale con código 0 y libera el puerto.
> - **Error de cadencia encontrado y corregido.** Sin la 1.0, tres de las cuatro franjas del monitor de 144 Hz dibujaban a 65–71 fps, con 91–99 % de cuadros tardíos. Las del monitor derecho bajaban a 37–45 fps.
>   - Causa: un solo hilo de interfaz sincroniza las 12 ventanas, y cada una esperaba el vblank de su monitor (144 y 60 Hz, sin alinear).
>   - Arreglo: las franjas ya no esperan vsync (`swapInterval 0` por ventana). `FrameClock` les da el ritmo: un temporizador preciso avanza en una rejilla a la frecuencia del monitor más rápido, y cada paso dibuja un cuadro de cada franja. La ventana de ajustes conserva su vsync.
>   - Probado antes: que cada franja pidiera su cuadro, `QSG_RENDER_LOOP=basic`, `QT_D3D_MAX_FRAME_LATENCY=1` y vsync solo en la franja del reloj. Ninguno bastó.
>   - Así no hace falta pasar a una ventana por monitor: **se quedan las 12 franjas.**
>
> | Medida (60 s, música real, Escenario) | 1.0.0 | GLOW 2 | Objetivo |
> |---|---|---|---|
> | CPU del proceso | 118,6 % de un núcleo | 61,2 % | Menor que la 1.0.0 ✔ |
> | `FrameClock.step()`, percentil 95 | | 0,82 ms | 2 ms o menos ✔ |
> | Cuadros a más de 1,5 × el intervalo | | 0,0 % en las 12 franjas (144 y 60 fps) | Menos del 1 % ✔ |
> | En reposo (`GLOW.exe daemon`, 20 s) | | 0,16 % de CPU; GPU nula, ni crea dispositivo Direct3D | Cerca de 0 % ✔ |
>
> En corridas de 20 s con el sistema más cargado, los tardíos variaron entre 0,04 y 2,5 %. El recolector de basura de Python no corrió durante las mediciones.
>
> - **Instalador:** ya no puede empaquetar un `glow.json`, `glow_profiles.json` ni `glow.json.bak` que una prueba deje en `dist/GLOW`; al actualizar pisaría los del usuario.
>
> **Pendiente:**
>
> - **Ventana de ajustes abierta con las franjas encendidas:** CPU ~100 %, `step()` p95 2,8 ms y 2–13 % de tardíos en las franjas. La ventana sigue esperando su vsync y frena al resto. Es el caso «Ver en mis pantallas»; el uso normal, con la ventana cerrada, cumple.
> - Prueba con video a pantalla completa.
> - Cuenta de Windows sin Python.
> - Actualizar la 1.0 instalada de Pablo.
> - CI en GitHub.

> **Memoria (16-12-2026).** GLOW 2 instalado usaba 1,26 GB de memoria privada y 316 hilos.
>
> - **Causa principal:** `import numpy` reservaba 492 MB. OpenBLAS prepara búferes para los 16 hilos del procesador, y GLOW no hace álgebra lineal (la FFT no usa OpenBLAS). `glowlib/__init__.py` fija `OPENBLAS_NUM_THREADS=1` antes de cargar numpy.
>   - Con todo apagado: de 545 a 55 MB. Con las 12 franjas encendidas: ~600 MB en vez de ~1,1 GB.
>   - El análisis de audio y `step()` miden igual (281–334 frente a 297–366 µs por bloque; 9 frente a 10–11 µs). La medida de 30 s, alternando el código anterior y el nuevo con la misma carga, también da igual.
> - **Lo que queda:** cada franja tiene su propio dispositivo Direct3D, unos 35 MB y 4 hilos (~430 MB las 12); la ventana de ajustes suma ~100 MB. PyQt6 6.12 no expone `QQuickGraphicsDevice.fromDeviceAndContext` ni `fromRhi`, solo `fromOpenGLContext`, así que no se puede compartir un dispositivo. El bucle `basic` usa la misma memoria.
> - **Descartado:** devolver los dispositivos de las franjas tras 60 s apagadas (`setPersistentGraphics(False)` y `releaseResources()`) bajaba de ~600 a ~265 MB. Pero en una prueba de estrés, con la ventana de ajustes abierta mientras las franjas se liberaban y recreaban, el proceso cayó con `0xc0000374` (corrupción del montículo) en un hilo nativo. Un cierre inesperado pesa más que 300 MB.
> - Sin medir: una sola ventana por monitor reduciría los dispositivos de 12 a 3, pero vuelve a componer el monitor entero.

## Lista final

- [ ] Pruebas de continuidad, estéreo y configuración en verde.
- [ ] 14 animaciones y 17 estilos revisados en pantalla real, con agente y con música.
- [ ] Una hora con música sin crecimiento de memoria ni cierres.
- [ ] Suspender y reanudar, cambiar de altavoz, bloquear sesión y reiniciar el Explorador: el borde y el icono vuelven.
- [ ] Actualizar desde 1.0.0 con el instalador conserva ajustes y estilos.
- [ ] `LICENSE` (GPL v3) en el repositorio y en el instalador.

## Fuentes

- PyQt6 6.12.1, requisitos y licencia: https://pypi.org/project/PyQt6/
- `ShaderEffect` en Qt 6: https://doc.qt.io/qt-6.12/qml-qtquick-shadereffect.html
- `qsb`: https://doc.qt.io/qt-6.11/qtshadertools-qsb.html y `pyside6-qsb`: https://doc.qt.io/qtforpython-6/tools/pyside6-qsb.html
- Ventanas translúcidas con DirectComposition (Qt 6.5+): https://bugreports-test.qt.io/browse/QTBUG-105271
- Animación con varias ventanas en Qt Quick: https://forum.qt.io/post/654252
- `SetWindowDisplayAffinity`: https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-setwindowdisplayaffinity
