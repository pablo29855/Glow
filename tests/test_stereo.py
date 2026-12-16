"""The stereo analyser self-check, and the listener around it."""
import numpy as np

from glowlib import config
from glowlib.audio import Listener
from glowlib.stereo import selfcheck


def test_selfcheck():
    selfcheck()


def test_listener_follows_the_sliders_and_hears_every_channel():
    cfg = config.defaults()
    ear = Listener(cfg, capture=False)
    cfg["BEAT_SENSITIVITY"], cfg["MUSIC_RMS_ON"] = 2.4, 0.02
    block = np.zeros((480, 6), np.float32)
    block[:, 2] = 0.3 * np.sin(2 * np.pi * 440 * np.arange(480) / 48000)   # centre channel only
    for k in range(20):
        ear.feed(block, k * 0.01)
    assert (ear.analyser.sensitivity, ear.analyser.rms_on) == (2.4, 0.02)
    left, right, _ = ear.hear(0.2)
    assert left[1] > 0.5 and np.allclose(left, right), "the centre channel reaches both sides"
