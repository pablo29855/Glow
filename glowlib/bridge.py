"""Backend: what the settings window (ui/Main.qml) reads and calls.

QML never writes settings itself: every change goes through config.apply_config, the
same validation as a hand-edited glow.json, and is saved after SAVE_MS of calm.
"""
import ctypes
import sys

from PyQt6.QtCore import QObject, Qt, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QGuiApplication

from . import RESOURCES, catalog, config
from .audio import SideTest
from .state import look_of, modes_of

SAVE_MS = 150
SONG = 2              # side test off: the music (or the sample beat) again
NAME_LIMIT = 40


def animations_on():
    """False when Windows has client-area animations off (accessibility setting)."""
    on = ctypes.c_bool(True)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)   # SPI_GETCLIENTAREAANIMATION
    return bool(on.value)


MAIN_QML = RESOURCES / "ui" / "Main.qml"


def apply_theme(theme):
    """The settings window's light or dark, native title bar included."""
    hints = QGuiApplication.styleHints()
    if theme == "system":
        hints.unsetColorScheme()
    else:
        hints.setColorScheme(Qt.ColorScheme.Dark if theme == "dark" else Qt.ColorScheme.Light)


def full(values):
    """A style's values over the defaults, as the app would run it."""
    return config.apply_config(config.defaults(), values)


