"""The running GLOW: tray icon, strips, settings window and the port GLOW.exe talks to.

One process does everything. glow_app.py starts it, or hands it a word (see WORDS)
through 127.0.0.1:PORT when it is already running.
"""
import logging
import logging.handlers
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import winreg
from pathlib import Path

os.environ.setdefault("QSG_RHI_BACKEND", "d3d11")

from PyQt6.QtCore import QObject, QPoint, QRect, Qt, QTimer, QtMsgType, QUrl, pyqtSignal, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickWindow
from PyQt6.QtQuickControls2 import QQuickStyle
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import DATA_DIR, PORT, RESOURCES, SENTINEL, WORDS, command, config
from .audio import Listener
from .bridge import MAIN_QML, Backend, apply_theme
from .overlay import Overlay
from .screen import Eye, watched_rect
from .state import FrameClock, GlowState

CONFIG = DATA_DIR / "glow.json"
PROFILES = DATA_DIR / "glow_profiles.json"
LOG = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "GLOW" / "glow.log"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "OpenClawGlow"   # the name 1.x used: an installed 1.x autostart keeps working
FOLLOW_MS = 100   # how often the agent's file, the music and the screen flashes are looked at

log = logging.getLogger("glow")


class _ToLog:
    """sys.stderr for --noconsole, where it is None: what would be printed is logged."""

    def write(self, text):
        if text.strip():
            log.error(text.rstrip())
        return len(text)

    def flush(self):
        pass


def _qt_message(kind, context, text):
    if kind in (QtMsgType.QtDebugMsg, QtMsgType.QtInfoMsg):
        return
    log.warning(text)
    if sys.__stderr__ is not None:
        print(text, file=sys.__stderr__)


def _excepthook(kind, value, tb):
    # also keeps PyQt from aborting the app on an error inside a slot
    log.error("Unhandled error", exc_info=(kind, value, tb))
    if sys.__stderr__ is not None:
        sys.__excepthook__(kind, value, tb)


def start_log():
    """Errors to %LOCALAPPDATA%\\GLOW\\glow.log: with no console a QML error is otherwise lost.

    Up to 1 MB: 500 kB in glow.log and the previous 500 kB in glow.log.1.
    """
    LOG.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(LOG, maxBytes=500_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    if sys.stderr is None:
        sys.stderr = _ToLog()
    sys.excepthook = _excepthook
    threading.excepthook = lambda a: _excepthook(a.exc_type, a.exc_value, a.exc_traceback)
    qInstallMessageHandler(_qt_message)


def run_at_signin(on=None):
    """Whether GLOW starts at sign-in (HKCU Run), after setting it when `on` is given."""
    wanted = subprocess.list2cmdline(command("daemon"))
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                        winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        if on is True:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, wanted)
        elif on is False:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except FileNotFoundError:
                pass
        try:
            return winreg.QueryValueEx(key, RUN_NAME)[0] == wanted
        except FileNotFoundError:
            return False


def serve(lock, said):
    """Words from GLOW.exe, one per connection. Runs on its own thread."""
    while True:
        conn, (host, _) = lock.accept()
        data = b""
        with conn:
            conn.settimeout(1.0)
            try:
                # up to the sender's close: then this side closes last and leaves
                # no TIME_WAIT on PORT that could stop the next GLOW from binding it
                while len(data) <= 16:
                    chunk = conn.recv(16)
                    if not chunk:
                        break
                    data += chunk
            except OSError:
                continue
        word = data.decode("ascii", "replace").strip()
        if host == "127.0.0.1" and word in WORDS:
            said.emit(word)


