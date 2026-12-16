"""Phase 1 spike: transparent click-through strips drawn by the shader, measured.

    .venv/Scripts/python tools/spike.py                  one 1920x150 strip on the primary monitor
    .venv/Scripts/python tools/spike.py --all            4 strips on every monitor (12 with 3)
    .venv/Scripts/python tools/spike.py --win32-input    option (a): WS_EX_TRANSPARENT set by hand

QSG_RHI_BACKEND picks the graphics API (d3d11 by default, try d3d12 or opengl).
Prints the checks it can measure by itself; transparency needs a look at the screen.
"""
import ctypes
import math
import os
import sys
import time
from ctypes import wintypes as w
from pathlib import Path

os.environ.setdefault("QSG_RHI_BACKEND", "d3d11")
os.environ.setdefault("QSG_INFO", "1")
from PyQt6.QtCore import QTimer, Qt, QUrl                       # noqa: E402
from PyQt6.QtGui import QColor, QGuiApplication, QVector4D     # noqa: E402
from PyQt6.QtQml import QQmlEngine                              # noqa: E402
from PyQt6.QtQuick import QQuickView, QQuickWindow             # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.WindowFromPoint.restype = w.HWND
user32.WindowFromPoint.argtypes = [w.POINT]
user32.GetForegroundWindow.restype = w.HWND
user32.GetAncestor.restype = w.HWND
user32.GetAncestor.argtypes = [w.HWND, ctypes.c_uint]
GWL_EXSTYLE = -20
EX = {"TRANSPARENT": 0x20, "LAYERED": 0x80000, "TOOLWINDOW": 0x80, "NOACTIVATE": 0x08000000,
      "TOPMOST": 0x8, "APPWINDOW": 0x40000, "NOREDIRECTIONBITMAP": 0x200000}

FLAGS = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
         | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus
         | Qt.WindowType.NoDropShadowWindowHint)
WIN32_INPUT = "--win32-input" in sys.argv
STAGGER = "--stagger" in sys.argv
if not WIN32_INPUT:
    FLAGS |= Qt.WindowType.WindowTransparentForInput

EMPTY = QVector4D(0.5, 99, 0, 0)
START = time.perf_counter()


def state(now):
    t = now - START
    look = {"paletteCount": 3, "c0": QColor("#00e5ff"), "c1": QColor("#7c4dff"), "c2": QColor("#ff4081"),
            "c3": QColor("#000000"), "c4": QColor("#000000"), "c5": QColor("#000000"),
            "spectrum": 1.0, "saturation": 0.8, "thickness": 90.0, "surgeThickness": 150.0,
            "falloff": 2.4, "peak": 0.85, "whiteHot": 0.55, "beatFloor": 0.3, "beatDecay": 5.0,
            "stereo": 0.8, "time": t % 3600, "travel": (t * 1.0) % 100, "sweep": (t * 1.1) % (2 * math.pi),
            "siren": (t * 1.2) % 1, "music": 0.0, "glowOpacity": 1.0,
            "bandsL": QVector4D(0, 0, 0, 0), "bandsR": QVector4D(0, 0, 0, 0)}
    look.update({f"p{i}": EMPTY for i in range(8)})
    return look


def strips(screen, t):
    """(x, y, w, h) of the 4 strips of a monitor in LOGICAL pixels, and their physical view."""
    g, r = screen.geometry(), screen.devicePixelRatio()
    W, H = g.width(), g.height()
    k = t / r
    out = [(0, 0, W, k), (0, H - k, W, k), (0, k, k, H - 2 * k), (W - k, k, k, H - 2 * k)]
    return [((g.x() + x, g.y() + y, w_, h_), (x * r, y * r, w_ * r, h_ * r)) for x, y, w_, h_ in out]


