"""video08 final edit: Blender part A (frames 1-459) + HTML RoEarn tutorial (446 frames) + Blender part C (frames 460-906),
word captions (kit style), RoEarn watermark on EVERY frame, end card with the invite code, Numbers on the story parts,
the owner's "Cool (That Or That)" on the RoEarn part, click/ding/whoosh/pop SFX.  ->  work/video08/video08_final.mp4 + Downloads."""
import json
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

KIT = Path(r"C:\RoboxKit")
D = KIT / "work" / "video08"
FF = r"ffmpeg"
FPS, A_END, B_START, B_END, TOTAL = 24, 459, 19.12, 37.72, 56.30
SFX = KIT / "assets" / "sfx" / "Extra"
NUMBERS = KIT / "assets" / "music" / "TEMPOREX - Numbers (Instrumental Perfect intro loop).mp3"
COOL = KIT / "assets" / "music_user" / "cool_that_or_that.mp3"
WM = KIT / "assets" / "vfx" / "roearn_watermark.png"
OUT = D / "video08_final.mp4"
FIX = {"rowearn": "RoEarn", "roearn": "RoEarn", "robux": "Robux", "chrome": "Chrome"}


def ts(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def captions():
    words = json.load(open(D / "words.json", encoding="utf-8"))
    toks = []
    for w in words:
        raw = w["w"].strip()
        if toks and (re.match(r"^[,.]\d", raw) or raw in ("%", "%.", "%,")):   # "100" ",000" -> "100,000"; "25" "%" -> "25%"
            toks[-1]["w"] += raw.rstrip(".,") if raw.startswith("%") else raw; toks[-1]["e"] = w["e"]; continue
        toks.append({"w": raw, "s": w["s"], "e": w["e"]})
    L = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
         "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: W,Arial Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,8,3,2,60,60,610,1",
         "Style: WB,Arial Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,2,60,60,480,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for i, w in enumerate(toks):
        txt = re.sub(r"[^\w'’$%,-]", "", w["w"]).strip(",")
        if not txt: continue
        low = txt.lower()
        txt = FIX.get(low, txt)
        if re.fullmatch(r"[A-Za-z]", txt): txt = txt.upper()                    # the spelled code letters
        s = w["s"]; e = max(toks[i + 1]["s"] if i + 1 < len(toks) else w["e"] + 0.8, s + 0.12)
        if s >= 52.4: continue                                                    # end card carries the code
        st = "WB" if B_START <= s < B_END else "W"
        L.append(f"Dialogue: 0,{ts(s)},{ts(e)},{st},,0,0,0,,{{\\fscx80\\fscy80\\t(0,80,\\fscx100\\fscy100)}}{txt}")
    (D / "captions_v08.ass").write_text("\n".join(L), encoding="utf-8")


def end_card():
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\ariblk.ttf", 118); fs = ImageFont.truetype(r"C:\Windows\Fonts\ariblk.ttf", 54)
    d.rounded_rectangle((90, 640, 990, 1120), 60, fill=(124, 59, 216, 235), outline=(255, 255, 255, 255), width=8)
    d.text((540, 730), "INVITE CODE", font=fs, fill=(255, 255, 255, 255), anchor="mm")
    d.text((540, 870), "ACWENZJX", font=fb, fill=(255, 216, 77, 255), anchor="mm", stroke_width=6, stroke_fill=(60, 20, 120, 255))
    d.text((540, 1020), "link in the description", font=fs, fill=(255, 255, 255, 255), anchor="mm")
    im.save(D / "endcard.png")


def main():
    captions(); end_card()
    fr, fb = D / "frames", D / "rec" / "frames_b"
    sfx = [("Whoosh 1.mp3", 18.95, 0.5), ("Click 1.mp3", 24.32, 0.7), ("Click 1.mp3", 25.67, 0.7), ("Click 1.mp3", 27.53, 0.6),
           ("Click 1.mp3", 31.74, 0.7), ("Ding.mp3", 32.20, 0.55), ("Whoosh 2.flac", 37.60, 0.45), ("Ding.mp3", 12.96, 0.5),
           ("Ding 1.mp3", 40.28, 0.45), ("Ding 1.mp3", 40.66, 0.45), ("Ding 1.mp3", 41.03, 0.45), ("Pop.mp3", 45.25, 0.5),
           ("Pop.mp3", 47.55, 0.6), ("Ding 2.mp3", 48.28, 0.55), ("Pop.mp3", 52.5, 0.6)]
    cmd = [FF, "-y", "-v", "error",
           "-framerate", str(FPS), "-start_number", "1", "-i", str(fr / "f_%04d.png"),
           "-framerate", str(FPS), "-start_number", "0", "-i", str(fb / "f_%05d.png"),
           "-framerate", str(FPS), "-start_number", "460", "-i", str(fr / "f_%04d.png"),
           "-i", str(WM), "-loop", "1", "-i", str(D / "endcard.png"),
           "-i", str(D / "voice_final.wav"), "-stream_loop", "-1", "-i", str(NUMBERS), "-i", str(COOL)]
    for f, _, _ in sfx: cmd += ["-i", str(SFX / f)]
    v = [f"[0:v]trim=end_frame={A_END},setpts=PTS-STARTPTS,scale=1080:1920,format=yuv420p[a]",
         "[1:v]trim=end_frame=446,setpts=PTS-STARTPTS,scale=1080:1920,format=yuv420p[b]",
         "[2:v]trim=end_frame=447,setpts=PTS-STARTPTS,scale=1080:1920,format=yuv420p[c]",
         "[a][b][c]concat=n=3:v=1:a=0[cat]",
         "[cat]ass=captions_v08.ass[cap]",
         f"[4:v]format=rgba,fade=t=in:st=52.4:d=0.35:alpha=1,trim=end={TOTAL}[ec]",
         "[cap][ec]overlay=0:0:enable='gte(t,52.4)'[e1]",
         "[e1][3:v]overlay=0:0[wm]",
         f"[wm]fade=t=out:st={TOTAL - 0.6:.2f}:d=0.6,trim=end={TOTAL}[v]"]
    music = [f"[6:a]volume='0.13*(1-between(t,{B_START - 0.05},{B_END + 0.05}))':eval=frame,afade=t=out:st={TOTAL - 2:.2f}:d=2[m1]",
             f"[7:a]atrim=0:{B_END - B_START + 0.4:.2f},afade=t=in:st=0:d=0.25,afade=t=out:st={B_END - B_START - 0.35:.2f}:d=0.6,"
             f"volume=0.24,adelay={int(B_START * 1000)}|{int(B_START * 1000)}[m2]", "[5:a]volume=1.0[vo]"]
    mix = ["[vo]", "[m1]", "[m2]"]
    for k, (_, t, vol) in enumerate(sfx):
        ms = int(t * 1000); music.append(f"[{8 + k}:a]volume={vol},adelay={ms}|{ms}[s{k}]"); mix.append(f"[s{k}]")
    music.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:dropout_transition=0:normalize=0,atrim=end={TOTAL}[aout]")
    cmd += ["-filter_complex", ";".join(v + music), "-map", "[v]", "-map", "[aout]", "-t", f"{TOTAL:.2f}", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(OUT)]
    r = subprocess.run(cmd, cwd=str(D), capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit("ffmpeg failed:\n" + r.stderr[-3000:])
    dst = Path.home() / "Downloads" / "Everyone_Is_Born_With_A_BILLION_Robux.mp4"; shutil.copy2(OUT, dst)
    print("done", OUT, "->", dst)


if __name__ == "__main__":
    main()
