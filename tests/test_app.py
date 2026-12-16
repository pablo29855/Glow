"""Config files of 1.x and 2.x, and the port GLOW.exe talks to."""
import json
import queue
import socket
import threading

from glowlib import config
from glowlib.app import serve


def test_1x_settings_carry_over(tmp_path):
    path = tmp_path / "glow.json"
    old = {"FPS": 144, "STEREO": 0.35, "THICKNESS": 500, "SURGE_THICKNESS": 120,
           "MODES_ON": ["stage", "nope"], "PALETTE": ["#FF0000", "red"], "AGENT": "yes"}
    path.write_text(json.dumps(old), encoding="utf-8")
    cfg = config.load(path)
    assert "FPS" not in cfg
    assert cfg["STEREO"] == 0.35, "a value 1.x saved stays"
    assert cfg["THICKNESS"] == 120, "clamped to 200, then never deeper than a hit"
    assert cfg["MODES_ON"] == ["stage"] and cfg["PALETTE"] == ["#ff0000"]
    assert cfg["AGENT"] is True and cfg["REFRESH"] == "auto" and cfg["THEME"] == "system"
    backup = tmp_path / "glow.json.bak"
    assert json.loads(backup.read_text(encoding="utf-8")) == old
    config.save(cfg, path)
    assert config.load(path) == cfg
    assert json.loads(backup.read_text(encoding="utf-8")) == old, "the copy is made once"


def test_missing_or_broken_settings_are_the_defaults(tmp_path):
    assert config.load(tmp_path / "none.json") == config.defaults()
    broken = tmp_path / "glow.json"
    broken.write_text("{nope", encoding="utf-8")
    assert config.load(broken)["STEREO"] == 0.8


def test_profiles(tmp_path):
    path = tmp_path / "glow_profiles.json"
    data = {"GG": {"THICKNESS": 47}, " TT ": {"FPS": 60}, "bad": [1], **{f"s{k}": {} for k in range(40)}}
    path.write_text(json.dumps(data), encoding="utf-8")
    found = config.load_profiles(path)
    assert list(found)[:2] == ["GG", "TT"] and "bad" not in found
    assert len(found) == config.MAX_PROFILES
    config.save_profiles({"Mío": {"SPEED": 2.0}}, path)
    assert config.load_profiles(path) == {"Mío": {"SPEED": 2.0}}


def test_port_takes_only_its_words():
    lock = socket.socket()
    lock.bind(("127.0.0.1", 0))
    lock.listen(4)
    got = queue.Queue()

    class Said:
        emit = got.put

    threading.Thread(target=serve, args=(lock, Said()), daemon=True).start()
    for word in (b"on", b"del C:\\", b"show\n", b"x" * 100, b"quit"):
        with socket.create_connection(lock.getsockname()) as s:
            s.sendall(word)
    assert [got.get(timeout=2) for _ in range(3)] == ["on", "show", "quit"]
    assert got.empty()
