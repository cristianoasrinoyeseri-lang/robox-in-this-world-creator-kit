"""Original (our own, no copyright) ambiences for video06, synthesized with numpy:
  backrooms_ambience.wav — fluorescent 60 Hz hum + harmonics, low room rumble, air, distant muffled thuds, slow wobble
  poolrooms_ambience.wav — dreamy reverberant pads (slow chord changes), echoing water drips, soft water lapping
python make_ambience.py <out_dir> [seconds]"""
import os
import sys
import wave

import numpy as np

SR = 44100
out = sys.argv[1]; dur = float(sys.argv[2]) if len(sys.argv) > 2 else 150.0
rng = np.random.default_rng(7)
N = int(SR * dur); t = np.arange(N) / SR


def save(name, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.85
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(out, name), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


def lowpass(x, cut):
    a = np.exp(-2 * np.pi * cut / SR); y = np.empty_like(x); acc = np.zeros(x.shape[1:])
    for i in range(0, len(x), 4096):            # block one-pole filter (vectorised inside a block via cumulative trick)
        seg = x[i:i + 4096]
        for j in range(len(seg)):
            acc = a * acc + (1 - a) * seg[j]; y[i + j] = acc
    return y


def fft_filter(x, lo, hi):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, n=len(x), axis=0)


def reverb(x, seconds=3.5, mix=0.6, seed=1):
    r = np.random.default_rng(seed); L = int(SR * seconds)
    ir = r.standard_normal((L, 2)) * np.exp(-np.linspace(0, 7, L))[:, None]
    ir = fft_filter(ir, 80, 6000); ir /= np.abs(ir).sum(axis=0) ** 0.5 * 30
    n = len(x) + L; nf = 1 << (n - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nf, axis=0) * np.fft.rfft(ir, nf, axis=0), nf, axis=0)[:len(x)]
    return (1 - mix) * x + mix * wet / (np.abs(wet).max() + 1e-9) * np.abs(x).max()


# ------------------------------------------------------------------ Backrooms
wob = 1 + 0.08 * np.sin(2 * np.pi * 0.11 * t) + 0.04 * np.sin(2 * np.pi * 0.37 * t + 1)
hum = sum(a * np.sin(2 * np.pi * 60 * k * t + k) for k, a in ((1, 0.5), (2, 1.0), (3, 0.35), (4, 0.25), (6, 0.12), (8, 0.06)))
buzz = np.sign(np.sin(2 * np.pi * 120 * t)) * 0.04
hum = (hum + buzz) * wob
air = fft_filter(rng.standard_normal(N), 200, 3500) * 0.18
rumble = fft_filter(rng.standard_normal(N), 25, 90) * 1.6
bk = np.stack([hum * 0.55 + air + rumble, hum * 0.5 + np.roll(air, 777) + rumble], 1)
for k in range(int(dur / 9)):                                # distant muffled thuds / creaks
    at = rng.uniform(4, dur - 3); i = int(at * SR); L = int(SR * rng.uniform(0.25, 0.6))
    env = np.exp(-np.linspace(0, 9, L)); f0 = rng.uniform(40, 80)
    th = np.sin(2 * np.pi * f0 * np.arange(L) / SR) * env * rng.uniform(0.6, 1.2)
    bk[i:i + L, 0] += th * rng.uniform(0.5, 1); bk[i:i + L, 1] += th * rng.uniform(0.5, 1)
bk = reverb(bk, 2.2, 0.35, seed=3)
save("backrooms_ambience.wav", bk)

# ------------------------------------------------------------------ Poolrooms
chords = [(57, 60, 64, 71), (53, 57, 60, 67), (55, 59, 62, 69), (52, 55, 59, 66)]   # Am(add9), F(maj7), G(6), Em(add11) — soft, open
pad = np.zeros((N, 2)); seg = 9.0
for c in range(int(dur / seg) + 1):
    notes = chords[c % len(chords)]; i0 = int(c * seg * SR); L = min(N - i0, int((seg + 4) * SR))
    if L <= 0: break
    tt = np.arange(L) / SR; env = np.minimum(1, tt / 3.0) * np.minimum(1, np.maximum(0, (seg + 4 - tt) / 4.0))
    for m in notes:
        f = 440 * 2 ** ((m - 69) / 12)
        for det, pan in ((-0.12, 0.2), (0.12, 0.8)):
            v = (np.sin(2 * np.pi * (f + det) * tt) + 0.3 * np.sin(2 * np.pi * 2 * (f + det) * tt)) * env * 0.08
            pad[i0:i0 + L, 0] += v * (1 - pan); pad[i0:i0 + L, 1] += v * pan
pad = fft_filter(pad, 60, 2400)
drips = np.zeros((N, 2))
for k in range(int(dur * 0.9)):
    at = rng.uniform(1, dur - 2); i = int(at * SR); L = int(SR * 0.12); tt = np.arange(L) / SR
    f = rng.uniform(900, 2200); d = np.sin(2 * np.pi * (f + 2500 * tt) * tt) * np.exp(-tt * 45) * rng.uniform(0.2, 0.6)
    p = rng.uniform(0, 1); drips[i:i + L, 0] += d * (1 - p); drips[i:i + L, 1] += d * p
lap = fft_filter(rng.standard_normal((N, 2)), 150, 900) * 0.05 * (1 + 0.6 * np.sin(2 * np.pi * 0.15 * t))[:, None]
pr = reverb(pad + drips + lap, 4.5, 0.7, seed=5)
save("poolrooms_ambience.wav", pr)
print("ambience written", out)
