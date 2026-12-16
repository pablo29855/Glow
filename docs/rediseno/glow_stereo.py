"""Analizador estéreo de referencia para GLOW. Sin Qt y sin Windows: se prueba solo.

    python glow_stereo.py      autoprueba con audio sintético

`StereoAnalyser.feed(bloque, ahora)` recibe frames x canales float32 y deja listos:
    left, right   np.array (graves, medios, agudos) en 0..1, uno por lado
    pan           np.array por banda, -1 izquierda .. +1 derecha, ya expandido
    onsets        lista de Onset nuevos desde la última llamada a `take()`
"""
import collections

import numpy as np

BANDS = ((30, 150), (150, 2000), (4000, 14000))
Onset = collections.namedtuple("Onset", "band pan power at")


def downmix(data):
    """Cualquier número de canales -> estéreo. Orden WASAPI: FL FR FC LFE BL BR SL SR."""
    data = np.asarray(data, np.float32)
    if data.ndim == 1:
        data = data[:, None]
    n = data.shape[1]
    if n == 1:
        return np.repeat(data, 2, axis=1)
    out = data[:, :2].copy()
    if n >= 6:
        out += 0.707 * data[:, 2:3] + 0.5 * data[:, 3:4]   # centro y subgrave a ambos lados
        for k in range(4, n - 1, 2):
            out += 0.707 * data[:, k:k + 2]                # traseros y laterales a su lado
    return out


class StereoAnalyser:
    RATE, WINDOW = 48000, 2048
    AGC_SECONDS, AGC_FLOOR = 4.0, 2e-3
    EXPAND = 2.5         # cuánto se exagera el paneo: en una mezcla real es sutil
    PAN_SECONDS = 0.06   # suavizado del paneo, para que no tiemble
    GAPS = (0.22, 0.16, 0.10)      # s mínimos entre golpes de cada banda
    POWER = (1.0, 0.6, 0.45)       # un hi-hat empuja menos que un bombo

    def __init__(self, sensitivity=1.8, rms_on=0.008):
        self.sensitivity, self.rms_on = sensitivity, rms_on
        self.left = self.right = np.zeros(3)
        self.pan = np.zeros(3)
        self.last_sound = -1e9
        self._ring = np.zeros((self.WINDOW, 2), np.float32)
        self._taper = (np.hanning(self.WINDOW) / (self.WINDOW / 4)).astype(np.float32)[:, None]
        hz = np.fft.rfftfreq(self.WINDOW, 1 / self.RATE)
        self._bands = [(hz >= lo) & (hz < hi) for lo, hi in BANDS]
        self._peak = np.full(3, self.AGC_FLOOR)
        self._prev = np.zeros((3, 2))
        self._flux = [collections.deque(maxlen=100) for _ in BANDS]
        self._struck = [-1e9] * 3
        self._fed = None
        self._onsets = collections.deque(maxlen=32)

    def take(self):
        out = []
        while self._onsets:
            out.append(self._onsets.popleft())
        return out

    def _expand(self, energy):
        """Paneo -1..1 de energías (.., 2), exagerado con una curva suave."""
        total = energy.sum(axis=-1)
        p = np.where(total > 1e-12, (energy[..., 1] - energy[..., 0]) / np.maximum(total, 1e-12), 0.0)
        return np.tanh(self.EXPAND * p) / np.tanh(self.EXPAND)

    def feed(self, data, now):
        data = downmix(data)[-self.WINDOW:]
        n = len(data)
        if n == 0:
            return
        self._ring[:-n] = self._ring[n:].copy()
        self._ring[-n:] = data
        dt = 0.01 if self._fed is None else max(1e-4, now - self._fed)
        self._fed = now
        rms = float(np.sqrt(np.mean(data ** 2)))
        if rms > self.rms_on:
            self.last_sound = now

        # cada canal por separado: sumar antes a mono borra lo que está en contrafase
        spec = np.abs(np.fft.rfft(self._ring * self._taper, axis=0))
        amp = np.array([np.sqrt(np.mean(spec[m] ** 2, axis=0)) for m in self._bands])   # (3, 2)
        both = np.sqrt(np.mean(amp ** 2, axis=1))
        # una sola ganancia para los dos lados: con una por lado se perdería el estéreo
        self._peak = np.maximum(both, np.maximum(self._peak * np.exp(-dt / self.AGC_SECONDS), self.AGC_FLOOR))
        level = (both / self._peak) ** 2

        # en los huecos entre golpes se conserva el último lado: volver al centro filtraría
        target = np.where(level > 0.02, self._expand(amp ** 2), self.pan)
        self.pan = self.pan + (target - self.pan) * (1 - np.exp(-dt / self.PAN_SECONDS))
        self.left = level * np.minimum(1.0, 1.0 - self.pan)
        self.right = level * np.minimum(1.0, 1.0 + self.pan)

        jump = np.maximum(0.0, amp - self._prev)        # lo que acaba de entrar en cada lado
        self._prev = amp
        for b in range(3):
            flux = float(np.sqrt(np.mean(jump[b] ** 2)))
            past = self._flux[b]
            mean = sum(past) / len(past) if past else 0.0
            if (rms > self.rms_on and mean > 1e-6 and flux > mean * self.sensitivity
                    and level[b] > 0.45 and now - self._struck[b] >= self.GAPS[b]):
                self._struck[b] = now
                # el paneo del golpe sale de lo que entró, no de lo que ya sonaba
                self._onsets.append(Onset(b, float(self._expand(jump[b] ** 2)), self.POWER[b], now))
            past.append(flux)


