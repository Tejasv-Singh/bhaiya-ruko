"""Mixes the sample street: a lane with traffic, neighbours talking, and three sellers. Needs the voices from bench.py."""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import street as s

CLEAN = ROOT / ".cache" / "clean"
#        second  voice      sung  loudspeaker  decibels above the street
SCRIPT = [(3.0, "talk2", 0, 0, 7), (12.0, "kachra2", 0, 1, 11), (23.0, "sabzi1", 1, 0, 10), (37.0, "talk7", 0, 0, 7), (44.0, "kabadi1", 1, 0, 11)]
LONG = 56


def main():
    bed = np.concatenate([s.traffic(LONG / 2, k) for k in (21, 34)])
    bed *= 1 - 0.35 * np.cos(np.linspace(0, 14, len(bed)))
    bed /= np.sqrt(np.mean(bed ** 2))
    for at, name, sung, box, db in SCRIPT:
        x = s.read((CLEAN / f"{name}.wav").read_bytes())
        x = s.cry(x, 7, 1.25, 3) if sung else x
        x = s.speaker(x) if box else x
        x = s.far(x, 3, 14)
        x = x / s.loud(x) * 10 ** (db / 20)
        a = int(at * s.RATE)
        bed[a:a + len(x)] += x[: len(bed) - a]
    fade = np.minimum(1, np.minimum(np.arange(len(bed)), np.arange(len(bed))[::-1]) / s.RATE)
    (ROOT / ".cache" / "street.wav").write_bytes(s.write(bed * fade))


if __name__ == "__main__":
    main()