class Backend(QObject):
    """The settings window's view of the app. One `changed` signal for the live values.

    app: the object that owns the glow; it gets `settings_changed(keys)` after every change
    and `live_changed(on)`; may be None. save: called with the config after SAVE_MS of calm.
    """

    changed = pyqtSignal()
    stylesChanged = pyqtSignal()
    screensChanged = pyqtSignal()

    def __init__(self, cfg, state, clock, app=None, save=None, profiles=None, store_profiles=None, parent=None):
        super().__init__(parent)
        self.cfg, self.state, self.clock, self.app = cfg, state, clock, app
        self._save, self._store = save, store_profiles
        self._profiles = dict(profiles or {})
        self._picked = ""
        self._live = False
        self._sim = True
        self._side = SONG
        self._screens = []
        self._styles = []
        self._screen_colours = None
        self._timer = QTimer(self, singleShot=True, interval=SAVE_MS, timeout=self.save_now)
        self._animate = animations_on()
        self._autostart = bool(app and app.autostart())
        self._build_styles()

    # ---------------------------------------------------------------- properties
    values = pyqtProperty("QVariantMap", fget=lambda self: dict(self.cfg), notify=changed)
    picked = pyqtProperty(str, fget=lambda self: self._picked, notify=changed)
    live = pyqtProperty(bool, fget=lambda self: self._live, notify=changed)
    sim = pyqtProperty(bool, fget=lambda self: self._sim, notify=changed)
    side = pyqtProperty(int, fget=lambda self: self._side, notify=changed)
    styles = pyqtProperty("QVariantList", fget=lambda self: self._styles, notify=stylesChanged)
    screens = pyqtProperty("QVariantList", fget=lambda self: self._screens, notify=screensChanged)
    animate = pyqtProperty(bool, fget=lambda self: self._animate, constant=True)
    autostart = pyqtProperty(bool, fget=lambda self: self._autostart, notify=changed)
    modeList = pyqtProperty("QVariantList", constant=True, fget=lambda self: [
        {"key": key, "index": i, "name": catalog.MODE_TEXT[key][0], "hint": catalog.MODE_TEXT[key][1]}
        for i, key in enumerate(catalog.MODES)])
    palettes = pyqtProperty("QVariantList", constant=True, fget=lambda self: [
        {"name": name, "colours": colours} for name, colours in catalog.PALETTES.items()])
    fields = pyqtProperty("QVariantMap", constant=True, fget=lambda self: {
        key: {"label": label, "hint": hint, "fmt": fmt, "lo": config.LIMITS[key][0],
              "hi": config.LIMITS[key][1], "step": catalog.STEPS[key]}
        for key, (label, hint, fmt) in catalog.FIELDS.items()})

    @pyqtProperty("QVariantList", notify=changed)
    def accent(self):
        """The colours of the border, for the tab underline and the slider fill."""
        mode = self.cfg["COLOUR_MODE"]
        if mode == "spectrum":
            stops = catalog.SPECTRUM
        elif mode == "screen" and self._screen_colours:
            stops = self._screen_colours
        elif mode == "single":
            stops = self.cfg["PALETTE"][:1]
        else:
            stops = self.cfg["PALETTE"]
        return stops if len(stops) > 1 else stops * 2

    @pyqtProperty("QVariantList", notify=changed)
    def screenColours(self):
        return self._screen_colours or []

    @pyqtProperty(str, notify=changed)
    def status(self):
        if not self.cfg["ENABLED"]:
            return "Apagado"
        n = len(self._screens) if self.cfg["MONITORS"] == "all" else 1
        return f"Encendido en {n} pantalla{'s' if n != 1 else ''}"

    # ---------------------------------------------------------------- app side
    def set_screens(self, rects):
        """Physical monitor rectangles, left to right."""
        self._screens = [{"x": x, "y": y, "w": w, "h": h} for x, y, w, h in rects]
        self.screensChanged.emit()
        self.changed.emit()

    def set_screen_colours(self, colours):
        """Live "#rrggbb" colours from the screen, for COLOUR_MODE "screen"."""
        self._screen_colours = colours
        if self.cfg["COLOUR_MODE"] == "screen":
            self.state.set_look(look_of(self.cfg, colours))
            self.changed.emit()

    def save_now(self):
        self._timer.stop()
        if self._save:
            self._save(self.cfg)

    def _build_styles(self):
        rows = [(name, hint, group, values, False) for name, hint, group, values in catalog.STYLES]
        rows += [(name, "Guardado por ti", "mios", values, True) for name, values in self._profiles.items()]
        self._styles = []
        for name, hint, group, values, mine in rows:
            cfg = full(values)
            self._styles.append({"name": name, "hint": hint, "group": group, "mine": mine,
                                 "look": look_of(cfg), "modes": modes_of(cfg)})
        self.stylesChanged.emit()

    def _values_of(self, name):
        for style, _, _, values in catalog.STYLES:
            if style == name:
                return values
        return self._profiles.get(name)

    def _apply(self, changes, picked=""):
        config.apply_config(self.cfg, changes)
        self._picked = picked
        self.state.set_look(look_of(self.cfg, self._screen_colours))
        self.state.set_modes(modes_of(self.cfg))
        self.clock.interval = 0.0 if self.cfg["REFRESH"] == "auto" else 1.0 / int(self.cfg["REFRESH"])
        if self.app is not None:
            self.app.settings_changed(set(changes))
        self.changed.emit()
        self._timer.start()

    # ---------------------------------------------------------------- QML calls
    @pyqtSlot(str, "QVariant")
    def change(self, key, value):
        if key == "THICKNESS" and value > self.cfg["SURGE_THICKNESS"]:
            self._apply({"THICKNESS": value, "SURGE_THICKNESS": value})   # a hit reaches at least the rest
        else:
            self._apply({key: value})

    @pyqtSlot(str)
    def toggleMode(self, key):
        on = list(self.cfg["MODES_ON"])
        if key not in on:
            on.append(key)
        elif len(on) > 1:   # at least one animation stays on
            on.remove(key)
        self._apply({"MODES_ON": on})

    @pyqtSlot(str)
    def soloMode(self, key):
        self._apply({"MODES_ON": [key]})

    @pyqtSlot(int, str)
    def setColour(self, index, colour):
        palette = list(self.cfg["PALETTE"])
        if 0 <= index < len(palette):
            palette[index] = colour
            self._apply({"PALETTE": palette})

    @pyqtSlot()
    def addColour(self):
        if len(self.cfg["PALETTE"]) < 6:
            self._apply({"PALETTE": self.cfg["PALETTE"] + ["#ffffff"]})

    @pyqtSlot()
    def removeColour(self):
        if len(self.cfg["PALETTE"]) > 1:   # at least one colour stays
            self._apply({"PALETTE": self.cfg["PALETTE"][:-1]})

    @pyqtSlot(str)
    def usePalette(self, name):
        self._apply({"PALETTE": list(catalog.PALETTES[name])})

    @pyqtSlot(str)
    def pickStyle(self, name):
        values = self._values_of(name)
        if values is not None:
            style = full(values)
            self._apply({k: style[k] for k in config.STYLE_KEYS}, picked=name)

    @pyqtSlot(str, result=str)
    def checkName(self, name):
        """"" when `name` can be saved; otherwise why not, ready to show."""
        name = name.strip()
        if not name:
            return "Escribe un nombre"
        if len(name) > NAME_LIMIT:
            return f"Máximo {NAME_LIMIT} caracteres"
        if any(name == style for style, _, _, _ in catalog.STYLES):
            return "Ese nombre es de un estilo de GLOW"
        if name not in self._profiles and len(self._profiles) >= config.MAX_PROFILES:
            return f"Ya tienes {config.MAX_PROFILES} estilos: elimina uno antes"
        return ""

    @pyqtSlot(str, result=bool)
    def isMine(self, name):
        return name.strip() in self._profiles

    @pyqtSlot(str)
    def saveStyle(self, name):
        name = name.strip()
        if self.checkName(name):
            return
        self._profiles[name] = {k: self.cfg[k] for k in config.STYLE_KEYS}
        self._store_profiles()
        self._picked = name
        self.changed.emit()

    @pyqtSlot(str)
    def deleteStyle(self, name):
        if self._profiles.pop(name, None) is not None:
            self._store_profiles()
            if self._picked == name:
                self._picked = ""
            self.changed.emit()

    def _store_profiles(self):
        if self._store:
            self._store(self._profiles)
        self._build_styles()

    @pyqtSlot(int)
    def setSide(self, side):
        """«Probar los lados»: -1 left, 0 centre, 1 right; SONG ends the test."""
        self._side = side
        self.clock.test = None if side == SONG else SideTest(side)
        self.changed.emit()

    @pyqtSlot(bool)
    def setLive(self, on):
        self._live = on
        self.clock.live = on
        self.changed.emit()

    @pyqtSlot(bool)
    def setSim(self, music):
        self._sim = music
        self.clock.preview_music = music
        self.changed.emit()

    @pyqtSlot(int)
    def watch(self, source):
        """Take the screen colours from here: 0 the active window, N monitor N. Frames it."""
        self._apply({"SCREEN_SOURCE": source})
        if self.app is not None:
            self.app.identify(source)

    @pyqtSlot()
    def reset(self):
        """Factory values for everything a style covers (the Siri style); saved styles stay."""
        base = config.defaults()
        self._apply({k: base[k] for k in config.STYLE_KEYS}, picked="Siri")

    @pyqtSlot(bool)
    def setAutostart(self, on):
        if self.app is not None:
            self._autostart = self.app.autostart(on)
        self.changed.emit()


