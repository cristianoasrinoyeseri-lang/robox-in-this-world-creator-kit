"""ROBOX IN THIS WORLD film kit — post: re-render fixes, Real-ESRGAN x2, chapter cards, footsteps + SFX bed, music mix, mp4.
Everything film-specific is in <film>/film.json (see tools/film/film.example.json and guide('film')).
python post.py <film_dir> [all|rerender|upscale|cards|audio|encode]      (run with the normal python: numpy is needed)"""
import glob
import json
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KIT = r"C:\RoboxKit"
FILM = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(FILM, "film.json"), encoding="utf-8"))
FPS = CFG.get("fps", 24)
LAST = CFG["last_frame"]
LO, HI = os.path.join(FILM, "frames_lo"), os.path.join(FILM, "frames")
ESR = os.path.join(KIT, "third_party", "realesrgan", "realesrgan-ncnn-vulkan.exe")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
SRC_BLEND = os.path.join(KIT, CFG.get("source_blend", r"blender\video05_ik_scene.blend"))
OUT = os.path.expanduser(os.path.join("~", "Downloads", CFG["out_name"]))
SR = 44100
CNW = 0x08000000                         # CREATE_NO_WINDOW: never pop console windows (the owner closes them -> render dies)
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT_T = os.path.join(KIT, "assets", "fonts", "ofl", "ShareTechMono-Regular.ttf")
FONT_S = os.path.join(KIT, "assets", "fonts", "ofl", "IBMPlexMono-Light.ttf")


def kp(p):  # kit-relative or absolute path
    return p if os.path.isabs(p) else os.path.join(KIT, p)


def log(msg):
    print(msg, flush=True)
    with open(os.path.join(FILM, "post_status.txt"), "a", encoding="utf-8") as f: f.write(msg + "\n")


# ------------------------------------------------------------------ 1. re-render fixes (e.g. "more blood" after the main render)
def rerender():
    for job in CFG.get("rerender", []):
        tag = f"{job['seg']}_{job['from']}_{job['to']}"; done = os.path.join(FILM, f"rerender_{tag}.done")
        if os.path.exists(done): continue
        for f in range(job["from"], job["to"] + 1):
            p = os.path.join(LO, f"{f:04d}.png")
            if os.path.exists(p): os.remove(p)
        src = os.path.join(FILM, f"seg_{job['seg']}_fix_src.blend")
        import shutil; shutil.copy(SRC_BLEND, src)
        with open(os.path.join(FILM, f"log_rerender_{tag}.txt"), "w") as lg:
            subprocess.run([BLENDER, "-b", src, "--python", os.path.join(FILM, f"seg_{job['seg']}.py"), "--", "anim"],
                           stdout=lg, stderr=subprocess.STDOUT, creationflags=CNW)
        miss = [f for f in range(job["from"], job["to"] + 1) if not os.path.exists(os.path.join(LO, f"{f:04d}.png"))]
        log(f"rerender {tag}: missing {len(miss)}")
        if not miss: open(done, "w").write("ok")
        sj = os.path.join(FILM, f"steps_{job['seg']}.json")
        if os.path.exists(sj): os.remove(sj)


# ------------------------------------------------------------------ 2. Real-ESRGAN x2
def upscale():
    os.makedirs(HI, exist_ok=True)
    subprocess.run([ESR, "-i", LO, "-o", HI, "-n", "realesr-animevideov3", "-s", "2", "-f", "png"], check=True, creationflags=CNW)
    log("upscale done")


# ------------------------------------------------------------------ 3. chapter cards (black screen, red neon title, white line, ambience)
def _neon(W, H, text, size, y, glow, core, blur_scale=1.0, font=FONT_T):
    f = ImageFont.truetype(font, size)
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    tw = d.textlength(text, font=f); d.text(((W - tw) / 2, y), text, font=f, fill=255)
    out = np.zeros((H, W, 3), dtype="float32")
    for rad, k in ((size * 0.9 * blur_scale, 0.55), (size * 0.35 * blur_scale, 0.9), (size * 0.1, 1.2)):
        g = np.asarray(m.filter(ImageFilter.GaussianBlur(max(1, int(rad)))), dtype="float32")
        out += np.minimum(255, g * k * 1.8)[..., None] / 255.0 * np.array(glow, dtype="float32")
    c = np.asarray(m, dtype="float32")[..., None] / 255.0
    return np.clip(out * (1 - c) + c * np.array(core, dtype="float32"), 0, 255)


