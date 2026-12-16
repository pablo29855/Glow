# GLOW

### Borde luminoso animado para tus pantallas en Windows

[![Descargar](https://img.shields.io/github/v/release/pablo29855/Glow?label=descargar&style=for-the-badge)](https://github.com/pablo29855/Glow/releases/latest)
[![Tests](https://img.shields.io/github/actions/workflow/status/pablo29855/Glow/tests.yml?label=tests&style=for-the-badge)](https://github.com/pablo29855/Glow/actions/workflows/tests.yml)

GLOW dibuja un brillo de colores en los bordes de tus monitores, al estilo de Siri. Se enciende mientras un agente de IA trabaja o cuando suena música en el PC, y late al ritmo de lo que escuchas.

![Ventana de ajustes de GLOW](docs/screenshots/settings.png)

---

## Descargar

El instalador trae todo lo necesario. No hace falta instalar Python.

| Sistema | Archivo | Instalación |
|---|---|---|
| **Windows 10/11** (64 bits) | [GLOW-Setup.exe](https://github.com/pablo29855/Glow/releases/latest/download/GLOW-Setup.exe) | [Guía de instalación](docs/instalacion.md) |

El instalador no está firmado, así que Windows muestra un aviso la primera vez. La [guía de instalación](docs/instalacion.md) explica cómo continuar, cómo actualizar y cómo resolver los problemas más comunes.

---

## Qué hace

- **Brillo sin cortes.** Cuatro franjas finas abrazan los bordes de cada monitor y se funden con el escritorio. Las esquinas y los monitores vecinos se unen sin saltos de color.
- **Ligero.** La tarjeta gráfica dibuja el brillo (Direct3D 11) y solo en las franjas del borde, nunca la pantalla entera. Con todo apagado, GLOW no consume nada.
- **Al ritmo de la música.** Analiza solo el audio que sale del PC, nunca el micrófono. Cada golpe sale por el lado de donde suena: los monitores de la izquierda siguen el canal izquierdo y los de la derecha, el derecho.
- **14 animaciones.** Arcoíris, cometa, gemelos, respiración, drop, escenario, arena, escáner, ecualizador, lluvia, fuego, tormenta, sirena y aurora.
- **17 estilos listos.** Siri, Neón, Aurora, Fuego, Minimal, Fiesta, Festival en vivo, Main Stage y más, como punto de partida. Guarda los tuyos con un nombre.
- **Colores de la pantalla.** Toma los colores de lo que estás viendo y destella con los flashes del video.
- **Mientras el agente trabaja.** Se enciende desde que envías un mensaje a Claude hasta que responde (ver [Agentes de IA](#agentes-de-ia)).
- **Fuera de tus capturas.** Opcional: el borde no sale en capturas ni grabaciones de pantalla.
- **Icono en la bandeja.** Abre los ajustes, apaga el efecto o cierra GLOW desde ahí. Opcional: inicio con Windows.

---

## Ajustes

Abre **GLOW** desde el menú Inicio o el icono de la bandeja. Los cambios se aplican al momento y se guardan solos.

Arriba, una vista previa con tus monitores muestra el borde tal como se verá, con el agente o con música. **Ver en mis pantallas** lo enciende en los monitores reales mientras ajustas.

| Pestaña | Qué contiene |
|---|---|
| **Estilos** | Estilos listos y los tuyos, con vista previa animada. |
| **Animación** | Qué animaciones se usan y a qué velocidad. |
| **Color** | Los colores de cada animación, uno solo, una combinación o los colores de la pantalla. |
| **Música** | Separación estéreo, prueba de los lados y reacción a los golpes. |
| **Borde** | Intensidad, grosor, concentración y fundido. |
| **Sistema** | Cuándo se enciende, inicio con Windows, ocultar en capturas, tema y valores de fábrica. |

Todo se maneja también con el teclado: Tab, flechas y Espacio.

### Agentes de IA

GLOW se controla desde la línea de comandos:

```bat
GLOW.exe on      :: enciende el brillo (arranca GLOW si hace falta)
GLOW.exe off     :: lo apaga
GLOW.exe quit    :: cierra GLOW
```

Para que brille mientras Claude Code trabaja, añade estos hooks a `%USERPROFILE%\.claude\settings.json`:

```json
{
  "hooks": {
    "UserPromptSubmit": [{ "hooks": [{ "type": "command", "command": "\"%LOCALAPPDATA%\\Programs\\GLOW\\GLOW.exe\" on" }] }],
    "Stop": [{ "hooks": [{ "type": "command", "command": "\"%LOCALAPPDATA%\\Programs\\GLOW\\GLOW.exe\" off" }] }]
  }
}
```

---

## Ejecutar desde el código

Necesitas Python 3.13 o superior en Windows.

```bash
git clone https://github.com/pablo29855/Glow.git
cd Glow
pip install -r requirements.txt
pythonw glow_app.py
```

Pruebas (sin pantalla real ni audio):

```bash
pip install pytest
python -m pytest tests
python -m glowlib.stereo
```

Otras herramientas:

| Comando | Para qué |
|---|---|
| `python -m glowlib.bridge [carpeta]` | Solo la ventana de ajustes, con valores de fábrica. Con una carpeta, guarda capturas de las 6 pestañas en claro y oscuro. |
| `python -m glowlib.overlay [segundos]` | Solo el borde en los monitores reales, con medidas de colocación, cadencia y CPU. |
| `python tools/build_shaders.py` | Recompila `shaders/glow.frag` (necesita `requirements-dev.txt`). |

### Construir el instalador

```bash
pip install pyinstaller pytest
python installer/build.py
```

Pasa las pruebas, congela la app con PyInstaller en `dist/GLOW/` y, si está instalado [Inno Setup 6](https://jrsoftware.org/isinfo.php), crea `dist/GLOW-Setup.exe`. La versión se lee de `VERSION` en `glowlib/__init__.py`.

**Publicar una versión:** sube un tag `vX.Y.Z` (por ejemplo `git tag v2.0.0 && git push origin v2.0.0`). La GitHub Action [Build installer](.github/workflows/build.yml) construye el instalador y lo publica en Releases con las notas de `.github/release-notes.md`.

### Estructura

| Archivo | Contenido |
|---|---|
| `glow_app.py` | Punto de entrada de `GLOW.exe`; `on`, `off` y `quit` sin cargar Qt |
| `glowlib/app.py` | La app: bandeja, instancia única, archivo del agente, registro de errores |
| `glowlib/overlay.py` | Las franjas del borde en cada monitor |
| `glowlib/state.py` | Reloj de cuadros y valores que lee el shader |
| `glowlib/bridge.py` | Lo que la ventana de ajustes puede leer y pedir |
| `glowlib/audio.py`, `glowlib/stereo.py` | Captura del audio del PC y análisis estéreo |
| `glowlib/screen.py` | Monitores y colores de la pantalla |
| `glowlib/config.py`, `glowlib/catalog.py` | Ajustes, límites, migración; estilos, paletas y textos |
| `ui/` | Ventana de ajustes y franjas en QML |
| `shaders/` | El shader del brillo y sus 14 variantes compiladas |
| `installer/` | Construcción del instalador |
| `docs/` | Guía de instalación, capturas y el plan del rediseño |

GLOW guarda sus ajustes en `glow.json` y tus estilos en `glow_profiles.json`, junto a `GLOW.exe`. Los de la versión 1 se cargan tal cual, y la primera vez se guarda una copia en `glow.json.bak`. Los errores quedan en `%LOCALAPPDATA%\GLOW\glow.log`.

---

## Requisitos

| | |
|---|---|
| **Sistema** | Windows 10/11 de 64 bits |
| **Gráficos** | Cualquier tarjeta con Direct3D 11 |
| **Audio** | Opcional, para reaccionar a la música |
| **Espacio** | Unos 130 MB instalado |

*Ocultar en capturas* necesita Windows 10 versión 2004 o posterior.

---

## Licencia

GLOW es software libre con licencia [GPL v3](LICENSE), la misma de PyQt6, sobre la que está hecho.

---

## Autor

**[Pablo Romero](https://github.com/pablo29855)**