def main():
    """The settings window on its own, for development: python -m glowlib.bridge [shots folder]

    With a folder, saves every tab in light and dark at 1240x860 and 720x600, then quits.
    """
    import os
    from pathlib import Path

    os.environ.setdefault("QSG_RHI_BACKEND", "d3d11")
    from PyQt6 import sip
    from PyQt6.QtQml import QQmlApplicationEngine
    from PyQt6.QtQuick import QQuickWindow
    from PyQt6.QtQuickControls2 import QQuickStyle
    from PyQt6.QtWidgets import QApplication

    from .audio import Listener
    from .overlay import Overlay
    from .screen import displays, watched_rect
    from .state import FrameClock, GlowState

    QQuickStyle.setStyle("Basic")
    app = QApplication(sys.argv[:1])
    app.setOrganizationName("GLOW")
    app.setApplicationName("GLOW")
    QQuickWindow.setDefaultAlphaBuffer(True)
    cfg = config.defaults()
    state = GlowState(cfg)
    engine = QQmlApplicationEngine()
    clock = FrameClock(cfg, engine)
    clock.listener = Listener(cfg)
    context = engine.rootContext()
    for name, value in (("glowState", state), ("glowClock", clock.main), ("previewClock", clock.preview),
                        ("stillClock", clock.still)):
        context.setContextProperty(name, value)
    overlay = Overlay(engine, clock, cfg)

    class Dev:
        """Stands in for the app: theme, live preview, identify."""

        def settings_changed(self, keys):
            if "THEME" in keys:
                apply_theme(cfg["THEME"])
            overlay.settings_changed()

        def identify(self, source):
            rect = watched_rect(source)
            if rect:
                overlay.identify(rect, f"Pantalla {source}" if source else "Ventana activa")

        def autostart(self, on=None):
            return False

    backend = Backend(cfg, state, clock, app=Dev())
    backend.set_screens(overlay.monitors())
    apply_theme(cfg["THEME"])
    context.setContextProperty("backend", backend)
    warnings = []
    engine.warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
    engine.load(QUrl.fromLocalFile(str(MAIN_QML)))
    if not engine.rootObjects():
        print("\n".join(warnings), file=sys.stderr)
        sys.exit(1)
    window = engine.rootObjects()[0]
    window.show()

    def follow():
        """The live glow on the real screens; the preview runs off this window otherwise."""
        if clock.on and not overlay.shown:
            overlay.show()
        elif clock.idle and overlay.shown:
            overlay.hide()
        if not overlay.shown and clock.window is not window:
            clock.attach(window)
    QTimer(app, interval=200, timeout=follow).start()
    follow()

    if len(sys.argv) > 1:
        shots = Path(sys.argv[1])
        shots.mkdir(parents=True, exist_ok=True)
        plan = [(theme, size, tab) for theme in ("light", "dark") for size in ((1240, 860), (720, 600))
                for tab in ("estilos", "animacion", "color", "musica", "borde", "sistema")]

        # a 100 % monitor tall enough for 1240x860
        roomy = [s for s in app.screens() if s.devicePixelRatio() == 1 and s.availableGeometry().height() >= 900]
        if roomy:
            area = roomy[0].availableGeometry()
            window.setPosition(area.x() + 40, area.y() + 10)

        def shoot(k=0, waited=0):
            if k > 0:
                page = window.findChild(QObject, "page")
                if page.property("opacity") < 0.99 and waited < 3000:   # the tab is still arriving
                    QTimer.singleShot(100, lambda: shoot(k, waited + 100))
                    return
                theme, (w, h), tab = plan[k - 1]
                window.grabWindow().save(str(shots / f"{theme}_{w}x{h}_{tab}.png"))
                if waited >= 3000:
                    print(f"{theme} {w}x{h} {tab}: the tab never finished arriving")
            if k == len(plan):
                print("\n".join(warnings) or "no QML warnings")
                app.quit()
                return
            theme, (w, h), tab = plan[k]
            backend.change("THEME", theme)
            window.resize(w, h)
            window.setProperty("tab", tab)
            QTimer.singleShot(500, lambda: shoot(k + 1))
        QTimer.singleShot(1500, shoot)
    app.exec()
    overlay.close()
    sip.delete(engine)   # the window first: its layers read the clocks until they go
    if warnings and len(sys.argv) == 1:
        print("\n".join(warnings), file=sys.stderr)


if __name__ == "__main__":
    main()