def cards():
    cs = CFG.get("cards", [])
    if not cs: return
    W, H = 1920, 1080; dur = CFG.get("card_seconds", 3.5); n = int(dur * FPS)
    for ci, (at, title, sub) in enumerate(cs):
        d = os.path.join(FILM, "cards", f"c{ci}"); os.makedirs(d, exist_ok=True)
        A = _neon(W, H, title, int(H * 0.085), H * 0.38, (255, 25, 35), (255, 120, 120))
        B = _neon(W, H, sub, int(H * 0.04), H * 0.38 + H * 0.12, (150, 140, 130), (255, 252, 245), 0.7, FONT_S)
        rnd = random.Random(at)
        for k in range(n):
            t = k / FPS
            fa = min(1.0, t / 0.5) * min(1.0, (dur - t) / 0.6)
            fl = rnd.choice((0.0, 0.2, 0.5)) if (t < 0.7 and rnd.random() < 0.45) else (0.6 if rnd.random() < 0.03 else 1.0)
            fb = min(1.0, max(0.0, (t - 0.6) / 0.5)) * min(1.0, (dur - t) / 0.6)
            img = np.clip(A * fa * fl * (0.93 + 0.07 * np.sin(t * 7.0)) + B * fb, 0, 255)
            img = img + np.random.default_rng(at * 100 + k).normal(0, 3.0, (H, W, 1))
            Image.fromarray(np.clip(img, 0, 255).astype("uint8")).save(os.path.join(d, f"{k + 1:04d}.png"))
    log("cards done")


# ------------------------------------------------------------------ 4. audio: footsteps from real motion + SFX + music
_cache = {}


