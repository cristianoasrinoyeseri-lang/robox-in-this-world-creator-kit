"""Word-by-word captions (ASS) + final mux: frames + voice + looped music.

python make_final.py
"""
import json
import re
import subprocess
from pathlib import Path

FF = r"ffmpeg"
ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "work" / "renders"
FRAMES = r"C:\RoboxKit\work\frames\v01\f_%04d.png"
MUSIC = r"%USERPROFILE%\Downloads\TEMPOREX - Numbers (Instrumental Perfect intro loop).mp3"
VOICE = R / "voice_final.wav"
OUT = ROOT / "video01_final.mp4"
DUR = 2070 / 24


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


words = json.load(open(R / "words.json", encoding="utf-8"))
lines = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
         "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: W,Arial Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,8,3,2,60,60,610,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for i, w in enumerate(words):
    txt = re.sub(r"[^\w'â€™-]", "", w["w"])
    if not txt:
        continue
    s = w["s"]
    e = words[i + 1]["s"] if i + 1 < len(words) else w["e"] + 0.6
    e = max(e, s + 0.12)
    pop = r"{\fscx80\fscy80\t(0,80,\fscx100\fscy100)}"
    lines.append(f"Dialogue: 0,{ts(s)},{ts(e)},W,,0,0,0,,{pop}{txt}")
(R / "captions.ass").write_text("\n".join(lines), encoding="utf-8")

cmd = [FF, "-y", "-v", "error", "-framerate", "24", "-i", FRAMES, "-i", str(VOICE), "-stream_loop", "-1", "-i", MUSIC,
       "-filter_complex",
       f"[0:v]ass=captions.ass[v];[2:a]volume=0.13,afade=t=out:st={DUR - 2:.2f}:d=2[m];[1:a]volume=1.0[vo];[vo][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]",
       "-map", "[v]", "-map", "[a]", "-t", f"{DUR:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(OUT)]
subprocess.run(cmd, check=True, cwd=R)
print("done", OUT)
