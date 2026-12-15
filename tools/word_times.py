"""Word-level timestamps for the voice track (faster-whisper), written as JSON.

python word_times.py voice.wav out.json
"""
import json
import sys

from faster_whisper import WhisperModel

import subprocess
import numpy as np
FF = r"ffmpeg"
raw = subprocess.run([FF, "-v", "error", "-i", sys.argv[1], "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(raw, np.float32).copy()
model = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = model.transcribe(audio, word_timestamps=True, beam_size=5, vad_filter=False)
words = []
for s in segs:
    for w in s.words:
        words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
json.dump(words, open(sys.argv[2], "w", encoding="utf-8"), indent=0)
print(len(words), "words;", " ".join(x["w"] for x in words[:40]))
