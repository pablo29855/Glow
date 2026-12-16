"""The glow on the real monitors: four click-through strip windows around each one.

Only the strips are composited, never the whole screen: that is what keeps the desktop
light. Every strip draws the same function of the position on its monitor, so they meet
without seams. They are placed with SetWindowPos in physical pixels: at 125 or 150 %
scaling Qt's logical coordinates round to a 1 px gap between strips.

    python -m glowlib.overlay [seconds]    show it with sample kicks and print the checks
"""
import ctypes
import ctypes.wintypes as w
import sys

from PyQt6 import sip
from PyQt6.QtCore import QObject, QPoint, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication, QVector4D
from PyQt6.QtQuick import QQuickView

from . import RESOURCES
from .screen import displays

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SetWindowPos.argtypes = [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT]
user32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
user32.SetWindowDisplayAffinity.argtypes = [w.HWND, w.DWORD]
HWND_TOPMOST = w.HWND(-1)
SWP_NOACTIVATE = 0x0010
WDA_NONE, WDA_EXCLUDEFROMCAPTURE = 0x00, 0x11   # the latter needs Windows 10 2004

STRIP_QML = QUrl.fromLocalFile(str(RESOURCES / "ui" / "Strip.qml"))
IDENTIFY_QML = QUrl.fromLocalFile(str(RESOURCES / "ui" / "Identify.qml"))
IDENTIFY_MS = 1800
FLAGS = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
         | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
         | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)
REGROUP_MS = 300      # monitor changes arrive in bursts: rebuild once they settle


def strips(width, height, t):
    """The four strips of a monitor as (x, y, w, h) inside it: top, bottom, left, right."""
    return [(0, 0, width, t), (0, height - t, width, t),
            (0, t, t, height - 2 * t), (width - t, t, t, height - 2 * t)]


def window_rect(hwnd):
    r = w.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


