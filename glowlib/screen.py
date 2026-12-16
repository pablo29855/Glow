"""What is on screen: the displays, and the live colours and flashes of what you watch."""
import ctypes
import ctypes.wintypes as w
import threading
import time

import numpy as np

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

MONITORENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_int, w.HMONITOR, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)
user32.EnumDisplayMonitors.argtypes = [w.HDC, ctypes.c_void_p, MONITORENUMPROC, w.LPARAM]
user32.GetDC.restype = w.HDC
user32.GetDC.argtypes = [w.HWND]
user32.ReleaseDC.argtypes = [w.HWND, w.HDC]
user32.GetForegroundWindow.restype = w.HWND
user32.GetWindow.restype = w.HWND
user32.GetWindow.argtypes = [w.HWND, w.UINT]
user32.IsWindowVisible.argtypes = [w.HWND]
user32.IsIconic.argtypes = [w.HWND]
user32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
user32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
gdi32.CreateCompatibleDC.restype = w.HDC
gdi32.CreateCompatibleDC.argtypes = [w.HDC]
gdi32.CreateCompatibleBitmap.restype = w.HANDLE
gdi32.CreateCompatibleBitmap.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype = w.HANDLE
gdi32.SelectObject.argtypes = [w.HDC, w.HANDLE]
gdi32.SetStretchBltMode.argtypes = [w.HDC, ctypes.c_int]
gdi32.StretchBlt.argtypes = [w.HDC] + [ctypes.c_int] * 4 + [w.HDC] + [ctypes.c_int] * 4 + [w.DWORD]
gdi32.GetDIBits.argtypes = [w.HDC, w.HANDLE, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT]
gdi32.DeleteObject.argtypes = [w.HANDLE]
gdi32.DeleteDC.argtypes = [w.HDC]

SCREEN_FPS = 10          # snapshots per second; each costs ~8 ms of CPU
SCREEN_SIZE = (128, 72)  # snapshot resolution: plenty for colour statistics
SCREEN_SLOTS = 4         # colours taken from the picture, shared out by how much each shows
SCREEN_BLEND = 0.3       # per snapshot: how far the colours move towards the new picture
FLASH_RISE = 0.12        # jump in the share of near-white pixels that counts as a flash
FLASH_GAP = 0.2          # seconds before another flash can fire
WINDOW_TITLE = "GLOW"    # the settings window: never the picture we take colours from


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", w.DWORD), ("biWidth", w.LONG), ("biHeight", w.LONG),
        ("biPlanes", w.WORD), ("biBitCount", w.WORD), ("biCompression", w.DWORD),
        ("biSizeImage", w.DWORD), ("biXPelsPerMeter", w.LONG),
        ("biYPelsPerMeter", w.LONG), ("biClrUsed", w.DWORD), ("biClrImportant", w.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", w.DWORD * 3)]


def displays():
    """Every display as (x, y, width, height) in physical pixels, left to right."""
    found = []

    def collect(hmon, hdc, rect, param):
        r = rect.contents
        found.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return 1

    user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(collect), 0)
    if not found:  # no enumeration (rare); fall back to the primary display
        found.append((0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)))
    return sorted(found, key=lambda r: (r[0], r[1]))


def watched_rect(source):
    """Screen rectangle of what you are watching, or None when there is nothing.

    Source 0 is the window in front. When that is GLOW's own settings window the one
    right behind it is taken instead: that is what you were watching while you tune the look.
    """
    if source:
        screens = displays()
        return screens[min(source, len(screens)) - 1]
    hwnd = user32.GetForegroundWindow()
    title = ctypes.create_unicode_buffer(64)
    rect = w.RECT()
    while hwnd:
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            user32.GetWindowTextW(hwnd, title, 64)
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            width, height = rect.right - rect.left, rect.bottom - rect.top
            if title.value and title.value.upper() != WINDOW_TITLE and width >= 200 and height >= 150:
                return rect.left, rect.top, width, height
        hwnd = user32.GetWindow(hwnd, 2)  # GW_HWNDNEXT: next window down the z-order
    return None