def selfcheck():
    rate, hop = 48000, 480
    t = np.arange(4 * rate) / rate
    rng = np.random.default_rng(0)
    kick = 0.6 * np.sin(2 * np.pi * 55 * (t % 0.5)) * np.exp(-(t % 0.5) / 0.1)
    pad = 0.25 * np.sin(2 * np.pi * 220 * t)
    slow = np.sin(2 * np.pi * 0.5 * t) > 0              # el hi-hat cambia de lado cada segundo
    hat = 0.08 * rng.standard_normal(len(t))
    song = np.stack([kick + pad + hat * slow, kick + pad + hat * ~slow], axis=1)

    def run(audio):
        a, log, hits = StereoAnalyser(), [], []
        for i in range(0, len(audio), hop):
            a.feed(audio[i:i + hop], i / rate)
            log.append((a.left.copy(), a.right.copy(), a.pan.copy()))
            hits += a.take()
        return a, [np.array(v) for v in zip(*log)], hits

    _, (left, right, pan), hits = run(song)
    at = np.arange(len(pan)) * hop / rate
    on_left = (at % 2 > 0.3) & (at % 2 < 0.9) & (at > 2)
    on_right = (at % 2 > 1.3) & (at % 2 < 1.9) & (at > 2)
    assert pan[on_left, 2].mean() < -0.9 and pan[on_right, 2].mean() > 0.9, "el hi-hat no se separa"
    assert np.abs(pan[at > 0.2, 0]).max() < 0.15, "un bombo centrado no debe irse a un lado"
    assert left[on_left, 2].mean() > 8 * right[on_left, 2].mean(), "los agudos no distinguen lado"
    kicks = [h for h in hits if h.band == 0]
    assert 7 <= len(kicks) <= 9, f"cuenta {len(kicks)} bombos, esperaba 8"
    assert all(abs(h.pan) < 0.15 for h in kicks), "el golpe centrado sale paneado"

    _, (left, right, _), hits = run(np.stack([kick + pad, 0 * kick], axis=1))
    assert left[:, 0].max() > 0.9 and right[40:].max() < 0.05, "solo izquierda se filtra a la derecha"
    assert all(h.pan < -0.9 for h in hits if h.band == 0), "bombo a la izquierda mal paneado"
    _, (left, _, _), _ = run(np.stack([pad, -pad], axis=1))
    assert left[50:, 1].min() > 0.5, "el audio en contrafase desaparece"
    surround = np.zeros((4 * rate, 8), np.float32)
    surround[:, 2] = pad                                  # solo canal central
    _, (left, right, _), _ = run(surround)
    assert left[50:, 1].min() > 0.5 and np.allclose(left[50:], right[50:], atol=1e-3), "pierde el canal central"
    a, (left, right, _), hits = run(np.zeros((rate, 2), np.float32))
    assert left.max() < 0.05 and not hits, "reacciona al silencio"
    print("glow_stereo OK: paneo por banda, golpes paneados, contrafase, 7.1 y silencio")


if __name__ == "__main__":
    selfcheck()
