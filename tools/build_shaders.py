"""Compile shaders/glow.frag into one .qsb per animation (MODE 0..13, the order of MODES).

    .venv-dev/Scripts/python tools/build_shaders.py

Needs pyside6-qsb from requirements-dev.txt and, to store Direct3D bytecode, fxc.exe
from the Windows SDK. The .qsb files are committed, so neither the user nor PyInstaller
needs the tools.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHADERS = ROOT / "shaders"
MODE_COUNT = 14


def find_fxc():
    kits = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Windows Kits/10/bin"
    found = sorted(kits.glob("10.*/x64/fxc.exe"))
    return shutil.which("fxc") or (str(found[-1]) if found else None)


def main():
    qsb = shutil.which("pyside6-qsb", path=str(Path(sys.executable).parent)) or shutil.which("pyside6-qsb")
    if not qsb:
        sys.exit("pyside6-qsb not found: run this with the Python of the environment from requirements-dev.txt")
    # DXBC instead of HLSL source: Direct3D would compile HLSL on the user's PC when the
    # glow first shows, freezing the app ~100 ms per animation
    fxc = find_fxc()
    if not fxc:
        sys.exit("fxc.exe not found: install the Windows 10/11 SDK")
    env = dict(os.environ, PATH=str(Path(fxc).parent) + os.pathsep + os.environ["PATH"])
    for n in range(MODE_COUNT):
        out = SHADERS / f"glow_{n}.frag.qsb"
        subprocess.run([qsb, "--qt6", "-c", "-D", f"MODE={n}", "-o", str(out), str(SHADERS / "glow.frag")],
                       check=True, env=env)
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
