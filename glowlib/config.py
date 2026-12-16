"""Settings: defaults, limits and the validation every value from glow.json or the UI goes through."""
import json
import os
import re
import shutil

from .catalog import MODES

DEFAULTS = {
    # triggers
    "ENABLED": True,        # master switch
    "AGENT": True,          # glow while the agent is working (hooks run `GLOW.exe on`)
    "MUSIC": True,          # glow with whatever the PC is playing
    # look & feel
    "MODES_ON": ["rainbow", "comet", "twin", "breathe"],
    "SPEED": 1.0,           # multiplier on every animation's own speed
    "COLOUR_MODE": "spectrum",  # "spectrum", "single", "palette", "screen"
    "PALETTE": ["#00e5ff", "#7c4dff", "#ff4081"],  # "single" uses only the first
    "THICKNESS": 90,        # glow depth in physical pixels while the agent works
    "SURGE_THICKNESS": 150,  # how deep a bass hit pushes the glow into the screen
    "FALLOFF": 2.4,         # higher = tighter glow hugging the edge
    "PEAK_ALPHA": 0.85,     # opacity at the very edge
    "SATURATION": 0.80,
    "FADE_SECONDS": 0.35,
    "MONITORS": "all",      # "all" frames every display, "primary" only the main one
    "REFRESH": "auto",      # "auto" follows each display, "60" or "30" caps the frame rate
    # music
    "MUSIC_RMS_ON": 0.008,  # loopback level that counts as "something is playing"
    "MUSIC_HOLD": 3.0,      # seconds of silence before the glow lets go
    "ATTACK": 0.012,        # seconds for the glow to jump up to a hit
    "RELEASE": 0.16,        # seconds for it to fall back
    "BEAT_SENSITIVITY": 1.8,  # flux must beat this multiple of the running mean
    "BEAT_DECAY": 5.0,      # how fast a beat pulse falls back to zero
    "BEAT_FLOOR": 0.30,     # dimmest the glow gets between beats
    "BEAT_SPEED": 2.5,      # extra pattern speed at the peak of a beat
    "TREBLE_SPEED": 1.5,    # hi-hats and cymbals make the pattern shimmer faster
    "KICK_JUMP": 0.035,     # the pattern whips this far around the loop on each beat
    "WHITE_HOT": 0.55,      # how white the rim burns at full bass
    "STEREO": 0.8,          # 0: every screen alike; 1: each side follows only its channel
    # screen colours
    "SCREEN_SOURCE": 0,     # 0 = the window you are watching, N = monitor N (left to right)
    "SCREEN_FLASH": 0.8,    # how hard a strobe or pyro flash in the picture lights the edge
    # app
    "HIDE_FROM_CAPTURE": False,  # keep the glow out of screenshots and recordings
    "THEME": "system",      # settings window: "system", "light", "dark"
}

LIMITS = {
    "ENABLED": None, "AGENT": None, "MUSIC": None, "HIDE_FROM_CAPTURE": None,
    "MODES_ON": None, "PALETTE": None,
    "COLOUR_MODE": ("spectrum", "single", "palette", "screen"),
    "MONITORS": ("all", "primary"),
    "REFRESH": ("auto", "60", "30"),
    "THEME": ("system", "light", "dark"),
    "SPEED": (0.0, 3.0),
    "PEAK_ALPHA": (0.1, 1.0), "THICKNESS": (20, 200), "FALLOFF": (0.8, 5.0),
    "SATURATION": (0.0, 1.0), "FADE_SECONDS": (0.05, 2.0),
    "SURGE_THICKNESS": (40, 300), "WHITE_HOT": (0.0, 1.0), "BEAT_FLOOR": (0.0, 1.0),
    "KICK_JUMP": (0.0, 0.15), "BEAT_SPEED": (0.0, 6.0), "TREBLE_SPEED": (0.0, 4.0),
    "STEREO": (0.0, 1.0), "BEAT_SENSITIVITY": (1.1, 4.0), "BEAT_DECAY": (1.0, 15.0),
    "ATTACK": (0.002, 0.1), "RELEASE": (0.03, 1.0), "MUSIC_RMS_ON": (0.001, 0.05),
    "MUSIC_HOLD": (0.5, 10.0), "SCREEN_SOURCE": (0, 8), "SCREEN_FLASH": (0.0, 1.0),
}
MAX_PROFILES = 30

# what a style or saved profile covers: everything except when the glow switches on,
# which screen it watches and how the app itself behaves
STYLE_KEYS = tuple(k for k in LIMITS if k not in ("ENABLED", "AGENT", "MUSIC", "SCREEN_SOURCE",
                                                  "HIDE_FROM_CAPTURE", "THEME"))
# changing these needs new strip windows
GEOMETRY = ("SURGE_THICKNESS", "MONITORS")
HEX = re.compile(r"#[0-9a-fA-F]{6}")


def defaults():
    return {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}


def apply_config(cfg, data):
    """Validate untrusted settings into `cfg`. Bad entries are skipped; returns `cfg`."""
    for key, value in data.items():
        if key not in LIMITS:
            continue
        default, rule = DEFAULTS[key], LIMITS[key]
        try:
            if isinstance(default, bool):
                if not isinstance(value, bool):
                    continue
            elif isinstance(default, (int, float)):
                lo, hi = rule
                value = type(default)(min(hi, max(lo, float(value))))
            elif isinstance(default, str):
                if value not in rule:
                    continue
            elif not isinstance(value, list):
                continue
            elif key == "PALETTE":
                value = [c.lower() for c in value if isinstance(c, str) and HEX.fullmatch(c)][:6]
            elif key == "MODES_ON":
                value = [n for n in MODES if n in value]
            if value == []:
                continue  # at least one colour and one animation, always
        except (TypeError, ValueError):
            continue
        cfg[key] = value
    # a bass hit must reach at least as deep as the resting glow
    cfg["THICKNESS"] = min(cfg["THICKNESS"], cfg["SURGE_THICKNESS"])
    return cfg


def load(path):
    """glow.json of 1.x or 2.x over the defaults. Missing or broken: the defaults.

    1.x keys that are gone (FPS) are skipped; a value 1.x saved (STEREO 0.35) stays.
    The first time, the file is copied to glow.json.bak, in case anyone wants 1.x back.
    """
    cfg = defaults()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return cfg
    if not isinstance(data, dict):
        return cfg
    backup = f"{path}.bak"
    if not os.path.exists(backup):
        try:
            shutil.copy2(path, backup)
        except OSError:
            pass
    return apply_config(cfg, data)


def save(cfg, path):
    _write({k: cfg[k] for k in LIMITS}, path)


def load_profiles(path):
    """{name: settings} of glow_profiles.json; anything else in it is dropped."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    found = {name.strip(): values for name, values in data.items()
             if isinstance(name, str) and name.strip() and isinstance(values, dict)}
    return dict(list(found.items())[:MAX_PROFILES])


def save_profiles(profiles, path):
    _write(profiles, path)


def _write(data, path):
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)   # atomic: never half a file
