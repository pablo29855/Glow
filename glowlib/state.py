"""GlowState is what QML reads; FrameClock advances it once per displayed frame.

Everything moves with absolute time (time.perf_counter): a dropped frame does not slow
the glow down, the next one lands where it should.
"""
import collections
import math
import time

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QVector4D

EMPTY_PULSE = (0.5, 99.0, 0.0, 0.0)  # pan, age, strength, tone: an unused slot
PULSE_LIFE = 2.0       # the shader ignores pulses older than this
DEMO_BEAT = 60 / 124   # with no music, a sample kick this often (stage, arena, storm need them)
DEMO_POWER = 0.6
MUSIC_EASE = 0.3       # seconds to bring the music reaction in or out
TRAVEL_LOOP = 100.0    # shader speeds are multiples of 0.01: every pattern closes here
MAX_DT = 0.1           # no jump after a stall or after sleep

# one property per shader uniform; looked when a setting changes, ticked every frame
LOOK = {"paletteCount": float, **{f"c{k}": QColor for k in range(6)},
        **dict.fromkeys(("spectrum", "saturation", "thickness", "surgeThickness", "falloff",
                         "peak", "whiteHot", "beatFloor", "beatDecay", "stereo"), float)}
TICK = {**dict.fromkeys(("time", "travel", "sweep", "siren", "music", "glowOpacity"), float),
        "bandsL": QVector4D, "bandsR": QVector4D, **{f"p{k}": QVector4D for k in range(8)}}


def look_of(cfg, screen=None):
    """The shader settings of a config: what GlowLayer reads from `look`.

    screen: live "#rrggbb" colours for COLOUR_MODE "screen" (the palette until there are some).
    """
    mode = cfg["COLOUR_MODE"]
    if mode == "screen" and screen:
        stops = screen
    elif mode == "single":
        stops = cfg["PALETTE"][:1]
    else:
        stops = cfg["PALETTE"]
    look = {"paletteCount": float(len(stops)), "spectrum": float(mode == "spectrum"),
            "saturation": float(cfg["SATURATION"]), "thickness": float(cfg["THICKNESS"]),
            "surgeThickness": float(max(cfg["SURGE_THICKNESS"], cfg["THICKNESS"])),
            "falloff": float(cfg["FALLOFF"]), "peak": float(cfg["PEAK_ALPHA"]),
            "whiteHot": float(cfg["WHITE_HOT"]), "beatFloor": float(cfg["BEAT_FLOOR"]),
            "beatDecay": float(cfg["BEAT_DECAY"]), "stereo": float(cfg["STEREO"])}
    look.update({f"c{k}": QColor(stops[k % len(stops)]) for k in range(6)})
    return look


def _getter(name):
    return lambda self: self._v[name]


class GlowState(QObject):
    """Read-only for QML. Two signals and no more: one per property would multiply the work."""

    looked = pyqtSignal()
    ticked = pyqtSignal()
    for _name, _kind in LOOK.items():
        locals()[_name] = pyqtProperty(_kind, fget=_getter(_name), notify=looked)
    for _name, _kind in TICK.items():
        locals()[_name] = pyqtProperty(_kind, fget=_getter(_name), notify=ticked)
    del _name, _kind

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self._v = {k: QVector4D(*EMPTY_PULSE) for k in TICK if k.startswith("p")}
        self._v.update(dict.fromkeys(("time", "travel", "sweep", "siren", "music", "glowOpacity"), 0.0))
        self._v.update(bandsL=QVector4D(), bandsR=QVector4D())
        self._v.update(look_of(cfg))

    def set_look(self, values):
        self._v.update(values)
        self.looked.emit()

    def set_tick(self, values):
        self._v.update(values)
        self.ticked.emit()


