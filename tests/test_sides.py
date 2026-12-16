"""«Probar los lados»: the light lands on the side under test (PLAN.md, phase 4).

Measured as light above the resting glow: the shader paints a faint base on every
screen, music or not, and the sound field is continuous across the desk, so part of a
side always reaches the next screen. See the phase 4 note in PLAN.md.
"""
import glowrender as gr
from glowlib.audio import SideTest
from glowlib.catalog import MODES
from glowlib.state import FrameClock, pack

# the prototype's default style, Main Stage, with the stereo spread at 100 %
STYLE = {"MODES_ON": ["stage"], "PEAK_ALPHA": 1.0, "THICKNESS": 70, "FALLOFF": 2.8,
         "SURGE_THICKNESS": 200, "WHITE_HOT": 0.6, "STEREO": 1.0}
STAGE = MODES.index("stage")
SAMPLES = 12


def alpha(screen):
    """Alpha summed over one of three monitors, for the moment in the shared clock."""
    return float(gr.render(STAGE, (0, 0, gr.W, gr.H), screen, 3)[..., 3].sum()) / 255


def light_per_screen(side):
    """Light above rest on each monitor, summed over 12 moments of two seconds of the test."""
    cfg = gr.settings(**STYLE)
    gr.state.set_look(gr.look_of(cfg))
    silence = (0.0,) * 3
    gr.clock.setProperty("t", pack(5.0, 0, 0, 0, 1.0, 1.0, silence, silence, []))
    rest = [alpha(screen) for screen in range(3)]

    clock = FrameClock(cfg)
    clock.last = 0.0
    clock.test = SideTest(side, start=0.0)
    totals = [0.0, 0.0, 0.0]
    for frame in range(1, 30 + 10 * SAMPLES):
        clock.step(frame / 60)
        # after the fade-in, and off the beat grid on purpose: some moments between the kicks
        if frame >= 30 and frame % 10 == 7:
            gr.clock.setProperty("t", clock.t)
            for screen in range(3):
                totals[screen] += alpha(screen) - rest[screen]
    return totals, sum(rest) / 3 * SAMPLES


def report(name, totals, rest):
    print(f"\n{name}: above rest {' '.join(f'{t:.0f}' for t in totals)}; "
          f"with rest {' '.join(f'{t + rest:.0f}' for t in totals)}")


def test_left_lights_the_left_screen():
    totals, rest = light_per_screen(-1)
    report("Left", totals, rest)
    assert totals[0] >= 4 * totals[2]


def test_right_mirrors_left():
    totals, rest = light_per_screen(+1)
    report("Right", totals, rest)
    assert totals[2] >= 4 * totals[0]


def test_centre_is_even():
    totals, rest = light_per_screen(0)
    report("Centre", totals, rest)
    with_rest = [t + rest for t in totals]
    assert min(with_rest) >= 0.9 * max(with_rest), "the three within 10 % of the brightest"
