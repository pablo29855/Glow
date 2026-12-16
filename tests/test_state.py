"""FrameClock and look_of without drawing anything."""
import collections

import glowrender  # noqa: F401  (QGuiApplication and sys.path)
from glowlib import config
from glowlib.state import DEMO_BEAT, FrameClock, look_of


def clock(**changes):
    cfg = config.apply_config(config.defaults(), changes)
    c = FrameClock(cfg)
    c.last = 0.0
    return c


def test_fades_in_and_out_with_absolute_time():
    c = clock(FADE_SECONDS=0.5)
    c.wanted = True
    for k in range(1, 31):
        c.step(k / 60)
    assert c.opacity == 1.0
    c.wanted = False
    for k in range(1, 16):
        c.step(0.5 + k / 60)
    assert 0.45 < c.opacity < 0.55
    c.step(0.5 + 0.25 + 5.0)          # back from sleep: one 0.1 s step, not a jump
    assert c.opacity > 0.0 and not c.idle
    for k in range(1, 31):
        c.step(5.75 + k / 60)
    assert c.opacity == 0.0 and c.idle


def test_sample_kicks_without_music():
    c = clock()
    for k in range(1, 6 * 60 + 1):
        c.step(k / 60)
    born = sorted(p[1] for p in c.pulses)
    assert len(born) >= 4 and all(abs(b - a - DEMO_BEAT) < 1 / 60 + 1e-9 for a, b in zip(born, born[1:]))
    assert all(p[0] == 0.5 and p[2] == 0.6 for p in c.pulses)


def test_kick_whips_the_pattern_and_pulses_fill_the_slots():
    Onset = collections.namedtuple("Onset", "band pan power at")

    class Ear:
        left = right = (0.9, 0.5, 0.2)

        def __init__(self):
            self.hits = []

        playing = True

        def hear(self, now):
            hits, self.hits = self.hits, []
            return self.left, self.right, hits

    c = clock(KICK_JUMP=0.06, SPEED=0.0)
    c.listener = Ear()
    c.step(0.01)
    before = c.travel
    c.listener.hits = [Onset(0, -1.0, 1.0, 0.01), Onset(2, 1.0, 0.45, 0.01)]
    c.step(0.02)
    assert c.travel == before, "SPEED 0 freezes the pattern, kicks included"
    c.cfg["SPEED"] = 1.0
    c.listener.hits = [Onset(0, 0.0, 1.0, 0.02)]
    c.step(0.03)
    assert abs(c.travel - before - 0.06 / 0.3 - 0.01 * (1 + 2.5 + 1.5 * 0.2)) < 0.05
    pans = [p[0] for p in c.pulses]
    assert pans[:3] == [0.5, 1.0, 0.0], "newest first, pan 0..1 as heard"
    assert c.beat == 1.0


def test_refresh_cap_drops_early_frames():
    c = clock()
    c.cfg["REFRESH"] = "30"
    c.step(1 / 30)
    t = c.t
    c.step(1 / 30 + 1 / 144)
    assert c.t is t, "a 144 Hz frame inside the 30 Hz interval is skipped"
    c.step(2 / 30)
    assert c.t is not t


def test_pace_holds_the_rate_on_average():
    """Strips do not wait for vsync: the clock steps them on a grid of the display's rate."""
    from PyQt6.QtQuick import QQuickWindow
    c = clock()
    window = QQuickWindow()
    c.attach(window, 1 / 144)
    assert c._late.isActive(), "a timer paces the strips"
    assert c.interval == 1 / 144
    c.cfg["REFRESH"] = "60"
    assert c.interval == 1 / 60, "a REFRESH cap slower than the pace wins"
    c.cfg["REFRESH"] = "auto"
    every = 1 / 144
    c.due = 0.0
    c.step(10.0)
    t = c.t
    c.step(10.0 + every * 0.2)
    assert c.t is t, "a frame before its turn is skipped"
    c.step(10.0 + every + 0.0015)
    c.step(10.0 + 2 * every - 0.001)
    assert c.t is not t, "a frame a little early is let in"
    assert abs(c.due - (10.0 + 3 * every)) < 1e-9, "a late frame does not push the grid back"
    c.attach(None)
    assert c.pace == 0.0 and c.interval == 0.0


def test_travel_closes_at_100():
    c = clock(SPEED=3.0)
    for k in range(1, 4000):
        c.step(k / 10)
    assert 0.0 <= c.travel < 100.0


def test_look_of_colour_modes():
    cfg = config.apply_config(config.defaults(), {"PALETTE": ["#ff0000", "#00ff00"], "COLOUR_MODE": "single",
                                                  "THICKNESS": 120, "SURGE_THICKNESS": 60})
    look = look_of(cfg)
    assert look["paletteCount"] == 1 and look["c5"].name() == "#ff0000"
    assert look["thickness"] == 60 and look["surgeThickness"] == 60, "a hit reaches at least the resting depth"
    cfg["COLOUR_MODE"] = "palette"
    assert look_of(cfg)["paletteCount"] == 2 and look_of(cfg)["c3"].name() == "#00ff00"
    cfg["COLOUR_MODE"] = "screen"
    assert look_of(cfg, ["#112233"] * 4)["c0"].name() == "#112233"
    assert look_of(cfg)["paletteCount"] == 2, "no picture yet: the palette"
