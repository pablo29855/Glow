"""What the PC plays, as FrameClock hears it: the music, or the side test in its place.

Both offer `playing` and `hear(now) -> (left, right, onsets)`: left and right are
(bass, mid, treble) in 0..1, onsets are stereo.Onset with pan -1 (left) .. +1 (right).
"""
import math
import threading
import time
import warnings

import numpy as np

from .stereo import Onset, StereoAnalyser


class Listener:
    """WASAPI loopback of the default speaker, on its own thread because `record` blocks.

    Only the loopback is opened, never a microphone. It reads whatever the backend has
    (~10 ms chunks), so there is no backlog and no added latency. The frame clock only
    swaps in whole arrays and pops a deque, so no lock is needed.
    """

    DEVICE_CHECK = 1.0   # seconds between checks for a new default output

    def __init__(self, cfg, capture=True):
        self.cfg = cfg
        self.analyser = StereoAnalyser(cfg["BEAT_SENSITIVITY"], cfg["MUSIC_RMS_ON"])
        if capture:
            threading.Thread(target=self._run, daemon=True, name="glow-listener").start()

    @property
    def playing(self):
        return time.perf_counter() - self.analyser.last_sound < self.cfg["MUSIC_HOLD"]

    def hear(self, now):
        a = self.analyser
        return a.left, a.right, a.take()

    def wanted(self):
        return self.cfg["ENABLED"] and self.cfg["MUSIC"]

    def feed(self, data, now):
        a, c = self.analyser, self.cfg
        a.sensitivity, a.rms_on = c["BEAT_SENSITIVITY"], c["MUSIC_RMS_ON"]   # sliders apply at once
        a.feed(data, now)

    def _run(self):
        # imported here: soundcard sets up COM for this thread (multithreaded). On the GUI
        # thread it would come before Qt's OleInitialize, which then fails.
        try:
            import soundcard
        except Exception:   # no audio stack: no music reaction, the rest still works
            return
        # after the import, which sets its own filter: a chunk read late (the GUI held the
        # GIL) only costs the analyser 10 ms, nothing to report
        warnings.filterwarnings("ignore", "data discontinuity in recording")
        while True:
            if not self.wanted():
                time.sleep(0.5)   # music reaction off: capture nothing at all
                continue
            try:
                speaker = soundcard.default_speaker()
                source = soundcard.get_microphone(speaker.id, include_loopback=True)
                if not source.isloopback:
                    # matched by exact device id, so this should never happen;
                    # refuse rather than risk recording a real microphone
                    raise RuntimeError("not a loopback device")
                checked = time.perf_counter()
                with source.recorder(samplerate=StereoAnalyser.RATE, blocksize=480) as rec:
                    while True:
                        # every channel the device gives: downmix folds 5.1 and 7.1 to their side
                        self.feed(rec.record(numframes=None), time.perf_counter())
                        now = time.perf_counter()
                        if not self.wanted():
                            self.analyser.left = self.analyser.right = np.zeros(3)
                            break
                        if now - checked > self.DEVICE_CHECK:
                            checked = now
                            if soundcard.default_speaker().id != speaker.id:
                                break   # output switched (headphones, HDMI...)
            except Exception:
                time.sleep(2.0)   # device vanished, or nothing to capture yet: retry


class SideTest:
    """«Probar los lados»: a steady beat on one side, so the order of the screens shows.

    side: -1 left, 0 centre, +1 right. Same beat as the settings preview: a kick on
    every other step of 248 a minute, with a held mid under it.
    """

    STEP = 60 / 248
    playing = True

    def __init__(self, side, start=None):
        self.side = side
        self.start = time.perf_counter() if start is None else start
        self.step = -1

    def hear(self, now):
        beat = max(0.0, now - self.start) / self.STEP
        step, f = int(beat), beat % 1.0
        levels = np.array([0.7 * math.exp(-2 * f), 0.8, 0.0])
        left = levels * min(1.0, 1.0 - self.side)
        right = levels * min(1.0, 1.0 + self.side)
        onsets = []
        if step != self.step:
            self.step = step
            if step % 2 == 0:
                onsets.append(Onset(0, float(self.side), 1.0, now))
        return left, right, onsets
