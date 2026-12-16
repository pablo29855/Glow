"""GLOW 2: screen-edge glow drawn by the GPU with Qt Quick.

Only cheap imports here: glow_app.py reads these constants for `GLOW.exe on|off|quit`,
which the agent hooks run on every message.
"""
import os
import sys
import tempfile
from pathlib import Path

# before numpy loads: OpenBLAS reserves buffers for every core (~490 MB of private memory
# on 16 threads) and GLOW does no linear algebra; the FFT does not use it
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

VERSION = "2.0.0"   # single source: installer/build.py and the release tag read it
FROZEN = getattr(sys, "frozen", False)   # built into GLOW.exe by PyInstaller
# ui/, shaders/ and glow.ico: next to the package, or unpacked by PyInstaller
RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
# glow.json and glow_profiles.json: next to GLOW.exe, as in 1.x
DATA_DIR = Path(sys.executable).parent if FROZEN else RESOURCES
PORT = 50573        # the running GLOW listens here; 1.x held it as its single-instance guard
WORDS = ("show", "on", "off", "quit")   # all it accepts on PORT
SENTINEL = os.path.join(tempfile.gettempdir(), "openclaw-glow.on")   # exists while the agent works


def command(*args):
    """argv that runs GLOW with `args`, without a console window."""
    if FROZEN:
        return [sys.executable, *args]
    exe = Path(sys.executable).with_name("pythonw.exe")
    return [str(exe if exe.exists() else sys.executable), str(RESOURCES / "glow_app.py"), *args]
