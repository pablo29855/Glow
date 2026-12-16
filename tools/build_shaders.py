"""Compile shaders/glow.frag into one .qsb per animation (MODE 0..13, the order of MODES).

    .venv-dev/Scripts/python tools/build_shaders.py

Needs pyside6-qsb from requirements-dev.txt. The .qsb files are committed, so neither
the user nor PyInstaller needs the tool.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHADERS = ROOT / "shaders"
MODE_COUNT = 14


def main():
    qsb = shutil.which("pyside6-qsb") or shutil.which("pyside6-qsb", path=str(Path(sys.executable).parent))
    if not qsb:
        sys.exit("pyside6-qsb not found: run this with the Python of the environment from requirements-dev.txt")
    for n in range(MODE_COUNT):
        out = SHADERS / f"glow_{n}.frag.qsb"
        subprocess.run([qsb, "--qt6", "-D", f"MODE={n}", "-o", str(out), str(SHADERS / "glow.frag")], check=True)
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
