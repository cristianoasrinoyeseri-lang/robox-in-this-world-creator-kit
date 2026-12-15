"""Join TTS chunks, shrink long silences, apply CapCut-style speed with pitch change.

python make_voice.py out.wav chunk1 chunk2 ... [--speed 1.2] [--gap 0.18]
CapCut "speed 1.2x + change pitch ON" == plain resample (tempo and pitch both x1.2).
"""
import argparse
import subprocess
import wave

import numpy as np

FF = r"ffmpeg"
SR = 44100


def load(path):
    raw = subprocess.run([FF, "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def shrink_silence(x, gap, thresh_db=-42, min_sil=0.25):
    win = int(0.01 * SR)
    n = len(x) // win
    rms = np.sqrt(np.mean(x[: n * win].reshape(n, win) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    silent = db < thresh_db
    keep = np.ones(len(x), bool)
    i = 0
    while i < n:
        if silent[i]:
            j = i
            while j < n and silent[j]:
                j += 1
            dur = (j - i) * 0.01
            if dur > min_sil:
                half = gap / 2
                a = int((i * 0.01 + half) * SR)
                b = int((j * 0.01 - half) * SR)
                if b > a:
                    keep[a:b] = False
            i = j
        else:
            i += 1
    return x[keep]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--speed", type=float, default=1.2)
    ap.add_argument("--gap", type=float, default=0.18)
    a = ap.parse_args()
    parts = [shrink_silence(load(p), a.gap) for p in a.inputs]
    pad = np.zeros(int(a.gap * SR), np.float32)
    x = np.concatenate([np.concatenate([p, pad]) for p in parts])
    # trim leading/trailing silence fully
    nz = np.where(np.abs(x) > 0.01)[0]
    x = x[max(0, nz[0] - 800): nz[-1] + 4000]
    tmp = a.out + ".tmp.wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    # speed + pitch (resample), then loudness normalise
    subprocess.run([FF, "-v", "error", "-y", "-i", tmp, "-af",
                    f"asetrate={int(SR * a.speed)},aresample={SR},loudnorm=I=-15:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-ac", "1", a.out], check=True)
    import os; os.remove(tmp)
    dur = float(subprocess.run([FF, "-i", a.out], capture_output=True, text=True).stderr.split("Duration: ")[1].split(",")[0].split(":")[-1])
    print("done", a.out)


if __name__ == "__main__":
    main()
