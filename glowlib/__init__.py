"""GLOW 2: screen-edge glow drawn by the GPU with Qt Quick."""
import sys
from pathlib import Path

VERSION = "2.0.0"   # single source: installer/build.py and the release tag read it
# ui/ and shaders/: next to the package, or unpacked by PyInstaller
RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
