"""Build the GLOW Windows installer.

    python installer/build.py

Needs the packages in requirements.txt, PyInstaller and pytest. Runs the tests,
freezes the app into dist/GLOW/ and, when Inno Setup 6 is installed, packs it
into dist/GLOW-Setup.exe.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
# read without importing anything of GLOW
VERSION = re.search(r'^VERSION = "([^"]+)"', (ROOT / "glowlib" / "__init__.py").read_text(encoding="utf-8"),
                    re.M).group(1)


# Qt parts GLOW never loads, under _internal: other Controls styles, QML modules and the
# DLLs their plugins pull in, software OpenGL (GLOW draws with Direct3D 11), Qt's TLS
# and OpenSSL, and Qt's translations except Spanish (the colour picker's buttons use them)
UNUSED = (
    *(f"PyQt6/Qt6/qml/{m}" for m in ("QtMultimedia", "QtPositioning", "QtQuick3D", "QtRemoteObjects",
                                      "QtSensors", "QtTest", "QtTextToSpeech", "QtWebChannel", "QtWebSockets",
                                      "QtQuick/Particles", "QtQuick/Timeline", "QtQuick/VectorImage",
                                      "QtQuick/NativeStyle")),
    *(f"PyQt6/Qt6/qml/QtQuick/Controls/{s}" for s in ("FluentWinUI3", "Fusion", "Imagine", "Material",
                                                       "Native", "Universal", "Windows", "designer")),
    *(f"PyQt6/Qt6/bin/{d}" for d in (
        "opengl32sw.dll", "Qt6Multimedia*.dll", "Qt6Positioning*.dll", "Qt6Quick3D*.dll",
        *(f"Qt6QuickControls2{s}*.dll" for s in ("FluentWinUI3", "Fusion", "Imagine", "Material",
                                                  "Native", "Universal", "Windows")),
        "Qt6QuickNativeStyle.dll", "Qt6QuickParticles.dll", "Qt6QuickTest.dll", "Qt6QuickTimeline*.dll",
        "Qt6QuickVectorImage*.dll", "Qt6RemoteObjects*.dll", "Qt6Sensors*.dll", "Qt6ShaderTools.dll",
        "Qt6SpatialAudio.dll", "Qt6Test.dll", "Qt6TextToSpeech.dll", "Qt6WebChannel*.dll",
        "Qt6WebSockets.dll")),
    "PyQt6/Qt6/plugins/tls", "PyQt6/Qt6/translations/*", "libssl-3-x64.dll", "libcrypto-3-x64.dll",
)


# never used by GLOW, yet PyInstaller's runtime hooks import them on every start: together
# they added ~300 ms to `GLOW.exe on`, which the agent hooks run on every message
EXCLUDE = ("setuptools", "pkg_resources", "multiprocessing")


def prune(app):
    inside = app / "_internal"
    for pattern in UNUSED:
        for path in inside.glob(pattern):
            if path.name.endswith("_es.qm"):
                continue
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()


def run(*cmd):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT)


def freeze(entry, name, dist, work):
    """PyInstaller onedir: starts at once, nothing unpacked to %TEMP% on every launch.

    No UPX: it can break Qt's DLLs and makes antivirus software suspicious.
    """
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--noconsole", "--noupx",
        "--name", name, "--icon", ROOT / "glow.ico",
        *(arg for module in EXCLUDE for arg in ("--exclude-module", module)),
        "--add-data", f"{ROOT / 'glow.ico'};.",
        "--add-data", f"{ROOT / 'ui'};ui", "--add-data", f"{ROOT / 'shaders' / '*.qsb'};shaders",
        "--distpath", dist, "--workpath", work, "--specpath", work, entry)
    prune(dist / name)


def main():
    run(sys.executable, "-m", "pytest", "-q", "tests")
    run(sys.executable, "-m", "glowlib.stereo")
    freeze(ROOT / "glow_app.py", "GLOW", DIST, ROOT / "build")
    iscc = shutil.which("iscc") or next((p for p in (
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Inno Setup 6/ISCC.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Inno Setup 6/ISCC.exe",
    ) if p.is_file()), None)
    if not iscc:
        sys.exit(f"App ready in {DIST / 'GLOW'}. Install Inno Setup 6 to build GLOW-Setup.exe.")
    run(iscc, f"/DAppVer={VERSION}", ROOT / "installer" / "glow.iss")
    print("Done:", DIST / "GLOW-Setup.exe")


if __name__ == "__main__":
    main()