def grab(rect, size=SCREEN_SIZE, inset=0):
    """Small BGRA snapshot (h, w, 4) of a screen rectangle.

    inset: physical pixels left out on every side, so the glow on the screen edges never
    ends up in the picture it takes its colours from.
    """
    x, y, width, height = rect
    if inset and width > 4 * inset and height > 4 * inset:
        x, y, width, height = x + inset, y + inset, width - 2 * inset, height - 2 * inset
    sw, sh = size
    screen = user32.GetDC(None)
    dc = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, sw, sh)
    old = gdi32.SelectObject(dc, bitmap)
    try:
        gdi32.SetStretchBltMode(dc, 3)  # COLORONCOLOR: point samples, cheapest
        gdi32.StretchBlt(dc, 0, 0, sw, sh, screen, x, y, width, height, 0x00CC0020)  # SRCCOPY
        bmi = BITMAPINFO()
        hdr = bmi.bmiHeader
        hdr.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        hdr.biWidth, hdr.biHeight, hdr.biPlanes, hdr.biBitCount = sw, -sh, 1, 32
        pixels = np.zeros((sh, sw, 4), np.uint8)
        gdi32.GetDIBits(dc, bitmap, 0, sh, pixels.ctypes.data, ctypes.byref(bmi), 0)
        return pixels
    finally:
        gdi32.SelectObject(dc, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(dc)
        user32.ReleaseDC(None, screen)


def screen_colours(pixels, slots=SCREEN_SLOTS):
    """The picture's vivid colours as (slots, 3) BGR at full brightness, or None.

    Lasers, LED walls and stage lights are what count, so every pixel votes for its hue
    weighted by how saturated and bright it is; the dark crowd and grey haze barely count.
    The strongest hues share the slots by how much of the picture they cover, ordered by
    hue so a slot keeps roughly the same colour from one snapshot to the next. A grey or
    dark picture returns None: the last colours are kept rather than fading to grey.
    """
    bgr = pixels[..., :3].reshape(-1, 3).astype(np.float32) / 255.0
    hi, lo = bgr.max(axis=1), bgr.min(axis=1)
    chroma = hi - lo
    weight = (chroma / np.maximum(hi, 1e-6)) ** 2 * hi * (hi > 0.12)
    if weight.sum() < 0.004 * len(bgr):
        return None
    b, g, r = bgr.T
    c = np.maximum(chroma, 1e-6)
    hue = np.select([hi == r, hi == g], [((g - b) / c) % 6.0, (b - r) / c + 2.0], (r - g) / c + 4.0) / 6.0
    bins = (hue * 12).astype(np.intp) % 12        # 30 degrees of hue each
    votes = np.bincount(bins, weight, 12)
    # a peak is a bin at least as strong as both neighbours, with a real share
    peaks = [i for i in range(12) if votes[i] >= votes[i - 1] and votes[i] >= votes[(i + 1) % 12]
             and votes[i] > 0.08 * votes.sum()]
    peaks = sorted(peaks, key=lambda i: -votes[i])[:slots]
    # slots handed out by share, largest remainder first
    share = votes[peaks] / votes[peaks].sum() * slots
    count = np.floor(share).astype(int)
    for i in np.argsort(count - share)[:slots - count.sum()]:
        count[i] += 1
    out = []
    for i in sorted(range(len(peaks)), key=lambda i: peaks[i]):
        mine = bins == peaks[i]
        colour = (bgr[mine] * weight[mine, None]).sum(axis=0) / weight[mine].sum()
        out += [colour / max(colour.max(), 1e-6)] * count[i]
    return np.array(out, np.float32)


class Eye:
    """Watches the screen: live colours for COLOUR_MODE "screen", and flashes.

    Runs on its own thread (a snapshot waits ~25 ms on the compositor) and only while
    `active` is set, so it costs nothing when the glow is off or uses other colours.
    The frame clock reads plain values: one frame late is invisible.
    """

    def __init__(self, cfg, capture=True):
        self.cfg = cfg
        self.active = False
        self.inset = 0        # glow depth to leave out of the snapshot (see grab)
        self.colours = None   # live (SCREEN_SLOTS, 3) BGR; None = none yet
        self.version = 0      # bumped whenever the colours move
        self.flashes = 0      # flash counter: the clock fires on each new one
        self._bright = None   # running share of near-white pixels
        self._struck = -1e9
        if capture:
            threading.Thread(target=self._run, daemon=True, name="eye").start()

    def hex_colours(self):
        """The live colours as "#rrggbb", or None."""
        c = self.colours
        if c is None:
            return None
        return ["#%02x%02x%02x" % tuple(int(round(v * 255)) for v in bgr[::-1]) for bgr in c]

    def look(self, pixels, now):
        """Take one snapshot into account."""
        new = screen_colours(pixels)
        if new is not None:
            old = self.colours
            self.colours = new if old is None else old + (new - old) * SCREEN_BLEND
            self.version += 1
        # strobes and pyro turn a big part of the picture near white at once
        bright = float(np.mean(pixels[..., :3].min(axis=-1) > 200))
        if (self._bright is not None and bright - self._bright > FLASH_RISE
                and now - self._struck >= FLASH_GAP):
            self.flashes += 1
            self._struck = now
        self._bright = bright if self._bright is None else self._bright + (bright - self._bright) * 0.3

    def _run(self):
        while True:
            started = time.perf_counter()
            if self.active:
                try:
                    rect = watched_rect(self.cfg["SCREEN_SOURCE"])
                    if rect:
                        self.look(grab(rect, inset=self.inset), started)
                except Exception:
                    pass  # a window closing mid-snapshot; try again next time
            else:
                self._bright = None  # a stale level would fake a flash on return
            time.sleep(max(0.05, 1.0 / SCREEN_FPS - (time.perf_counter() - started)))
