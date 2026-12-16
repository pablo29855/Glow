"""GlowState holds the settings QML reads; FrameClock advances the glow once per frame.

Everything moves with absolute time (time.perf_counter): a dropped frame does not slow
the glow down, the next one lands where it should.

What changes every frame does not go through Python properties: FrameClock packs it into
one list and hands it to a ui/Clock.qml per display, which every layer of that display
reads. One call per display and frame instead of twenty per layer.
"""
import collections
import math
import time

from PyQt6.QtCore import QObject, Qt, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor
from PyQt6.QtQml import QQmlComponent

from . import RESOURCES
from .catalog import MODES

EMPTY_PULSE = (0.5, 99.0, 0.0, 0.0)  # pan, age, strength, tone: an unused slot
PULSE_LIFE = 2.0       # the shader ignores pulses older than this
DEMO_BEAT = 60 / 124   # with no music, a sample kick this often (stage, arena, storm need them)
DEMO_POWER = 0.6
MUSIC_EASE = 0.3       # seconds to bring the music reaction in or out
TRAVEL_LOOP = 100.0    # shader speeds are multiples of 0.01: every pattern closes here
MAX_DT = 0.1           # no jump after a stall or after sleep
CLOCK_QML = RESOURCES / "ui" / "Clock.qml"

# one property per shader setting, all announced by `looked`
LOOK = {"paletteCount": float, **{f"c{k}": QColor for k in range(6)},
        **dict.fromkeys(("spectrum", "saturation", "thickness", "surgeThickness", "falloff",
                         "peak", "whiteHot", "beatFloor", "beatDecay", "stereo"), float)}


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


def modes_of(cfg):
    """Shader MODE numbers of the animations that are on."""
    return [MODES.index(name) for name in cfg["MODES_ON"]]


def pack(time_, travel, sweep, siren, music, opacity, left, right, pulses):
    """The list a Clock.qml reads: see its `t`. pulses: (pan, age, strength, tone), up to 8."""
    t = [time_, travel, sweep, siren, music, opacity, *left[:3], 0.0, *right[:3], 0.0]
    for k in range(8):
        t.extend(pulses[k] if k < len(pulses) else EMPTY_PULSE)
    return t


def make_clock(engine):
    """A new ui/Clock.qml object in `engine`."""
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(CLOCK_QML)))
    hub = component.create()
    if hub is None:
        raise RuntimeError("; ".join(e.toString() for e in component.errors()))
    return hub


# a lively moment with music: what a thumbnail shows when it is not animated
STILL = pack(20.0, 3.0, 1.0, 0.3, 1.0, 1.0, (0.6, 0.5, 0.4), (0.6, 0.5, 0.4),
             [(0.5, 0.35, 1.0, 0.2), (0.2, 0.9, 0.7, 0.6)])


def _getter(name):
    return lambda self: self._v[name]


class GlowState(QObject):
    """Settings for QML, read-only. One signal for all of them: one each would multiply the work.

    `modes` has its own: a new list rebuilds the layers, so it must not change with every
    slider step.
    """

    looked = pyqtSignal()
    modesChanged = pyqtSignal()
    modes = pyqtProperty("QVariantList", fget=lambda self: self._modes, notify=modesChanged)
    for _name, _kind in LOOK.items():
        locals()[_name] = pyqtProperty(_kind, fget=_getter(_name), notify=looked)
    del _name, _kind

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self._v = look_of(cfg)
        self._modes = modes_of(cfg)

    def set_modes(self, modes):
        if modes != self._modes:
            self._modes = list(modes)
            self.modesChanged.emit()

    def set_look(self, values):
        self._v.update(values)
        self.looked.emit()