class FrameClock(QObject):
    """Advances GlowState once per frame of the display with the most hertz (see attach)."""

    def __init__(self, cfg, state, parent=None):
        super().__init__(parent)
        self.cfg, self.state = cfg, state
        self.start = self.last = time.perf_counter()
        self.travel = self.sweep = self.siren = 0.0
        self.music = self.opacity = self.beat = 0.0
        self.left, self.right = [0.0] * 3, [0.0] * 3   # bass, mid, treble per side, smoothed
        self.pulses = collections.deque(maxlen=8)      # (pan, born, strength, tone), newest first
        self.struck = 0                                # pulses so far: each gets its own tone
        self.demo_at = -1e9
        self.wanted = False    # agent, music or preview: someone wants the glow on
        self.playing = False   # the listener hears music
        self.listener = None   # glowlib.audio.Listener once music is on
        self.interval = 0.0    # REFRESH cap in seconds; 0 follows the display
        self.window = None
        self.cost = collections.deque(maxlen=1200)     # step() seconds, for the p95 check
        self._late = QTimer(self, singleShot=True, timerType=Qt.TimerType.PreciseTimer, timeout=self.step)

    @property
    def idle(self):
        return self.opacity <= 0.0 and not (self.cfg["ENABLED"] and self.wanted)

    def attach(self, window):
        """Step after every frame `window` shows. None stops the clock."""
        if self.window is not None:
            self.window.frameSwapped.disconnect(self.step)
        self.window = window
        if window is not None:
            # queued: step() runs in the next turn of the event loop, never inside the swap
            window.frameSwapped.connect(self.step, Qt.ConnectionType.QueuedConnection)
            self.step()

    def hear(self):
        """(left, right, onsets) from the listener; silence when there is none."""
        if self.listener is None or not self.playing:
            return (0.0,) * 3, (0.0,) * 3, []
        return self.listener.left, self.listener.right, self.listener.take()

    @pyqtSlot()
    def step(self, now=None):
        now = time.perf_counter() if now is None else now
        if self.interval and now - self.last < self.interval - 0.002:
            # manual 60 or 30: skip this frame, but keep the loop alive
            self._late.start(max(1, round((self.interval - (now - self.last)) * 1000)))
            return
        began = time.perf_counter()
        dt = min(MAX_DT, max(0.0, now - self.last))
        self.last = now
        c = self.cfg

        target = 1.0 if c["ENABLED"] and self.wanted else 0.0
        fade = dt / c["FADE_SECONDS"]
        self.opacity = min(target, self.opacity + fade) if self.opacity < target else max(target, self.opacity - fade)
        ease = dt / MUSIC_EASE
        self.music = min(1.0, self.music + ease) if self.playing else max(0.0, self.music - ease)

        # each side follows its own bands: fast attack, slower release
        raw_left, raw_right, onsets = self.hear()
        up, down = 1.0 - math.exp(-dt / c["ATTACK"]), 1.0 - math.exp(-dt / c["RELEASE"])
        for b in range(3):
            mid = (raw_left[b] + raw_right[b]) / 2
            for env, raw in ((self.left, mid + (raw_left[b] - mid) * c["STEREO"]),
                             (self.right, mid + (raw_right[b] - mid) * c["STEREO"])):
                env[b] += (raw - env[b]) * (up if raw > env[b] else down)
        bass, mid, treble = (max(l, r) for l, r in zip(self.left, self.right))

        self.beat = max(0.0, self.beat - dt * c["BEAT_DECAY"])
        for hit in onsets:
            # pan as heard; the shader applies STEREO in panGain
            self.pulse(0.5 + 0.5 * hit.pan, hit.at, hit.power)
            if hit.band == 0:
                self.beat = 1.0
                self.travel += c["KICK_JUMP"] / 0.3 * (c["SPEED"] > 0)   # SPEED 0 freezes it
        if self.music < 0.5 and now - self.demo_at >= DEMO_BEAT:
            self.demo_at = now
            self.pulse(0.5, now, DEMO_POWER)

        self.travel = (self.travel + dt * c["SPEED"] * (1 + c["BEAT_SPEED"] * self.beat
                                                        + c["TREBLE_SPEED"] * treble)) % TRAVEL_LOOP
        self.sweep = (self.sweep + dt * (1.1 + 2.5 * mid + 1.5 * bass)) % (2 * math.pi)
        self.siren = (self.siren + dt * (1.2 + 0.6 * self.music)) % 1.0
        while self.pulses and now - self.pulses[-1][1] > PULSE_LIFE:
            self.pulses.pop()

        tick = {"time": (now - self.start) % 3600, "travel": self.travel, "sweep": self.sweep,
                "siren": self.siren, "music": self.music, "glowOpacity": self.opacity,
                "bandsL": QVector4D(*self.left, 0.0), "bandsR": QVector4D(*self.right, 0.0)}
        for k in range(8):
            if k < len(self.pulses):
                pan, born, strength, tone = self.pulses[k]
                tick[f"p{k}"] = QVector4D(pan, now - born, strength, tone)
            else:
                tick[f"p{k}"] = QVector4D(*EMPTY_PULSE)
        self.state.set_tick(tick)
        self.cost.append(time.perf_counter() - began)

    def pulse(self, pan, born, strength):
        self.pulses.appendleft((pan, born, strength, self.struck * 0.382 % 1.0))
        self.struck += 1
