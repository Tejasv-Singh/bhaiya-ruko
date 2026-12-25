"""Makes a clean studio voice sound like a street seller two floors below your window.

    cry        stretches the words and sings them, the way a hawker does
    speaker    plays them through the cheap loudspeaker on a cart
    far        moves them down the street: dull and echoing off the walls
    traffic    engines, horns and people talking, made from nothing, so no recording has to be licensed
    mix        puts a voice in that traffic at a chosen loudness

All sounds are mono float arrays at RATE.
"""
import io
import wave

import numpy as np

RATE = 16000


def read(data):
    """wav bytes -> samples at RATE"""
    with wave.open(io.BytesIO(data)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        x, rate = x.reshape(-1, w.getnchannels()).mean(1), w.getframerate()
    if rate == RATE:
        return x
    if rate > RATE:
        x = band(x, 0, RATE * 0.47, rate)
    return np.interp(np.arange(int(len(x) * RATE / rate)) * rate / RATE, np.arange(len(x)), x).astype(np.float32)


def write(x):
    peak = np.abs(x).max() or 1
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes((x / max(peak, 1e-9) * 0.89 * 32767).astype(np.int16).tobytes())
    return out.getvalue()


def band(x, low, high, rate=RATE, soft=0.15):
    """Keep low to high Hz, with soft edges."""
    f = np.fft.rfftfreq(len(x), 1 / rate)
    keep = np.ones(len(f))
    if low:
        keep *= 1 / (1 + (low / np.maximum(f, 1e-6)) ** (1 / soft))
    keep *= 1 / (1 + (f / high) ** (1 / soft))
    return np.fft.irfft(np.fft.rfft(x) * keep, len(x)).astype(np.float32)


def cry(x, seed=0, stretch=1.35, up=4.0):
    """Slower, higher, held on notes, with a long bent ending. Uses Praat to change the tune and not the voice."""
    import parselmouth
    from parselmouth.praat import call
    rng = np.random.default_rng(seed)
    sound = parselmouth.Sound(x.astype(np.float64), RATE)
    man = call(sound, "To Manipulation", 0.01, 60, 420)
    pitch = sound.to_pitch(0.01, 60, 420)
    f, t = pitch.selected_array["frequency"], pitch.xs()
    voiced = f > 0
    if voiced.sum() < 10:
        return x
    base = float(np.median(f[voiced])) * 2 ** (up / 12)
    runs = np.split(np.flatnonzero(voiced), np.flatnonzero(np.diff(np.flatnonzero(voiced)) > 6) + 1)
    tune, slow = call("Create PitchTier", "tune", 0, sound.duration), call("Create DurationTier", "slow", 0, sound.duration)
    call(slow, "Add point", 0, stretch)
    for i, run in enumerate(runs):
        a, b = t[run[0]], t[run[-1]]
        note = base * 2 ** (rng.choice([-2, 0, 0, 2, 3]) / 12)
        bend = 2 ** (rng.choice([-4, -2, 2]) / 12)
        for u in np.linspace(0, 1, max(3, int((b - a) / 0.03))):
            wobble = 1 + 0.012 * np.sin(2 * np.pi * 5.5 * u * (b - a))
            call(tune, "Add point", a + u * (b - a), float(np.clip(note * wobble * (bend if u > 0.8 else 1), 70, 600)))
        if b - a > 0.25:        # hold the end of a long word: "kabaadiiii"
            call(slow, "Add point", a + 0.55 * (b - a), stretch), call(slow, "Add point", a + 0.7 * (b - a), stretch * 1.7)
            call(slow, "Add point", b, stretch * 1.7), call(slow, "Add point", min(b + 0.02, sound.duration), stretch)
    call([man, tune], "Replace pitch tier"), call([man, slow], "Replace duration tier")
    return call(man, "Get resynthesis (overlap-add)").values[0].astype(np.float32)


def speaker(x):
    x = band(x, 450, 3300)
    x = np.tanh(x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * 0.9)
    late = int(0.11 * RATE)
    y = np.concatenate([x, np.zeros(late, np.float32)])
    y[late:] += 0.3 * x
    return y.astype(np.float32)


def far(x, seed=0, metres=25):
    rng = np.random.default_rng(seed)
    n = int(0.55 * RATE)
    walls = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.12 * RATE))
    walls[: int(0.012 * RATE)] = 0
    walls *= 0.55 * min(1, metres / 30) / (np.sqrt((walls ** 2).sum()) + 1e-9)
    walls[0] = 1
    size = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(walls, size), size)
    return band(y.astype(np.float32), 90, max(2200, 7500 - 130 * metres))


def traffic(seconds, seed=0, voices=()):
    """Rumble, scooters going by, horns and, if given, other people's voices."""
    rng = np.random.default_rng(seed)
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    rumble = band(np.cumsum(rng.standard_normal(n)).astype(np.float32), 40, 500)
    out = rumble / (rumble.std() + 1e-9) + 0.25 * band(rng.standard_normal(n).astype(np.float32), 300, 5000) / 0.5
    for _ in range(rng.poisson(seconds / 6) + 1):                   # scooters
        mid, width, f = rng.uniform(0, seconds), rng.uniform(0.8, 2.0), rng.uniform(55, 120)
        phase = np.cumsum(f * (1 - 0.05 * np.tanh((t - mid) / 0.4))) / RATE
        engine = 2 * (phase % 1) - 1
        out += 1.6 * np.exp(-((t - mid) / width) ** 2) * band(engine.astype(np.float32), 80, 1800)
    for _ in range(rng.poisson(seconds / 7)):                       # horns
        at, long, f = rng.uniform(0, seconds), rng.uniform(0.12, 0.7), rng.uniform(380, 520)
        on = (t > at) & (t < at + long)
        out += 1.3 * on * (np.sign(np.sin(2 * np.pi * f * t)) + np.sign(np.sin(2 * np.pi * f * 1.26 * t))) / 2
    for v in voices:                                                # people
        at = rng.integers(0, max(1, n - len(v) // 2))
        piece = far(v, seed)[: n - at]
        out[at: at + len(piece)] += 1.2 * piece / (loud(piece) + 1e-9)
    return (out / (out.std() + 1e-9)).astype(np.float32)


def loud(x, frame=400):
    """Loudness of the parts where someone is speaking."""
    e = np.array([np.sqrt(np.mean(x[i:i + frame] ** 2)) for i in range(0, max(1, len(x) - frame), frame)] or [0.0])
    return float(np.sqrt(np.mean(e[e > e.max() * 0.15] ** 2))) if e.max() else 0.0


def mix(x, noise, db, lead=0.5):
    """The voice is `db` decibels louder than the street around it. 0 means equally loud."""
    pad = int(lead * RATE)
    y = np.concatenate([np.zeros(pad, np.float32), x, np.zeros(pad, np.float32)])
    noise = np.resize(noise, len(y))
    return y / (loud(x) + 1e-9) + noise / (np.sqrt(np.mean(noise ** 2)) + 1e-9) * 10 ** (-db / 20)