class App(QObject):
    said = pyqtSignal(str)   # a word from GLOW.exe, sent from the port's thread

    def __init__(self, qapp, lock):
        super().__init__()
        self.qapp = qapp
        self.cfg = cfg = config.load(CONFIG)
        self.engine = QQmlApplicationEngine()
        self.engine.warnings.connect(lambda found: [log.warning(w.toString()) for w in found])
        self.state = GlowState(cfg)
        self.clock = FrameClock(cfg, self.engine)
        self.clock.listener = Listener(cfg)
        self.eye = Eye(cfg)
        context = self.engine.rootContext()
        for name, value in (("glowState", self.state), ("glowClock", self.clock.main),
                            ("previewClock", self.clock.preview), ("stillClock", self.clock.still)):
            context.setContextProperty(name, value)
        self.overlay = Overlay(self.engine, self.clock, cfg)
        self.backend = Backend(cfg, self.state, self.clock, app=self,
                               save=lambda c: config.save(c, CONFIG),
                               profiles=config.load_profiles(PROFILES),
                               store_profiles=lambda p: config.save_profiles(p, PROFILES))
        self.backend.set_screens(self.overlay.monitors())
        self.overlay.built.connect(lambda: self.backend.set_screens(self.overlay.monitors()))
        context.setContextProperty("backend", self.backend)
        apply_theme(cfg["THEME"])
        self.window = None   # the settings window, loaded the first time it is asked for
        self.colours = self.eye.version
        self.flashes = self.eye.flashes
        self.make_tray()
        self.said.connect(self.hear)
        threading.Thread(target=serve, args=(lock, self.said), daemon=True, name="glow-port").start()
        QTimer(self, interval=FOLLOW_MS, timeout=self.follow).start()
        self.follow()

    def make_tray(self):
        self.menu = QMenu()
        self.menu.addAction("Abrir GLOW").triggered.connect(self.show_window)
        self.enabled = self.menu.addAction("Efecto encendido")
        self.enabled.setCheckable(True)
        self.enabled.setChecked(self.cfg["ENABLED"])
        self.enabled.toggled.connect(lambda on: self.backend.change("ENABLED", on))
        self.backend.changed.connect(lambda: self.enabled.setChecked(self.cfg["ENABLED"]))
        self.menu.addSeparator()
        self.menu.addAction("Salir").triggered.connect(self.qapp.quit)
        self.tray = QSystemTrayIcon(QIcon(str(RESOURCES / "glow.ico")), self)
        self.tray.setToolTip("GLOW")
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(
            lambda why: why == QSystemTrayIcon.ActivationReason.Trigger and self.show_window())
        self.tray.show()

    # ---------------------------------------------------------------- Backend calls
    def settings_changed(self, keys):
        if "THEME" in keys:
            apply_theme(self.cfg["THEME"])
        self.overlay.settings_changed()
        self.follow()

    def identify(self, source):
        rect = watched_rect(source)
        if rect:
            self.overlay.identify(rect, f"Pantalla {source}" if source else "Ventana activa")

    def autostart(self, on=None):
        try:
            return run_at_signin(on)
        except OSError:
            log.exception("Run key")
            return False

    # ---------------------------------------------------------------- the app
    def hear(self, word):
        if word == "show":
            self.show_window()
        elif word == "quit":
            self.qapp.quit()
        else:
            self.follow()   # on, off: the agent's file changed, look at it now

    def show_window(self):
        if self.window is None:
            self.engine.load(QUrl.fromLocalFile(str(MAIN_QML)))
            if not self.engine.rootObjects():
                log.error("The settings window did not load")
                return
            self.window = self.engine.rootObjects()[-1]
            self.fit(self.window)
        self.window.setWindowStates(self.window.windowStates() & ~Qt.WindowState.WindowMinimized)
        self.window.show()
        self.window.raise_()
        self.window.requestActivate()
        self.follow()

    @staticmethod
    def fit(window):
        """Back on screen when the saved place is on a monitor that is gone, or its title bar is off."""
        grip = QPoint(window.x() + 60, window.y() - 16)   # a spot on the title bar
        if any(s.availableGeometry().contains(grip) for s in QGuiApplication.screens()):
            return
        area = QGuiApplication.primaryScreen().availableGeometry()
        width = min(window.width(), area.width() - 40)
        height = min(window.height(), area.height() - 72)
        window.setGeometry(QRect(area.x() + (area.width() - width) // 2,
                                 area.y() + 32 + (area.height() - 32 - height) // 2, width, height))

    def follow(self):
        """The strips follow who wants the glow; the clock runs off them or the window."""
        clock, overlay, eye, cfg = self.clock, self.overlay, self.eye, self.cfg
        clock.wanted = os.path.exists(SENTINEL)
        if clock.on and not overlay.shown:
            overlay.show()
        elif clock.idle and overlay.shown:
            overlay.hide()
        seen = self.window is not None and self.window.isVisible()
        if not overlay.shown:
            target = self.window if seen else None   # nothing on screen: no frames, no work
            if clock.window is not target:
                clock.attach(target)

        screen = cfg["ENABLED"] and cfg["COLOUR_MODE"] == "screen"
        eye.active = screen and (overlay.shown or seen)
        eye.inset = overlay.depth if overlay.shown else 0
        if eye.version != self.colours:
            self.colours = eye.version
            self.backend.set_screen_colours(eye.hex_colours())
        if eye.flashes != self.flashes:
            self.flashes = eye.flashes
            if screen and cfg["SCREEN_FLASH"] > 0:
                # a strobe or pyro in the picture hits like a centred beat
                clock.pulse(0.5, time.perf_counter(), cfg["SCREEN_FLASH"])

    def close(self):
        self.backend.save_now()
        self.overlay.close()
        self.tray.hide()   # or a dead icon lingers until the mouse passes over it


def main(show=False):
    """Run GLOW; False when another one already holds PORT."""
    lock = socket.socket()
    try:
        lock.bind(("127.0.0.1", PORT))
    except OSError:
        return False
    lock.listen(4)
    start_log()
    QQuickStyle.setStyle("Basic")
    QQuickWindow.setDefaultAlphaBuffer(True)
    qapp = QApplication(sys.argv[:1])
    qapp.setOrganizationName("GLOW")
    qapp.setApplicationName("GLOW")
    qapp.setQuitOnLastWindowClosed(False)   # closing the window leaves GLOW in the tray
    app = App(qapp, lock)
    if show:
        app.show_window()
    qapp.exec()
    app.close()
    logging.shutdown()
    # Leave without interpreter teardown: soundcard releases COM from a destructor while
    # the capture thread may still be inside a COM call, and that can hang the exit.
    os._exit(0)