class FrameClock(QObject):
    """Advances the glow once per frame of the display with the most hertz (see attach).

    `main` is the Clock.qml of that display and of the settings window. Slower displays
    get their own (add_display), refreshed at their own rate so they never draw frames
    they cannot show.
    """

    def __init__(self, cfg, engine=None, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.start = self.last = time.perf_counter()
        self.travel = self.sweep = self.siren = 0.0
        self.music = self.opacity = self.beat = 0.0
        self.left, self.right = [0.0] * 3, [0.0] * 3   # bass, mid, treble per side, smoothed
        self.pulses = collections.deque(maxlen=8)      # (pan, born, strength, tone), newest first
        self.struck = 0                                # pulses so far: each gets its own tone
        self.demo_at = -1e9
        self.wanted = False    # the agent is working
        self.live = False      # «Ver en mis pantallas» in the settings window
        self.preview_music = True   # settings preview: as with music (True) or as for the agent
        self.playing = False   # what we hear counts as music (updated by step)
        self.listener = None   # glowlib.audio.Listener once music is on
        self.test = None       # glowlib.audio.SideTest: replaces the music while it runs
        self.window = None
        self.pace = 0.0        # seconds per frame of an attached window that does not wait for vsync
        self.due = 0.0         # when that window's next frame is due
        self.t = pack(0, 0, 0, 0, 0, 0, (0,) * 3, (0,) * 3, ())
        self.engine = engine
        self.main = make_clock(engine) if engine is not None else None
        self.preview = make_clock(engine) if engine is not None else None   # the settings window's
        self.still = make_clock(engine) if engine is not None else None     # a fixed moment, for thumbnails
        if self.still is not None:
            self.still.setProperty("t", STILL)
        self.displays = []     # [Clock.qml, seconds per frame, next due]
        self.cost = collections.deque(maxlen=1200)     # step() seconds, for the p95 check
        self._late = QTimer(self, singleShot=True, timerType=Qt.TimerType.PreciseTimer, timeout=self._wake)

    @property
    def idle(self):
        return self.opacity <= 0.0 and not self.on

    @property
    def on(self):
        """Someone wants the glow: the agent, the preview, the side test or music playing.

        Asks the listener itself, not `playing`: that one only moves while frames are drawn.
        """
        c = self.cfg
        return c["ENABLED"] and ((c["AGENT"] and self.wanted) or self.live or self.test is not None
                                 or (c["MUSIC"] and self.listener is not None and self.listener.playing))

    @property
    def interval(self):
        """Seconds per frame: the REFRESH cap or the window's pace, the slower one; 0 follows vsync."""
        refresh = self.cfg["REFRESH"]
        return max(self.pace, 0.0 if refresh == "auto" else 1.0 / int(refresh))

    def add_display(self, hertz):
        """A Clock.qml for a display that shows `hertz` frames a second."""
        hub = make_clock(self.engine)
        hub.setProperty("t", self.t)
        self.displays.append([hub, 1.0 / hertz, 0.0])
        return hub

    def drop_displays(self):
        for hub, _, _ in self.displays:
            hub.deleteLater()
        self.displays = []

    def attach(self, window, pace=0.0):
        """Step once per frame of `window`, and keep its frames coming. None stops the clock.

        afterAnimating comes on the GUI thread right before the frame is synchronised, so
        what step() sets lands in that same frame. Stepping after frameSwapped instead
        lands one frame late and the window ends up drawing every other vsync.

        pace: seconds per frame for windows that do not wait for vsync (the strips). A
        timer then steps on a grid of that rate, and each step draws one frame of every
        strip. Stepping from their own frames would draw each change twice.
        """
        if self.window is not None and not self.pace:
            self.window.afterAnimating.disconnect(self._frame)
        self._late.stop()
        self.window = window
        self.pace = pace if window is not None else 0.0
        if self.pace:
            self._wake()
        elif window is not None:
            window.afterAnimating.connect(self._frame)
            window.update()

    def _frame(self):
        self.step()
        if self.window is None or self._late.isActive():
            return
        if self.interval:
            # a pace or a REFRESH cap: the next frame when it is due (step lets it in 2 ms early)
            self._late.start(max(0, int((self.due - time.perf_counter()) * 1000)))
        else:
            self.window.update()   # vsync paces the next frame

    def _wake(self):
        if self.window is None:
            return
        if self.pace:
            self.step()
            self._late.start(max(0, int((self.due - time.perf_counter()) * 1000)))
        else:
            self.window.update()

    def hear(self, now):
        """(left, right, onsets) of the side test or the music; silence when neither plays."""
        source = self.test or self.listener
        self.playing = source is not None and source.playing
        if not self.playing:
            return (0.0,) * 3, (0.0,) * 3, []
        left, right, onsets = source.hear(now)
        # plain floats: numpy scalars would reach QML as opaque objects, not numbers
        return [float(v) for v in left], [float(v) for v in right], onsets

    @pyqtSlot()
    def step(self, now=None):
        now = time.perf_counter() if now is None else now
        if self.interval:
            if now < self.due - 0.002:
                return   # paced or capped: before its turn (_frame asks for the frame when due)
            # a grid of that rate: a late frame does not push the next one back
            self.due = self.due + self.interval if self.due + self.interval > now else now + self.interval
        began = time.perf_counter()
        dt = min(MAX_DT, max(0.0, now - self.last))
        self.last = now
        c = self.cfg

        raw_left, raw_right, onsets = self.hear(now)
        target = 1.0 if self.on else 0.0
        fade = dt / c["FADE_SECONDS"]
        self.opacity = min(target, self.opacity + fade) if self.opacity < target else max(target, self.opacity - fade)
        ease = dt / MUSIC_EASE
        self.music = min(1.0, self.music + ease) if self.playing else max(0.0, self.music - ease)

        # each side follows its own bands: fast attack, slower release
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
        if not self.playing and now - self.demo_at >= DEMO_BEAT:
            self.demo_at = now
            self.pulse(0.5, now, DEMO_POWER)

        self.travel = (self.travel + dt * c["SPEED"] * (1 + c["BEAT_SPEED"] * self.beat
                                                        + c["TREBLE_SPEED"] * treble)) % TRAVEL_LOOP
        self.sweep = (self.sweep + dt * (1.1 + 2.5 * mid + 1.5 * bass)) % (2 * math.pi)
        self.siren = (self.siren + dt * (1.2 + 0.6 * self.music)) % 1.0
        while self.pulses and now - self.pulses[-1][1] > PULSE_LIFE:
            self.pulses.pop()

        self.t = pack((now - self.start) % 3600, self.travel, self.sweep, self.siren, self.music,
                      self.opacity, self.left, self.right,
                      [(pan, now - born, strength, tone) for pan, born, strength, tone in self.pulses])
        if self.main is not None:
            self.main.setProperty("t", self.t)
            # the preview shows the look whether the glow is on or not
            seen = list(self.t)
            seen[5] = 1.0
            if not self.preview_music:
                seen[4:14] = [0.0] * 10
            self.preview.setProperty("t", seen)
        for display in self.displays:
            hub, every, due = display
            if now >= due - 0.002:   # on a grid of its own rate: 60 Hz stays 60 Hz on average
                hub.setProperty("t", self.t)
                display[2] = due + every if due + every > now else now + every
        self.cost.append(time.perf_counter() - began)

    def pulse(self, pan, born, strength):
        self.pulses.appendleft((pan, born, strength, self.struck * 0.382 % 1.0))
        self.struck += 1
