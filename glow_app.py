"""Entry point of GLOW.exe.

    GLOW.exe                  open the settings window (starts GLOW if needed)
    GLOW.exe daemon           start GLOW in the tray, no window (sign-in)
    GLOW.exe on|off           the agent started or stopped working (Claude Code hooks)
    GLOW.exe quit             close GLOW, 2.x or 1.x (the installer runs it)

The hooks run on every message, so on/off/quit never import Qt or numpy: they touch
the agent's file and tell the running GLOW through its port.
"""
import os
import socket
import sys

from glowlib import PORT, SENTINEL, command


def tell(word):
    """True when a running GLOW took `word`."""
    if not running():
        return False   # a refused connection costs ~1 s on Windows; a bind probe nothing
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1.0) as s:
            s.sendall(word.encode("ascii"))
        return True
    except OSError:
        return False


def running():
    probe = socket.socket()
    try:
        probe.bind(("127.0.0.1", PORT))
    except OSError:
        return True
    finally:
        probe.close()
    return False


def close_old():
    """A 1.x overlay is a window of class OpenClawGlowOverlay: WM_DESTROY ends it."""
    import ctypes
    import time
    user32 = ctypes.windll.user32
    while True:
        hwnd = user32.FindWindowW("OpenClawGlowOverlay", None)
        if not hwnd:
            return
        user32.PostMessageW(hwnd, 0x0002, 0, 0)
        time.sleep(0.3)
        if user32.FindWindowW("OpenClawGlowOverlay", None) == hwnd:
            return   # it did not go: do not loop forever


def main():
    word = sys.argv[1] if len(sys.argv) > 1 else "show"
    if word == "on":
        open(SENTINEL, "w").close()
    elif word in ("off", "quit"):
        try:
            os.remove(SENTINEL)
        except FileNotFoundError:
            pass
    if word == "quit":
        import time
        if tell("quit"):
            for _ in range(50):   # the installer replaces the files next: wait until it is gone
                if not running():
                    break
                time.sleep(0.1)
        close_old()
        return
    if word == "show":
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)   # ASFW_ANY: its window may come forward
    if word in ("show", "on", "off") and tell(word):
        return
    if word == "off":
        return   # nothing running, nothing to switch off
    if word == "on":
        # GLOW starts on its own: the hook returns at once
        import subprocess
        subprocess.Popen(command("daemon"), creationflags=0x00000008 | 0x08000000, close_fds=True)
        return
    from glowlib import app
    if not app.main(show=word == "show") and word == "show":
        tell("show")   # another GLOW won the race for the port


if __name__ == "__main__":
    main()
    os._exit(0)   # no interpreter teardown: the hooks wait for this process on every message
