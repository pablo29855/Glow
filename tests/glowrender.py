"""Draw GlowLayer offscreen with the real shaders and read the pixels back (tests only)."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QSG_RHI_BACKEND", "d3d11")
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"     # 1 logical px = 1 physical px in the grabs

import numpy as np                                                    # noqa: E402
from PyQt6.QtCore import QSizeF, QUrl                                         # noqa: E402
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QVector4D   # noqa: E402
from PyQt6.QtQml import QQmlEngine                                    # noqa: E402
from PyQt6.QtQuick import QQuickView, QQuickWindow                   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from glowlib import config                     # noqa: E402
from glowlib.state import GlowState, look_of   # noqa: E402

MAIN_STAGE = ["#00e5ff", "#2962ff", "#d500f9", "#ff1744", "#ffd600"]
W, H = 1920, 1080

app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
QQuickWindow.setDefaultAlphaBuffer(True)
engine = QQmlEngine()


def settings(**changes):
    cfg = config.defaults()
    return config.apply_config(cfg, {"COLOUR_MODE": "palette", "PALETTE": MAIN_STAGE,
                                     "THICKNESS": 90, "SURGE_THICKNESS": 150, **changes})


state = GlowState(settings())
engine.rootContext().setContextProperty("glowState", state)


def render(mode, view, monitor_index=1, monitor_count=3, size=None):
    """Premultiplied RGBA int16 pixels (rows, columns, 4) of one GlowLayer window.

    view: (x, y, w, h) of the window inside a W x H monitor. Monitor `monitor_index` of
    `monitor_count` side by side.
    """
    x, y, w, h = view
    win = QQuickView(engine, None)
    win.setColor(QColor(0, 0, 0, 0))
    win.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    win.setInitialProperties({
        "mode": mode, "view": QVector4D(x, y, w, h),
        "monitor": QVector4D(monitor_index * W, 0, W, H), "desk": QVector4D(0, 0, monitor_count * W, H),
        "monitorIndex": float(monitor_index), "monitorCount": float(monitor_count),
        "monitorPan": monitor_index / (monitor_count - 1) if monitor_count > 1 else 0.5,
        "bars": 12.0 * monitor_count})
    win.setSource(QUrl.fromLocalFile(str(ROOT / "ui" / "GlowLayer.qml")))
    errors = [e.toString() for e in win.errors()]
    assert not errors, errors
    win.resize(w, h)
    win.rootObject().setSize(QSizeF(w, h))   # a hidden view never gets the resize event
    img = win.grabWindow().convertToFormat(QImage.Format.Format_RGBA8888_Premultiplied)
    win.deleteLater()
    assert (img.width(), img.height()) == (w, h), f"grab is {img.width()}x{img.height()}, not {w}x{h}"
    bits = img.constBits()
    bits.setsize(img.sizeInBytes())
    rows = np.frombuffer(bits, np.uint8).reshape(h, img.bytesPerLine())
    return rows[:, :w * 4].reshape(h, w, 4).astype(np.int16)


def set_look(**changes):
    state.set_look(look_of(settings(**changes)))


def set_moment(t, music=1.0, left=(0.8, 0.5, 0.6), right=(0.5, 0.4, 0.2), pulses=()):
    """A frame of the shared clock. pulses: (pan 0..1, age s, strength, tone)."""
    tick = {"time": t, "travel": t * 1.3 % 100, "sweep": t * 1.7, "siren": t * 1.2 % 1,
            "music": music, "glowOpacity": 1.0,
            "bandsL": QVector4D(*left, 0), "bandsR": QVector4D(*right, 0)}
    for k in range(8):
        tick[f"p{k}"] = QVector4D(*pulses[k]) if k < len(pulses) else QVector4D(0.5, 99, 0, 0)
    state.set_tick(tick)
