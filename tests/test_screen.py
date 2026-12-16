"""Colours and flashes taken from the screen, and settings from untrusted sources."""
import numpy as np

from glowlib import config
from glowlib.screen import SCREEN_SLOTS, Eye, screen_colours
from glowlib.state import look_of


def stage():
    """A blue LED wall with magenta lasers over a dark crowd (BGRA)."""
    shot = np.zeros((72, 128, 4), np.uint8)
    shot[:30] = (255, 60, 0, 255)
    shot[30:40] = (230, 0, 255, 255)
    shot[40:] = (20, 25, 30, 255)
    return shot


def test_colours_are_shared_out_by_how_much_each_shows():
    found = screen_colours(stage())
    assert found.shape == (SCREEN_SLOTS, 3)
    assert int(np.sum(found[:, 2] < 0.2)) == 3, "blue covers 3/4 of what is lit"
    assert screen_colours(np.full((72, 128, 4), 128, np.uint8)) is None, "grey gives no colours"


def test_a_strobe_is_a_flash():
    eye = Eye(config.defaults(), capture=False)
    for i in range(5):
        eye.look(stage(), i * 0.1)
    assert eye.flashes == 0
    eye.look(np.full((72, 128, 4), 255, np.uint8), 0.6)
    assert eye.flashes == 1


def test_screen_colours_reach_the_glow():
    eye = Eye(config.defaults(), capture=False)
    eye.look(stage(), 0.0)
    colours = eye.hex_colours()
    cfg = config.apply_config(config.defaults(), {"COLOUR_MODE": "screen"})
    look = look_of(cfg, colours)
    assert look["c0"].name() == colours[0] and look["paletteCount"] == len(colours)
    assert look_of(cfg)["c0"].name() == cfg["PALETTE"][0], "the palette until there are colours"


def test_untrusted_settings_are_clamped_and_never_empty():
    cfg = config.apply_config(config.defaults(), {
        "PEAK_ALPHA": 9, "SPEED": "2", "MUSIC": "yes", "MONITORS": "x", "MODES_ON": [],
        "PALETTE": ["red", "#00FF00"], "EVIL": 1, "THEME": 3})
    assert cfg["PEAK_ALPHA"] == 1.0 and cfg["SPEED"] == 2.0
    assert cfg["MUSIC"] is True and cfg["MONITORS"] == "all" and cfg["THEME"] == "system"
    assert cfg["MODES_ON"] == config.DEFAULTS["MODES_ON"] and cfg["PALETTE"] == ["#00ff00"]
    assert "EVIL" not in cfg
    assert config.apply_config(cfg, config.DEFAULTS) == config.defaults()
