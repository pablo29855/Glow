"""No seams: the corners of every animation are continuous, and four strips drawn apart
join into exactly the full-screen picture.

    .venv/Scripts/python -m pytest tests/test_continuity.py -s

Needs a GPU (Direct3D 11): drawn with the real shaders through Qt Quick.
"""
import numpy as np
import pytest

import glowrender as g
from glowlib.catalog import MODES

INSTANTS = (3.1, 7.4, 12.9, 20.2, 33.3, 47.7)
WORST_STEP = 20      # 0..255 between neighbouring pixels; the old engine reached 235
STRIP = 150          # SURGE_THICKNESS of the test look


def pulses(t):
    """A kick in the centre and two cymbals at the sides, of different ages."""
    return [(0.5, t * 0.7 % 1.2, 1.0, 0.1), (0.04, (t * 0.5 + 0.3) % 1.5, 0.75, 0.4),
            (0.96, (t * 0.9 + 0.1) % 1.9, 0.6, 0.8)]


def worst_step(px):                      # px: int16 (rows, columns, 4)
    corners = [px[y:y + 200, x:x + 200] for y in (0, g.H - 200) for x in (0, g.W - 200)]
    return max(int(np.abs(np.diff(c, axis=a)).max()) for c in corners for a in (0, 1))


@pytest.mark.parametrize("mode", range(len(MODES)), ids=MODES)
def test_corners_are_continuous(mode):
    g.set_look()
    worst = 0
    for t in INSTANTS:
        g.set_moment(t, pulses=pulses(t))
        px = g.render(mode, (0, 0, g.W, g.H))
        assert px[..., 3].max() > 0, "draws nothing"
        assert (px[..., :3] <= px[..., 3:4]).all(), "a colour channel above alpha"
        worst = max(worst, worst_step(px))
    print(f"\n{MODES[mode]}: worst corner step {worst}")
    assert worst <= WORST_STEP


@pytest.mark.parametrize("mode", range(len(MODES)), ids=MODES)
def test_strips_join_into_the_full_screen(mode):
    g.set_look()
    g.set_moment(12.9, pulses=pulses(12.9))
    full = g.render(mode, (0, 0, g.W, g.H))
    joined = np.zeros_like(full)
    t = STRIP
    for x, y, w, h in ((0, 0, g.W, t), (0, g.H - t, g.W, t), (0, t, t, g.H - 2 * t), (g.W - t, t, t, g.H - 2 * t)):
        joined[y:y + h, x:x + w] = g.render(mode, (x, y, w, h))
    diff = int(np.abs(joined - full).max())
    print(f"\n{MODES[mode]}: strips vs full screen {diff}")
    assert diff <= 1