class Overlay(QObject):
    """Builds, shows and hides the strips, and drives the clock from the fastest display."""

    built = pyqtSignal()   # new strips: the monitors may have changed

    def __init__(self, engine, clock, cfg, parent=None):
        super().__init__(parent)
        self.engine, self.clock, self.cfg = engine, clock, cfg
        self.views = []          # (QQuickView, physical rect), fastest display first
        self.shown = False
        self.geometry = None     # the settings the strips were built for
        self._turn = 0           # bumped on rebuild: a stale staggered show stops
        self._regroup = QTimer(self, singleShot=True, interval=REGROUP_MS, timeout=self.rebuild)
        app = QGuiApplication.instance()
        app.screenAdded.connect(self._screen_added)
        app.screenRemoved.connect(lambda screen: self._regroup.start())
        for screen in app.screens():
            self._watch(screen)
        self.build()

    def _watch(self, screen):
        screen.geometryChanged.connect(lambda *_: self._regroup.start())

    def _screen_added(self, screen):
        self._watch(screen)
        self._regroup.start()

    def monitors(self):
        found = displays()
        if self.cfg["MONITORS"] == "primary":
            found = [r for r in found if r[:2] == (0, 0)] or found[:1]
        return found

    def build(self):
        rects = self.monitors()
        t = max(1, min(max(self.cfg["SURGE_THICKNESS"], self.cfg["THICKNESS"]),
                       min(min(r[2], r[3]) for r in rects) // 2))
        left, top = min(r[0] for r in rects), min(r[1] for r in rects)
        desk = QVector4D(left, top, max(r[0] + r[2] for r in rects) - left, max(r[1] + r[3] for r in rects) - top)
        centres = [r[0] + r[2] / 2 for r in rects]
        span = max(centres) - min(centres)
        qscreens = {(s.geometry().x(), s.geometry().y()): s for s in QGuiApplication.screens()}
        screens = [qscreens.get((x, y)) or QGuiApplication.primaryScreen() for x, y, _, _ in rects]
        fastest = max(s.refreshRate() for s in screens)
        self.clock.drop_displays()
        built = []
        for i, (x, y, width, height) in enumerate(rects):
            screen = screens[i]
            ratio = screen.devicePixelRatio()
            # the fastest displays follow the clock frame by frame; slower ones at their own rate
            hub = self.clock.main if screen.refreshRate() >= fastest - 0.5 else self.clock.add_display(screen.refreshRate())
            for sx, sy, sw, sh in strips(width, height, t):
                view = QQuickView(self.engine, None)
                view.setFlags(FLAGS)
                # no waiting for vsync: one GUI thread syncs every strip, and waiting on the
                # vblank of each monitor (144 and 60 Hz, unaligned) halved the cadence. The
                # clock paces them instead (attach in _show).
                surface = view.format()
                surface.setSwapInterval(0)
                view.setFormat(surface)
                view.setColor(QColor(0, 0, 0, 0))
                view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
                view.setScreen(screen)
                view.setInitialProperties({
                    "view": QVector4D(sx, sy, sw, sh), "monitor": QVector4D(x, y, width, height), "desk": desk,
                    "monitorIndex": float(i), "monitorCount": float(len(rects)),
                    "monitorPan": (centres[i] - min(centres)) / span if span else 0.5,
                    "bars": 12.0 * len(rects), "clock": hub})
                view.setSource(STRIP_QML)
                for error in view.errors():
                    print("QML:", error.toString(), file=sys.stderr)
                # Qt's own idea of the place; SetWindowPos makes it exact once shown
                view.setGeometry(round(x + sx / ratio), round(y + sy / ratio),
                                 max(1, round(sw / ratio)), max(1, round(sh / ratio)))
                view.screenChanged.connect(lambda _, v=view, r=(x + sx, y + sy, sw, sh): self.place(v, r))
                built.append((screen.refreshRate(), view, (x + sx, y + sy, sw, sh)))
        # the fastest display first: its first strip drives the clock
        built.sort(key=lambda b: -b[0])
        self.views = [(view, rect) for _, view, rect in built]
        self.depth = t           # physical pixels the strips reach into each monitor
        self.geometry = (self.cfg["SURGE_THICKNESS"], self.cfg["THICKNESS"], self.cfg["MONITORS"])
        self.built.emit()

    def close(self):
        """Hide and delete every strip now, before the objects their bindings read go away."""
        self.hide()
        for view, _ in self.views:
            sip.delete(view)
        self.views = []
        self._turn += 1

    def rebuild(self):
        """New strips for new monitors or a new depth, without restarting the process."""
        was = self.shown
        self.close()
        self.build()
        if was:
            self.show()

    def settings_changed(self):
        if (self.cfg["SURGE_THICKNESS"], self.cfg["THICKNESS"], self.cfg["MONITORS"]) != self.geometry:
            self.rebuild()
        for view, _ in self.views:
            self.hide_from_capture(view)

    def show(self):
        """One strip at a time: each creates its Direct3D device, all at once would stall ~0.5 s."""
        if self.shown or not self.views:
            return
        self.shown = True
        self._show(0, self._turn)

    def _show(self, k, turn):
        if not self.shown or turn != self._turn or k >= len(self.views):
            return
        view, rect = self.views[k]
        view.show()
        self.place(view, rect)
        self.hide_from_capture(view)
        if k == 0:
            self.clock.attach(view, 1.0 / view.screen().refreshRate())
        if k + 1 < len(self.views):
            first = []

            def next_one():
                if not first:
                    first.append(True)
                    view.frameSwapped.disconnect(next_one)
                    QTimer.singleShot(0, lambda: self._show(k + 1, turn))
            view.frameSwapped.connect(next_one)

    def hide(self):
        if not self.shown:
            return
        self.shown = False
        self.clock.attach(None)
        for view, _ in self.views:
            view.hide()

    def place(self, view, rect):
        """Exact physical position; True when Windows agrees."""
        if not view.isVisible():
            return False
        hwnd = int(view.winId())
        user32.SetWindowPos(hwnd, HWND_TOPMOST, *rect, SWP_NOACTIVATE)
        return window_rect(hwnd) == rect

    def identify(self, rect, label):
        """Frame `rect` (physical pixels) for a moment, labelled. Never takes the focus."""
        if getattr(self, "_frame", None) is not None:
            sip.delete(self._frame)
        x, y, width, height = rect
        view = QQuickView(self.engine, None)
        view.setFlags(FLAGS)
        view.setColor(QColor(0, 0, 0, 0))
        view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        view.setInitialProperties({"label": label})
        view.setSource(IDENTIFY_QML)
        screen = QGuiApplication.screenAt(QPoint(x + width // 2, y + height // 2)) or QGuiApplication.primaryScreen()
        ratio = screen.devicePixelRatio()
        view.setGeometry(round(x / ratio), round(y / ratio), max(1, round(width / ratio)), max(1, round(height / ratio)))
        view.show()
        self.place(view, rect)
        self._frame = view
        QTimer.singleShot(IDENTIFY_MS, lambda: self._unframe(view))

    def _unframe(self, view):
        if self._frame is view:
            self._frame = None
            sip.delete(view)

    def hide_from_capture(self, view):
        if view.isVisible():
            user32.SetWindowDisplayAffinity(int(view.winId()),
                                            WDA_EXCLUDEFROMCAPTURE if self.cfg["HIDE_FROM_CAPTURE"] else WDA_NONE)


def main():
    """Show the overlay with the music playing (sample kicks without); print placement, cadence and cost."""
    import os
    import time

    os.environ.setdefault("QSG_RHI_BACKEND", "d3d11")
    from PyQt6.QtQml import QQmlEngine
    from PyQt6.QtQuick import QQuickWindow

    from . import config
    from .audio import Listener
    from .state import FrameClock, GlowState

    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
    app = QGuiApplication(sys.argv)
    QQuickWindow.setDefaultAlphaBuffer(True)
    cfg = config.defaults()
    if len(sys.argv) > 2:   # animations, and optionally one colour: rainbow,comet #00ff00
        config.apply_config(cfg, {"MODES_ON": sys.argv[2].split(",")})
    if len(sys.argv) > 3:
        config.apply_config(cfg, {"COLOUR_MODE": "single", "PALETTE": [sys.argv[3]]})
    state = GlowState(cfg)
    engine = QQmlEngine()
    clock = FrameClock(cfg, engine)
    engine.rootContext().setContextProperty("glowState", state)
    engine.rootContext().setContextProperty("glowClock", clock.main)
    clock.wanted = True
    clock.listener = Listener(cfg)
    overlay = Overlay(engine, clock, cfg)
    stamps = {}
    for k, (view, _) in enumerate(overlay.views):
        view.frameSwapped.connect(lambda k=k: stamps.setdefault(k, []).append(time.perf_counter()))
    overlay.show()
    mark = {}

    def placed():
        print("monitors (physical):", overlay.monitors())
        bad = [(rect, window_rect(int(v.winId()))) for v, rect in overlay.views if window_rect(int(v.winId())) != rect]
        print(f"{len(overlay.views)} strips, misplaced: {bad or 'none'}")
        seams()
        mark.update(cpu=time.process_time(), wall=time.perf_counter())
        clock.cost.clear()

    def seams():
        """Freeze one frame, read every strip back and join them per monitor."""
        import numpy as np
        from PyQt6.QtGui import QImage
        from .state import pack
        clock.attach(None)
        frozen = pack(12.9, 16.8, 2.1, 0.4, 1.0, 1.0, (0.8, 0.5, 0.6), (0.5, 0.4, 0.2),
                      [(0.5, 0.3, 1.0, 0.1), (0.96, 0.5, 0.6, 0.8)])
        for hub in [clock.main] + [d[0] for d in clock.displays]:
            hub.setProperty("t", frozen)
        for x, y, width, height in overlay.monitors():
            canvas = np.zeros((height, width, 4), np.int16)
            for view, (vx, vy, vw, vh) in overlay.views:
                if x <= vx < x + width and y <= vy < y + height:
                    img = view.grabWindow().convertToFormat(QImage.Format.Format_RGBA8888_Premultiplied)
                    bits = img.constBits()
                    bits.setsize(img.sizeInBytes())
                    px = np.frombuffer(bits, np.uint8).reshape(img.height(), img.bytesPerLine())[:, :img.width() * 4]
                    canvas[vy - y:vy - y + vh, vx - x:vx - x + vw] = px.reshape(img.height(), img.width(), 4)[:vh, :vw]
            k = 200
            worst = max(int(np.abs(np.diff(canvas[cy:cy + k, cx:cx + k], axis=a)).max())
                        for cy in (0, height - k) for cx in (0, width - k) for a in (0, 1))
            print(f"monitor {(x, y, width, height)}: worst step in the corners {worst}")
        lead = overlay.views[0][0]
        clock.attach(lead, 1.0 / lead.screen().refreshRate())

    def report():
        wall = time.perf_counter() - mark["wall"]
        print(f"CPU: {(time.process_time() - mark['cpu']) / wall * 100:.1f} % of one core")
        cost = sorted(clock.cost)
        if cost:
            print(f"step(): {len(cost)} calls, p95 {cost[int(0.95 * (len(cost) - 1))] * 1000:.2f} ms")
        for k, (view, rect) in enumerate(overlay.views):
            t = [x for x in stamps.get(k, []) if x > mark["wall"]]
            gaps = [b - a for a, b in zip(t, t[1:])]
            hz = view.screen().refreshRate()
            late = sum(g > 1.5 / hz for g in gaps) / max(1, len(gaps)) * 100
            print(f"strip {k} {rect}: {len(t) / wall:.0f} fps at {hz:.0f} Hz, late {late:.1f} %")
        app.quit()

    QTimer.singleShot(3000, placed)
    QTimer.singleShot(int(seconds * 1000), report)
    app.exec()
    overlay.close()


if __name__ == "__main__":
    main()
