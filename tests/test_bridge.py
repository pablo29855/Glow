"""Backend: what the settings window can and cannot do to the config."""
from PyQt6.QtTest import QTest

import glowrender  # noqa: F401  (QGuiApplication and sys.path)
from glowlib import config
from glowlib.bridge import Backend, SONG
from glowlib.state import FrameClock, GlowState


class App:
    def __init__(self):
        self.changed = []

    def settings_changed(self, keys):
        self.changed.append(keys)

    def identify(self, source):
        self.changed.append({"identify": source})

    def autostart(self, on=None):
        return bool(on)


def backend(profiles=None):
    cfg = config.defaults()
    saved, stored = [], []
    b = Backend(cfg, GlowState(cfg), FrameClock(cfg), app=App(), save=lambda c: saved.append(dict(c)),
                profiles=profiles, store_profiles=lambda p: stored.append(dict(p)))
    return b, saved, stored


def test_thicker_rest_pushes_the_hit_along():
    b, _, _ = backend()
    b.change("THICKNESS", 180)
    assert (b.cfg["THICKNESS"], b.cfg["SURGE_THICKNESS"]) == (180, 180)
    b.change("SURGE_THICKNESS", 100)
    assert b.cfg["THICKNESS"] == 100, "the rest never goes deeper than a hit"


def test_one_animation_and_one_colour_always_stay():
    b, _, _ = backend()
    b.soloMode("comet")
    b.toggleMode("comet")
    assert b.cfg["MODES_ON"] == ["comet"]
    b.toggleMode("stage")
    assert b.cfg["MODES_ON"] == ["comet", "stage"]
    b.change("PALETTE", ["#112233"])
    b.removeColour()
    assert b.cfg["PALETTE"] == ["#112233"]
    for _ in range(8):
        b.addColour()
    assert len(b.cfg["PALETTE"]) == 6


def test_saved_after_calm_once():
    b, saved, _ = backend()
    for v in (0.2, 0.4, 0.6):
        b.change("STEREO", v)
    assert saved == []
    QTest.qWait(250)
    assert len(saved) == 1 and saved[0]["STEREO"] == 0.6


def test_styles_pick_save_and_delete():
    b, _, stored = backend({"GG": {"THICKNESS": 47, "SURGE_THICKNESS": 52, "MODES_ON": ["stage"]}})
    b.pickStyle("Main Stage")
    assert b.picked == "Main Stage" and b.cfg["MODES_ON"] == ["stage"] and b.cfg["THICKNESS"] == 70
    b.change("SPEED", 2.0)
    assert b.picked == "", "a change leaves the style"
    assert b.checkName("") and b.checkName("x" * 41) and b.checkName("Siri")
    assert b.checkName("GG") == "" and b.isMine("GG"), "overwriting your own asks, it is not refused"
    b.saveStyle("  Mío  ")
    assert b.picked == "Mío" and stored[-1]["Mío"]["SPEED"] == 2.0
    assert any(s["name"] == "Mío" and s["mine"] for s in b.styles)
    b.pickStyle("GG")
    assert (b.cfg["THICKNESS"], b.cfg["SURGE_THICKNESS"]) == (47, 52)
    b.deleteStyle("GG")
    assert "GG" not in stored[-1] and b.picked == ""


def test_thirty_styles_at_most():
    b, _, _ = backend({f"s{k}": {} for k in range(config.MAX_PROFILES)})
    assert b.checkName("one more")
    assert b.checkName("s3") == "", "replacing one is still fine"


def test_reset_keeps_the_switches_and_styles():
    b, _, _ = backend({"GG": {}})
    b.change("AGENT", False)
    b.change("THICKNESS", 30)
    b.reset()
    assert b.cfg["THICKNESS"] == 90 and b.cfg["AGENT"] is False and b.picked == "Siri"
    assert any(s["name"] == "GG" for s in b.styles)


def test_side_test_and_live_preview():
    b, _, _ = backend()
    b.setSide(-1)
    assert b.clock.test is not None and b.clock.on
    b.setSide(SONG)
    assert b.clock.test is None
    b.setLive(True)
    assert b.clock.on
    b.change("ENABLED", False)
    assert not b.clock.on and b.status == "Apagado"