def _load(fn):
    if fn in _cache: return _cache[fn]
    raw = subprocess.run([FF, "-loglevel", "error", "-i", fn, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, creationflags=CNW).stdout
    a = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy(); _cache[fn] = a; return a


def _put(buf, fn, t, vol, dur=None, fade_in=0.05, fade_out=0.05, loop=False, offset=0.0):
    a = _load(fn)[int(offset * SR):]
    if loop and dur: a = np.tile(a, (int(dur * SR / max(1, len(a))) + 1, 1))
    if dur: a = a[: int(dur * SR)]
    a = a * vol
    fi, fo = min(len(a), int(fade_in * SR)), min(len(a), int(fade_out * SR))
    if fi > 1: a[:fi] *= np.linspace(0, 1, fi)[:, None]
    if fo > 1: a[-fo:] *= np.linspace(1, 0, fo)[:, None]
    i = int(t * SR); j = min(len(buf), i + len(a))
    if j > i: buf[i:j] += a[: j - i]


def audio():
    s = lambda f: (f - 1) / FPS
    buf = np.zeros((int(LAST / FPS * SR) + 2 * SR, 2), dtype=np.float32)
    rnd = random.Random(3)
    # footsteps: steps_extract.py reads every visible character's root motion in the saved segment .blend
    for seg, kind in CFG.get("steps", {}).items():
        js = os.path.join(FILM, f"steps_{seg}.json")
        if not os.path.exists(js) and os.path.exists(os.path.join(FILM, f"seg_{seg}.blend")):
            subprocess.run([BLENDER, "-b", os.path.join(FILM, f"seg_{seg}.blend"), "--python", os.path.join(FILM, "steps_extract.py"), "--", seg],
                           capture_output=True, creationflags=CNW)
        if not os.path.exists(js): continue
        files = sorted(glob.glob(os.path.join(KIT, "assets", "sfx_steps", f"footstep_{kind}_*.wav")))
        for f, n, spd, vol in json.load(open(js)):
            _put(buf, rnd.choice(files), s(f) + rnd.uniform(-0.01, 0.01), 0.55 * vol * (1.25 if spd > 2.4 else 1.0))
    for fn, f0, f1, vol in CFG.get("loops", []):                         # room tones
        _put(buf, kp(fn), s(f0), vol, dur=(f1 - f0) / FPS, fade_in=1.0, fade_out=1.0, loop=True)
    for f, fn, vol, dur in CFG.get("sfx", []):                           # one-shot effects
        if os.path.exists(kp(fn)): _put(buf, kp(fn), s(f), vol, dur=dur)
        else: log(f"SFX missing {fn}")
    wj = os.path.join(FILM, "wade_sfx.json")                             # water steps written by wade_fast
    for f, fn in (json.load(open(wj)) if os.path.exists(wj) else []):
        _put(buf, fn, s(f), 0.35)
    for fn, f0, off, f1, vol, fi, fo in CFG.get("music", []):            # music on top
        _put(buf, kp(fn), s(f0), vol, dur=(f1 - f0) / FPS, fade_in=fi, fade_out=fo, offset=off)
    pk = float(np.abs(buf).max()) or 1.0
    if pk > 0.95: buf *= 0.95 / pk
    # chapter cards are inserted in the picture -> insert ambience in the sound at the same points
    cs = CFG.get("cards", []); dur = CFG.get("card_seconds", 3.5); fade = int(0.25 * SR)
    amb = _load(kp(CFG.get("card_ambience", r"assets\music_own\backrooms_ambience.wav")))
    out, pos = [], 0; n = int(dur * SR)
    for ci, (at, _, _) in enumerate(cs):
        cut = int(s(at) * SR); piece = buf[pos:cut].copy()
        if len(piece) > 2 * fade:
            piece[-fade:] *= np.linspace(1, 0, fade)[:, None]
            if pos > 0: piece[:fade] *= np.linspace(0, 1, fade)[:, None]
        out.append(piece)
        a = amb[(ci * 7 * SR) % max(1, len(amb) - n):][:n].copy() * 0.9
        a[:fade] *= np.linspace(0, 1, fade)[:, None]; a[-fade:] *= np.linspace(1, 0, fade)[:, None]
        out.append(a); pos = cut
    tail = buf[pos:int(LAST / FPS * SR)].copy()
    if pos > 0 and len(tail) > fade: tail[:fade] *= np.linspace(0, 1, fade)[:, None]
    out.append(tail)
    pcm = (np.clip(np.concatenate(out), -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(FILM, "final_audio.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    log("audio done")


# ------------------------------------------------------------------ 5. encode: film ranges + cards -> parts -> mp4
def encode():
    cs = CFG.get("cards", []); parts = []
    starts = [c[0] for c in cs] or [1]
    if starts[0] != 1: starts = [1] + starts
    bounds = starts + [LAST + 1]
    card_at = {c[0]: i for i, c in enumerate(cs)}
    for k, a in enumerate(starts):
        if a in card_at:
            cp = os.path.join(FILM, f"part_c{card_at[a]}.mp4")
            subprocess.run([FF, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FILM, "cards", f"c{card_at[a]}", "%04d.png"),
                            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", cp], check=True, creationflags=CNW)
            parts.append(cp)
        b = bounds[k + 1] - 1
        fp = os.path.join(FILM, f"part_f{k}.mp4")
        subprocess.run([FF, "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", str(a), "-i", os.path.join(HI, "%04d.png"),
                        "-frames:v", str(b - a + 1), "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                        "-vf", "scale=1920:1080:flags=lanczos", fp], check=True, creationflags=CNW)
        parts.append(fp)
    lst = os.path.join(FILM, "parts.txt"); open(lst, "w").write("".join(f"file '{x}'\n" for x in parts))
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(FILM, "final_audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT],
                   check=True, creationflags=CNW)
    log(f"FINAL {OUT}")


STEPS = ["rerender", "upscale", "cards", "audio", "encode"]
if __name__ == "__main__":
    what = sys.argv[2] if len(sys.argv) > 2 else "all"
    for st in (STEPS if what == "all" else [what]):
        log(f"POST {st}"); globals()[st]()