def main():
    app = QGuiApplication(sys.argv)
    QQuickWindow.setDefaultAlphaBuffer(True)      # before any window exists
    engine = QQmlEngine()
    ctx = engine.rootContext()
    ctx.setContextProperty("glowState", state(time.perf_counter()))
    screens = QGuiApplication.screens() if "--all" in sys.argv else [QGuiApplication.primaryScreen()]
    left = min(s.geometry().x() for s in screens)
    right = max(s.geometry().right() for s in screens)
    fg_before = user32.GetForegroundWindow()

    views, swaps, gaps, stamps = [], {}, [], {}
    last = [time.perf_counter()]

    def beat():                     # GUI thread heartbeat: a long gap = the app froze
        now = time.perf_counter()
        gaps.append(now - last[0])
        last[0] = now

    hb = QTimer(timerType=Qt.TimerType.PreciseTimer, interval=5, timeout=beat)
    hb.start()
    shown_at = time.perf_counter()
    for i, screen in enumerate(screens):
        r = screen.devicePixelRatio()
        g = screen.geometry()
        mon = QVector4D(g.x() * r, g.y() * r, g.width() * r, g.height() * r)
        parts = strips(screen, 150) if "--all" in sys.argv else [((g.x(), g.y(), 1920 / r, 150 / r), (0, 0, 1920, 150))]
        for (x, y, w_, h_), (vx, vy, vw, vh) in parts:
            view = QQuickView(engine, None)
            view.setScreen(screen)
            view.setFlags(FLAGS)
            view.setColor(QColor(0, 0, 0, 0))
            view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
            view.setInitialProperties({
                "view": QVector4D(vx, vy, vw, vh), "monitor": mon,
                "desk": QVector4D(left * r, 0, (right - left) * r, g.height() * r),
                "monitorIndex": float(i), "monitorCount": float(len(screens)),
                "monitorPan": 0.5 if len(screens) == 1 else (g.center().x() - left) / (right - left)})
            view.setSource(QUrl.fromLocalFile(str(ROOT / "ui" / "GlowLayer.qml")))
            for e in view.errors():
                print("QML:", e.toString())
            view.setGeometry(round(x), round(y), round(w_), round(h_))
            view.frameSwapped.connect(lambda v=len(views): swaps.setdefault(v, time.perf_counter() - shown_at))
            view.frameSwapped.connect(lambda v=len(views): stamps.setdefault(v, []).append(time.perf_counter()))
            views.append(view)

    def show(k):
        view = views[k]
        view.show()
        if WIN32_INPUT:
            hwnd = int(view.winId())
            ex = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, ex | EX["TRANSPARENT"] | EX["LAYERED"])
        if STAGGER and k + 1 < len(views):   # next one once this one is on screen
            once = []
            view.frameSwapped.connect(lambda: once or (once.append(1), QTimer.singleShot(0, lambda: show(k + 1))))

    if STAGGER:
        show(0)
    else:
        for k in range(len(views)):
            show(k)
    build_ms = (time.perf_counter() - shown_at) * 1000

    def tick():
        ctx.setContextProperty("glowState", state(time.perf_counter()))

    clock = QTimer(timerType=Qt.TimerType.PreciseTimer, interval=16, timeout=tick)
    clock.start()

    def report():
        print(f"\n== spike report: {len(views)} strip(s), backend {os.environ['QSG_RHI_BACKEND']}, "
              f"input {'win32' if WIN32_INPUT else 'Qt flag'}, {'staggered' if STAGGER else 'all at once'}")
        print(f"create+show: {build_ms:.0f} ms; first frame per strip (ms): "
              + ", ".join(f"{swaps.get(i, float('nan')) * 1000:.0f}" for i in range(len(views))))
        first = [g for g in gaps[:400]]
        print(f"longest GUI stall in first 2 s: {max(first) * 1000:.0f} ms")
        fg_after = user32.GetForegroundWindow()
        ours = {int(v.winId()) for v in views}
        print(f"foreground is a strip: {fg_after in ours} (changed: {fg_after != fg_before})")
        for i, view in enumerate(views):
            hwnd = int(view.winId())
            ex = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
            flags = [k for k, v in EX.items() if ex & v]
            g = view.geometry()
            r = view.screen().devicePixelRatio()
            pt = w.POINT(round((g.x() + g.width() / 2) * r), round((g.y() + g.height() / 2) * r))
            hit = user32.GetAncestor(user32.WindowFromPoint(pt), 2)   # GA_ROOT
            print(f"strip {i}: hwnd {hwnd:#x} ex {flags} click-through {hit != hwnd}")
        sys.stdout.flush()

    QTimer.singleShot(2500, report)

    def cadence():                  # frames late by more than 1.5 refresh intervals, per strip
        cpu0, wall0 = cpu[0]
        busy = (time.process_time() - cpu0) / (time.perf_counter() - wall0) / os.cpu_count() * 100
        print(f"CPU of the process over the window: {busy:.1f} % of the machine")
        for k, view in enumerate(views):
            t = [x for x in stamps.get(k, []) if x > wall0]
            d = [b - a for a, b in zip(t, t[1:])]
            limit = 1.5 / view.screen().refreshRate()
            late = sum(x > limit for x in d)
            print(f"strip {k}: {len(t)} frames, {view.screen().refreshRate():.0f} Hz, late {late / max(len(d), 1) * 100:.1f} %")
        sys.stdout.flush()

    cpu = [(time.process_time(), time.perf_counter())]
    QTimer.singleShot(3000, lambda: cpu.__setitem__(0, (time.process_time(), time.perf_counter())))
    QTimer.singleShot(int(float(os.environ.get("SPIKE_SECONDS", "20")) * 1000) - 300, cadence)
    seconds = float(os.environ.get("SPIKE_SECONDS", "20"))
    QTimer.singleShot(int(seconds * 1000), app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
