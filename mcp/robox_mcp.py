"""ROBOX IN THIS WORLD animation kit — MCP server.

Wraps the whole production pipeline of the kit (script -> CapCut voice -> Blender animation ->
previews -> final render -> captions/music/SFX mux) as MCP tools, so any agent (OpenCode, Antigravity, ...)
can make videos the same way they were made originally.

Run:  python robox_mcp.py      (stdio transport)
"""
from __future__ import annotations

import base64
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path

from mcp.server.mcpserver import Image, MCPServer

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"
WORK = KIT / "work"
BLENDER = Path(os.environ.get("ROBOX_BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"))
FF = os.environ.get("ROBOX_FFMPEG", r"ffmpeg")
ESRGAN = KIT / "third_party" / "realesrgan" / "realesrgan-ncnn-vulkan.exe"   # free local AI upscaler (Real-ESRGAN, BSD-3)
PY = sys.executable
CAPCUT_DRAFTS = Path(os.path.expandvars(r"%LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft"))
MUSIC_DIR = KIT / "assets" / "music_horror" / "wav"   # CC0 music library (the TEMPOREX "Numbers" track is retired: owner's request)
SFX_DIRS = {"": KIT / "assets" / "sfx", "fight/": KIT / "assets" / "sfx_fight", "backrooms/": KIT / "assets" / "sfx_backrooms"}


def _music(name: str = "") -> Path:
    fs = sorted(MUSIC_DIR.glob("*.wav"))
    if name:
        hit = [f for f in fs if name.lower() in f.stem.lower()]
        if hit: return hit[0]
        if Path(name).exists(): return Path(name)
    return fs[0]


def _sfx_path(f: str) -> Path:
    if Path(f).is_absolute(): return Path(f)
    for pre, d in sorted(SFX_DIRS.items(), key=lambda x: -len(x[0])):
        if pre and f.startswith(pre): return d / f[len(pre):]
    return SFX_DIRS[""] / f
SFX = KIT / "assets" / "sfx"
DOWNLOADS = Path(os.path.expandvars(r"%USERPROFILE%\Downloads"))
NOWIN = 0x08000000 if os.name == "nt" else 0

RULES_SHORT = """You are producing a ROBOX IN THIS WORLD vertical Roblox story Short (1080x1920, 24 fps, 45-75 s).
Workflow (call the tools in this order): guide('rules') + guide('pipeline') + guide('lessons') -> new_video -> write the script
(scripts/<slug>_script.md) -> split_script -> user/CapCut makes Adam voice chunks -> capcut_latest_wavs -> build_voice ->
edit <slug>_anim.py (shot table TS = sentence starts) -> preview_shots (LOOK at the contact sheet, fix, repeat) ->
top_view / preview_frame for problem shots -> render_final -> render_status -> finalize_video (captions+music+SFX) -> cleanup_frames.
Hard rules: original "In this world, ..." English story; CapCut Adam voice at 1.2x pitch-changed (build_voice does it); real R6
Roblox avatars with normal skin + catalog clothes; faces only from the face pack with emotions + blinking; characters always move;
EVERYTHING textured; NO z-fighting; skybox in every outdoor shot; cinematic, not-too-bright lighting; cameras never inside geometry;
word-by-word captions; music from list_music (never TEMPOREX "Numbers") + SFX from list_sfx; Sketchfab (CC-BY/Free Standard only) or Roblox Toolbox for sets;
never claim something works without looking at a render; don't keep asking the user questions.
Quality: animate with anim_pro (guide('animation')), realistic look + VFX (guide('realism_vfx')); films: guide('film') + film_* tools;
topics: inthisworld_auto_topic(); never visible console windows for renders, never let the PC sleep while rendering."""

server = MCPServer("robox", instructions=RULES_SHORT, version="1.0")


# ------------------------------------------------------------------ helpers
def _run(cmd, timeout=1800, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, creationflags=NOWIN,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def _slug_dir(slug: str) -> Path:
    s = re.sub(r"[^a-zA-Z0-9_-]", "_", slug)
    d = WORK / s
    d.mkdir(parents=True, exist_ok=True)
    return d


def _paths(slug: str) -> dict:
    d = _slug_dir(slug)
    s = d.name
    return {"dir": d, "blend": d / f"{s}.blend", "anim": d / f"{s}_anim.py", "script": KIT / "scripts" / f"{s}_script.md",
            "voice": d / "voice_final.wav", "words": d / "words.json", "frames": d / "frames", "preview": d / "preview",
            "out": d / f"{s}_final.mp4"}


def _img(path: Path, max_side: int = 1600) -> Image:
    from PIL import Image as PI
    im = PI.open(path).convert("RGB")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=85)
    return Image(data=buf.getvalue(), format="jpeg")


def _max_blender() -> int:
    """How many background Blenders all agents together may run (16 GB RAM -> 2). work/_studio/limits.json {"max_blender": 2}."""
    try: return max(1, int(json.loads((WORK / "_studio" / "limits.json").read_text(encoding="utf-8")).get("max_blender", 2)))
    except Exception: return int(os.environ.get("ROBOX_MAX_BLENDER", "2"))


def _pid_alive(pid: int) -> bool:
    try:
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, timeout=10, creationflags=NOWIN)
        return str(pid) in r.stdout
    except Exception: return True


def _blender_slot(wait_s=3 * 3600) -> Path:
    """Shared Blender semaphore for all agents: waits until one of the max_blender slots is free, returns its lock file."""
    d = WORK / "_studio" / "locks"; d.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    while True:
        for i in range(_max_blender()):
            p = d / f"blender_{i}.lock"
            if p.exists():
                try: pid = int(p.read_text().split()[0])
                except Exception: pid = 0
                if pid and pid != os.getpid() and _pid_alive(pid) and time.time() - p.stat().st_mtime < 4 * 3600: continue
                p.unlink(missing_ok=True)
            try:
                fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, f"{os.getpid()} {AGENT}".encode()); os.close(fd)
                return p
            except FileExistsError: continue
        if time.time() - t0 > wait_s: raise RuntimeError("no free Blender slot for 3 h (other agents are using them)")
        time.sleep(10)


def _blender_job(blend: Path, body: str, timeout=1800) -> str:
    """Run python `body` inside background Blender with `blend` loaded. Returns the log tail.
    Waits for a free Blender slot first (all agents share max_blender slots)."""
    if not BLENDER.exists():
        raise RuntimeError(f"Blender not found at {BLENDER} (set ROBOX_BLENDER)")
    job = WORK / "_jobs"; job.mkdir(exist_ok=True)
    f = job / f"job_{int(time.time() * 1000)}_{os.getpid()}.py"
    f.write_text("import bpy, sys, traceback\ntry:\n" + textwrap.indent(body, "    ") +
                 "\nexcept Exception:\n    print('JOB_ERROR', traceback.format_exc())\n    sys.exit(3)\n", encoding="utf-8")
    slot = _blender_slot()
    try:
        code, out = _run([str(BLENDER), "-b", str(blend), "--python", str(f)], timeout=timeout)
    finally:
        slot.unlink(missing_ok=True)
    keep = [l for l in out.splitlines() if not re.match(r"^(Fra:|\d\d:\d\d\.\d+\s+render|BlenderMCP|register_class|Info: Registering|Reloading)", l)]
    tail = "\n".join(keep[-60:])
    if code != 0:
        raise RuntimeError(f"Blender job failed (exit {code}):\n{tail}")
    return tail


def _sentences(words_path: Path) -> list[dict]:
    w = json.load(open(words_path, encoding="utf-8"))
    out, cur, st = [], [], None
    for x in w:
        st = x["s"] if st is None else st
        cur.append(x["w"])
        if x["w"].rstrip('"').endswith((".", "?", "!")):
            out.append({"start": round(st, 2), "end": round(x["e"], 2), "text": " ".join(cur)}); cur, st = [], None
    if cur:
        out.append({"start": round(st, 2), "end": round(w[-1]["e"], 2), "text": " ".join(cur)})
    return out


# ------------------------------------------------------------------ knowledge
@server.tool()
def guide(topic: str = "rules") -> str:
    """Read the kit's knowledge. topic: rules | pipeline | lessons | animation (pro IK animation + graph rules) | realism_vfx (realistic look, every VFX, skyboxes) | film (short films) | film_example | anim_pro | mcp | helpers | cast | sets | realism | faces | skyboxes | ikrig | example_script_1|2|3|4 | example_anim.
    Always read rules, pipeline, lessons, animation and realism_vfx before starting a video (and film for a film)."""
    m = {"rules": KIT / "AGENTS.md", "pipeline": KIT / "docs" / "PIPELINE.md", "lessons": KIT / "docs" / "LESSONS.md",
         "mcp": KIT / "docs" / "MCP_SETUP.md", "example_script_1": KIT / "scripts" / "video01_script.md",
         "example_script_2": KIT / "scripts" / "video02_script.md", "example_script_3": KIT / "scripts" / "video03_script.md", "example_script_4": KIT / "scripts" / "video04_script.md",
         "example_anim": TOOLS / "v03_anim.py", "cast": KIT / "roblox" / "catalog_pools_and_avatars.json",
         "realism": TOOLS / "v04_realism.py", "faces": KIT / "tools" / "face_seq_v04.py",
         "ikrig": TOOLS / "ikrig.py", "studio": TOOLS / "studio.py", "skyboxes": KIT / "assets" / "skyboxes_sbs" / "README.md",
         "film": KIT / "docs" / "FILM.md", "realism_vfx": KIT / "docs" / "REALISM_VFX.md", "animation": KIT / "docs" / "ANIMATION.md",
         "anim_pro": TOOLS / "anim_pro.py", "film_example": TOOLS / "film" / "film.example.json"}
    if topic == "helpers":
        src = (TOOLS / "v02_anim.py").read_text(encoding="utf-8") + "\n" + (TOOLS / "v03_shadows.py").read_text(encoding="utf-8")
        defs = re.findall(r"^def ([^\n]+):\n(?:\s+\"\"\"([^\n]*))?", src, re.M)
        looks = re.search(r"LOOKS = \{(.*?)\n\}", src, re.S)
        lights = re.findall(r"^([A-Z_]+) = light\(\"(\w+)\"", src, re.M)
        return ("Animation helpers (available after exec of v03_base.py; joint angles in degrees, X+ = forward, characters face -Y):\n"
                + "\n".join(f"- {d}  {doc}" for d, doc in defs)
                + "\n\nact() kinds: idle, walk, sadwalk, wave, laugh, point, talk, shrug, shake, eat, whisper, breath"
                + "\nFace expressions: normal, smile2, blush, laugh, surprised, sleepy, unsure, cry, angry, xd, pleading, annoyed, kiss, rage, smug, sob, happy, worried (+ _c closed-eye variants for blinking)"
                + "\nLOOKS: " + (looks.group(1).strip() if looks else "")
                + "\nNamed set lights for lights_for(): " + ", ".join(n for _, n in lights)
                + "\nSets (x ranges): SET_Town near origin, SET_Class x~295-304, SET_Cafe x~595-605, SET_Bedroom x~896-903, SET_House x~1198-1205."
                  " Measure exact spots with ground()/scene.ray_cast. Kids are 1.5 m tall.")
    if topic == "sets":
        return ("video03 scene: city block (park + river + road + shops, sidewalk lane x~4-5, sun from east behind shops), classroom "
                "(desk tops 0.76 m, aisle x~300.8), cafe (round tables at (601.7,-0.3) and window table (597.95,3.25), pillar at "
                "(600.75,0.5), glass wall ~x597.3 at y=3), bedroom (bed centre (899.85,0.55) top 0.62, rug (902,0.2), window wall x~896.6), "
                "house kitchen (stove/counter on the east wall, wall at y=-6.6!). video02 scene: small town (road y -10.5..-16, fence y -8.4, "
                "ground z 7.15) + the same interiors. Sketchfab: use the Blender MCP (search_assets/import_asset) in a LIVE Blender with the "
                "same .blend open, then save; only CC-BY / Free Standard licenses.")
    p = m.get(topic)
    if not p:
        return "unknown topic; use one of: " + ", ".join(list(m) + ["helpers", "sets"])
    return p.read_text(encoding="utf-8")


@server.tool()
def avatar_sheet() -> Image:
    """Contact sheet of the 30 ready R6 avatars (Avatar01..Avatar30, numbered). Leo=29 (narrator)."""
    return _img(KIT / "assets" / "av30" / "contact_sheet.jpg", 1800)


@server.tool()
def list_sfx(filter: str = "") -> str:
    """List sound effects (assets/sfx, fight/ = punches/whooshes/impacts/rain, backrooms/ = monster/breath/steam/gore/door/water/hum)
    optionally filtered by a word. Use the paths in finalize_video(sfx=...)."""
    fs = sorted(pre + str(p.relative_to(d)).replace("\\", "/") for pre, d in SFX_DIRS.items() if d.exists()
                for p in d.rglob("*") if p.suffix.lower() in (".mp3", ".wav", ".ogg") and "_downloads" not in p.parts and "_extract" not in p.parts)
    if filter:
        fs = [f for f in fs if filter.lower() in f.lower()]
    return "\n".join(fs) or "no match"


@server.tool()
def list_music(filter: str = "") -> str:
    """CC0 music library for finalize_video(music=...). The TEMPOREX "Numbers" track is retired (owner's request)."""
    return "\n".join(f.stem for f in sorted(MUSIC_DIR.glob("*.wav")) if filter.lower() in f.stem.lower()) or "no match"


@server.tool()
def kit_status() -> str:
    """Check that Blender, ffmpeg, python libs and CapCut are available and list videos in progress."""
    rows = [f"kit: {KIT}", f"blender: {BLENDER} {'OK' if BLENDER.exists() else 'MISSING'}", f"ffmpeg: {'OK' if Path(FF).exists() else 'MISSING ' + FF}"]
    for mod in ("PIL", "numpy", "faster_whisper"):
        try:
            __import__(mod); rows.append(f"python {mod}: OK")
        except Exception:
            rows.append(f"python {mod}: MISSING (pip install {'pillow' if mod == 'PIL' else mod.replace('_', '-')})")
    rows.append(f"capcut drafts: {'OK' if CAPCUT_DRAFTS.exists() else 'not found'}")
    vids = [p.name for p in WORK.iterdir() if p.is_dir() and not p.name.startswith(("_", "frames", "preview", "renders"))]
    rows.append("videos in work/: " + (", ".join(vids) or "none"))
    return "\n".join(rows)


# ------------------------------------------------------------------ project
@server.tool()
def new_video(slug: str, base: str = "ik", title: str = "", sky: str = "day", map: str = "street", wet: float = 0.0) -> str:
    """Start a new video: copies the base scene to work/<slug>/<slug>.blend, copies the example animation script to
    work/<slug>/<slug>_anim.py (edit its shot section) and creates scripts/<slug>_script.md if missing.
    base: "ik" (DEFAULT: the 30-avatar IK cast on the blocky rig — bendy elbows/knees, ik_hand/ik_foot/punch/kick/crouch,
    see guide('ikrig')) | "video03" (old stiff R6 cast) | "video02" (small town, R6 cast).
    map: REALISTIC location, a DIFFERENT one for every video (Poly Haven photo HDRI + PBR ground; the low-poly town is switched
    off): street | park | indoor | night | <tag>, or "town" to keep the old low-poly town (then `sky` is used). See map_candidates.
    sky: SBS cloudy skybox, only for map="town": day | morning | golden | sunset | storm | night | 1..25. wet: 0..1 wet ground."""
    P = _paths(slug)
    mp = None
    if map and map != "town" and not (P["dir"] / "map.json").exists():
        try:
            mp = _maps().pick(P["dir"].name, map)
        except Exception as e:
            return f"map pick failed: {e}"
    src = KIT / "blender" / ("video05_ik_scene.blend" if base == "ik" else f"{base}_scene.blend")
    if not src.exists():
        return f"base scene not found: {src}"
    if not P["blend"].exists():
        shutil.copy2(src, P["blend"])
    if not P["anim"].exists():
        t = (TOOLS / ("v02_anim.py" if base == "video02" else "v03_anim.py")).read_text(encoding="utf-8")
        # realism layer + the owner's v2 face pack + SBS skybox (+ IK rig API) right after the base helpers are loaded
        lines = t.split("\n")
        for li, line in enumerate(lines):
            if "v03_base.py" in line and line.startswith("exec("):
                add = [f'exec(open(r"{TOOLS / "v04_realism.py"}", encoding="utf-8").read())', 'use_face_pack("v2")',
                       f'use_skybox({sky!r} if not str({sky!r}).isdigit() else int({sky!r}))']
                if base == "ik":
                    add += [f'exec(open(r"{TOOLS / "ikrig.py"}", encoding="utf-8").read())',
                            'for _av in ALL: ik_prepare(_av)   # IK cast: key_pose drives the rig; ik_hand / ik_foot / punch / kick / crouch',
                            f'exec(open(r"{TOOLS / "anim_pro.py"}", encoding="utf-8").read())   # walk_pro / idle_pro / turn_pro / anticipate / ease_key (guide("animation"))']
                if map and map != "town":
                    add += [f'exec(open(r"{TOOLS / "maps.py"}", encoding="utf-8").read(), globals())',
                            f'apply_map(r"{P["dir"] / "map.json"}", wet={wet})   # realistic location (photo HDRI + PBR ground); town is off',
                            'for _o in bpy.data.objects:\n    if _o.name.startswith(("V3_", "PIZZA", "TEDDY", "BUS")): _o.hide_render = True']
                lines[li + 1:li + 1] = add
                break
        t = "\n".join(lines)
        P["anim"].write_text(f'"""{slug}: animation script (replace the shots below; keep the header/helper imports)."""\n' + t, encoding="utf-8")
    if not P["script"].exists():
        P["script"].write_text(f"# {title or slug}\n\n**Rule:** In this world, ...\n\n## Voiceover\n\n```\nIn this world, ...\n```\n\n## Cast\n\n## Shot list\n", encoding="utf-8")
    out = {k: str(v) for k, v in P.items()}
    if mp: out["map"] = f"{mp['hdri_name']} ({mp['hdri']}, {mp['kind']}, ground {mp['ground']}) {mp['url']}"
    return json.dumps(out, indent=1)


def _maps():
    import importlib.util
    spec = importlib.util.spec_from_file_location("maps", TOOLS / "maps.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


@server.tool()
def map_candidates(kind: str = "street", count: int = 15) -> str:
    """Realistic locations available (Poly Haven, CC0) for kind = street | park | indoor | night | <tag>; already used ones are marked."""
    m = _maps(); used = {v["hdri"]: s for s, v in m.used().items()}
    return "\n".join(f"{c['id']:28} {('USED by ' + used[c['id']]) if c['id'] in used else 'free':18} {', '.join(c['tags'][:8])}"
                     for c in m.candidates(kind, count))


@server.tool()
def map_pick(slug: str, kind: str = "street", hdri: str = "") -> str:
    """Choose (or change) the realistic location of a video: downloads the HDRI + ground textures, writes work/<slug>/map.json,
    marks it used (no other video gets it). Then re-run apply_animation / preview_shots."""
    try:
        mp = _maps().pick(_paths(slug)["dir"].name, kind, hdri)
    except Exception as e:
        return f"failed: {e}"
    return json.dumps({k: mp[k] for k in ("hdri", "hdri_name", "kind", "ground", "rotation", "url")}, indent=1)


# ------------------------------------------------------------------ voice
@server.tool()
def split_script(slug: str, limit: int = 470) -> str:
    """Split the voiceover block of scripts/<slug>_script.md into CapCut TTS chunks (< 500 chars). Returns the chunks to paste into
    CapCut (text-to-speech voice 'Adam', NO speed change in CapCut — build_voice applies 1.2x + pitch)."""
    P = _paths(slug)
    code, out = _run([PY, str(TOOLS / "chunk_script.py"), str(P["script"]), str(P["dir"] / "chunks"), str(limit)])
    chunks = [((P["dir"] / "chunks" / f"chunk{i}.txt").read_text(encoding="utf-8")) for i in range(1, 50) if (P["dir"] / "chunks" / f"chunk{i}.txt").exists()]
    return out + "\n\n" + "\n\n".join(f"--- chunk {i + 1} ({len(c)} chars) ---\n{c}" for i, c in enumerate(chunks))


@server.tool()
def capcut_latest_wavs(count: int = 3, newer_than_minutes: int = 240) -> str:
    """List the newest CapCut text-to-speech wav files (oldest first = chunk order). Pass them to build_voice."""
    fs = [Path(p) for p in glob.glob(str(CAPCUT_DRAFTS / "*" / "textReading" / "*.wav"))]
    fs = [f for f in fs if time.time() - f.stat().st_mtime < newer_than_minutes * 60]
    fs = sorted(fs, key=lambda f: f.stat().st_mtime)[-count:]
    return json.dumps([{"path": str(f), "time": time.strftime("%H:%M:%S", time.localtime(f.stat().st_mtime)), "kb": f.stat().st_size // 1024} for f in fs], indent=1)


@server.tool()
def build_voice(slug: str, wav_paths: list[str]) -> str:
    """Join CapCut chunks (in order), cut long silences, apply 1.2x speed with pitch change, loudnorm, then transcribe word timings.
    Returns the sentence timeline (use sentence starts as shot cut times TS in the anim script)."""
    P = _paths(slug)
    code, out = _run([PY, str(TOOLS / "make_voice.py"), str(P["voice"])] + list(wav_paths))
    if code != 0:
        return "make_voice failed:\n" + out
    code, out2 = _run([PY, str(TOOLS / "word_times.py"), str(P["voice"]), str(P["words"])], timeout=1200)
    if code != 0:
        return "word_times failed:\n" + out2
    s = _sentences(P["words"])
    w = json.load(open(P["words"], encoding="utf-8"))
    return json.dumps({"voice": str(P["voice"]), "duration": round(w[-1]["e"], 2), "sentences": s}, indent=1)


@server.tool()
def sentence_times(slug: str) -> str:
    """Sentence start/end times of the built voice (seconds)."""
    return json.dumps(_sentences(_paths(slug)["words"]), indent=1)


# ------------------------------------------------------------------ blender
@server.tool()
def run_blender_code(slug: str, code: str, save: bool = True) -> str:
    """Run arbitrary bpy code inside background Blender on work/<slug>/<slug>.blend (optionally saving). Use for scene edits when no
    live Blender is connected. (If the same .blend is open in a live Blender, close/reload it there first.)"""
    P = _paths(slug)
    body = code + ("\nbpy.ops.wm.save_mainfile()" if save else "")
    return _blender_job(P["blend"], body)


@server.tool()
def apply_animation(slug: str) -> str:
    """Execute work/<slug>/<slug>_anim.py inside the scene and save it. Returns Blender's printed output (errors included)."""
    P = _paths(slug)
    body = f"exec(open(r'{P['anim']}', encoding='utf-8').read(), globals())\nbpy.ops.wm.save_mainfile()\nprint('ANIM_OK', bpy.context.scene.frame_start, bpy.context.scene.frame_end)"
    return _blender_job(P["blend"], body)


@server.tool()
def preview_shots(slug: str, frames: list[int] | None = None, percent: int = 25, samples: int = 16) -> list:
    """Apply the animation script, render one still per shot (middle frame of each shot from FR, or the given frames) and return a
    numbered contact sheet image. LOOK at it: subject visible? camera inside something? too dark? untextured? z-fighting? skybox?"""
    P = _paths(slug)
    outd = P["preview"]; shutil.rmtree(outd, ignore_errors=True); outd.mkdir(parents=True)
    fr = json.dumps(frames) if frames else "None"
    body = f"""
exec(open(r'{P['anim']}', encoding='utf-8').read(), globals())
bpy.ops.wm.save_mainfile()
sc = bpy.context.scene
fl = {fr} or [(FR[i] + FR[i + 1]) // 2 for i in range(len(FR) - 1)]
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, {percent}
sc.eevee.taa_render_samples = {samples}
for k, f in enumerate(fl):
    sc.frame_set(f)
    sc.render.filepath = r'{outd}' + '\\\\' + f's{{k:02d}}_f{{f:04d}}.png'
    bpy.ops.render.render(write_still=True)
print('PREVIEW_OK', len(fl))
"""
    log = _blender_job(P["blend"], body)
    from PIL import Image as PI, ImageDraw
    fs = sorted(outd.glob("s*.png"))
    if not fs:
        return [f"no previews rendered:\n{log}"]
    W, H, cols = 180, 320, min(10, len(fs))
    rows = (len(fs) + cols - 1) // cols
    sheet = PI.new("RGB", (W * cols, H * rows)); d = ImageDraw.Draw(sheet)
    for i, f in enumerate(fs):
        im = PI.open(f).convert("RGB").resize((W, H)); x, y = (i % cols) * W, (i // cols) * H
        sheet.paste(im, (x, y)); d.text((x + 4, y + 4), f"{i} f{f.stem.split('_f')[-1]}", fill="yellow")
    sp = outd / "contact_sheet.jpg"; sheet.save(sp, quality=88)
    return [f"{len(fs)} previews in {outd} (view any single one with view_image)", _img(sp, 1800)]


@server.tool()
def top_view(slug: str, frame: int, cx: float, cy: float, size: float = 10.0, z_cut: float = 2.2) -> list:
    """Top-down orthographic debug render around (cx, cy) at `frame` with a magenta cone where the shot camera is. Use it to find why a
    shot is blocked (camera inside a wall/tree/pillar) and to read set layouts. z_cut must be below the ceiling for interiors."""
    P = _paths(slug)
    name = f"{P['dir'].name}_{frame}"
    body = f"""
exec(open(r'{P['anim']}', encoding='utf-8').read(), globals())
TOP = ({frame}, {cx}, {cy}, {size}, {z_cut}, '{name}')
exec(open(r'{TOOLS / 'v02_top.py'}', encoding='utf-8').read(), globals())
print('TOP_OK')
"""
    _blender_job(P["blend"], body)
    p = WORK / "preview" / f"top_{name}.png"
    return [f"top view {p} (centre {cx},{cy}, {size} m wide)", _img(p, 900)]


@server.tool()
def view_image(path: str, max_side: int = 1400) -> Image:
    """Return any image file (preview frame, render, texture) so you can look at it."""
    return _img(Path(path), max_side)


@server.tool()
def render_final(slug: str, samples: int = 28, engine: str = "eevee", cycles_ranges: str = "", upscale: bool = False) -> str:
    """Apply the animation, set final render settings (1080x1920, frames -> work/<slug>/frames) and start the full render
    in a detached background Blender. Poll with render_status; then finalize_video.
    engine: "eevee" (classic look, `samples` TAA) | "eevee_fast" (realism scenes, ~1.6 s/frame) | "cycles" (most realistic: real
    reflections/fog/light, ~11-13 s per frame on the RTX laptop = ~4-5 h per minute of video) | "hybrid" = eevee_fast everywhere
    + Cycles only on cycles_ranges, e.g. "57-90,121-156" (the hero shots: hits, reveals). Don't run other heavy jobs meanwhile.
    upscale=True: render at 50% (540x960, ~30% faster) and enlarge x2 with the local Real-ESRGAN anime-video AI model
    (0.11 s/frame on the GPU) into frames/ — sharper edges, no grain. Captions are added later by finalize_video (never upscaled)."""
    engine = engine.lower().strip()
    if engine not in ("eevee", "eevee_fast", "cycles", "hybrid"):
        return "engine must be eevee | eevee_fast | cycles | hybrid"
    ranges = [tuple(int(x) for x in r.split("-")) for r in cycles_ranges.replace(" ", "").split(",") if "-" in r]
    if engine == "hybrid" and not ranges:
        return "hybrid needs cycles_ranges like '57-90,121-156'"
    P = _paths(slug)
    P["frames"].mkdir(parents=True, exist_ok=True)
    lo = P["dir"] / "frames_lo"
    if upscale:
        if not ESRGAN.exists(): return f"Real-ESRGAN missing: {ESRGAN}"
        lo.mkdir(parents=True, exist_ok=True)
    target = lo if upscale else P["frames"]
    body = f"""
exec(open(r'{P['anim']}', encoding='utf-8').read(), globals())
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, {50 if upscale else 100}
sc.eevee.taa_render_samples = {samples}
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.render.filepath = r'{target}' + '\\\\f_'
sc.render.use_overwrite = False; sc.render.use_placeholder = True
bpy.ops.wm.save_mainfile()
print('RENDER_SETUP', sc.frame_start, sc.frame_end)
"""
    log = _blender_job(P["blend"], body)
    m = re.search(r"RENDER_SETUP (\d+) (\d+)", log)
    if m:   # the Studio exe's Check button reads this to show done/total frames per agent
        (P["dir"] / "render_range.json").write_text(json.dumps({"start": int(m.group(1)), "end": int(m.group(2)),
                                                                "upscale": bool(upscale), "agent": AGENT}), encoding="utf-8")
    logp = P["dir"] / "render.log"
    # one .bat runs the passes in order: Cycles hero ranges first, then the rest (existing frames are skipped: use_overwrite=False)
    pc, pe = TOOLS / "preset_cycles.py", TOOLS / "preset_eevee_fast.py"
    B, F = f'"{BLENDER}"', f'"{P["blend"]}"'
    if engine == "cycles":
        passes = [f'{B} -b {F} --python "{pc}" -a']
    elif engine == "eevee_fast":
        passes = [f'{B} -b {F} --python "{pe}" -a']
    elif engine == "hybrid":
        passes = [f'{B} -b {F} --python "{pc}" -s {a} -e {b} -a' for a, b in ranges] + [f'{B} -b {F} --python "{pe}" -a']
    else:
        passes = [f'{B} -b {F} -a']
    if upscale:   # AI x2: 540x960 -> 1080x1920 (same file names), runs right after the last render pass
        passes.append(f'"{ESRGAN}" -i "{lo}" -o "{P["frames"]}" -n realesr-animevideov3 -s 2 -f png')
    bat = P["dir"] / "render_final.bat"
    bat.write_text("@echo off\r\n" + "\r\n".join(f'{p} >> "{logp}" 2>&1' for p in passes) + "\r\n", encoding="utf-8")
    logp.write_text("", encoding="utf-8")
    # one GPU, many agents: the render goes into the shared studio queue (renders run one after another, in a background runner
    # started through WMI so closing an AI client never kills it)
    q = _studio().render_enqueue(P["dir"].name, str(bat), str(logp), AGENT)
    _studio()._board_state(P["dir"].name, "render_queued")
    speed = {"eevee": "about 3.5-5 s", "eevee_fast": "about 1.6 s (1.1 s at 50%)", "cycles": "about 11-13 s",
             "hybrid": "Cycles ~12 s on the hero ranges, ~1.6 s elsewhere"}[engine]
    up = " + AI x2 upscale at the end (~0.11 s/frame)" if upscale else ""
    pos = q.get("position")
    where = "rendering now" if pos == 0 else f"queued, {pos} render(s) before it" if pos else "queued"
    return (f"render {where} [{engine}{' ' + cycles_ranges if ranges else ''}{' 50%' if upscale else ''}], frames "
            f"{m.group(1) if m else '?'}..{m.group(2) if m else '?'} -> {target} ({speed} per frame){up}; poll render_status")


@server.tool()
def render_status(slug: str) -> str:
    """How many final frames are rendered, whether Blender is still running, and the last log line."""
    P = _paths(slug)
    n = len([f for f in P["frames"].glob("f_*.png") if f.stat().st_size > 2048]) if P["frames"].exists() else 0
    code, out = _run(["powershell", "-NoProfile", "-Command",
                      "Get-CimInstance Win32_Process -Filter \"Name='blender.exe'\" | ForEach-Object { $_.CommandLine }"], timeout=60)
    running = str(P["blend"]).lower() in out.lower() and " -a" in out
    lo = P["dir"] / "frames_lo"
    n_lo = len([f for f in lo.glob("f_*.png") if f.stat().st_size > 1024]) if lo.exists() else 0
    code2, out2 = _run(["powershell", "-NoProfile", "-Command", "Get-Process realesrgan-ncnn-vulkan -ErrorAction SilentlyContinue | "
                        "Measure-Object | ForEach-Object { $_.Count }"], timeout=60)
    upscaling = out2.strip().startswith(("1", "2", "3"))
    last = ""
    lf = P["dir"] / "render.log"
    if lf.exists():
        lines = [l for l in lf.read_text(encoding="utf-8", errors="replace").splitlines() if "Saved:" in l]
        last = lines[-1] if lines else ""
    qi = [x for x in _studio().queue_items() if x["slug"] == P["dir"].name]
    st = {"frames_done": n, "running": running, "last": last,
          "queue": (qi[-1]["state"] if qi else "not queued"), "queue_position": _studio().queue_position(P["dir"].name)}
    if n_lo: st.update({"frames_50pct_rendered": n_lo, "ai_upscaling": upscaling,
                        "note": "frames_done = upscaled 1080x1920 frames (filled by the AI step after rendering)"})
    return json.dumps(st)


# ------------------------------------------------------------------ final
@server.tool()
def finalize_video(slug: str, title: str, sfx: list[dict] | None = None, music_volume: float = 0.13, fps: int = 24, music: str = "") -> list:
    """Build word-by-word captions (Arial Black 96, white + black outline, pop-in) from words.json and mux frames + voice + looped
    music (`music` = a name from list_music, e.g. "the_creep"; NEVER TEMPOREX Numbers) (+ optional SFX: [{"file": "backrooms/monster/x.wav",
    "time": 12.3, "volume": 0.5}, ...] — paths from list_sfx; prefixes fight/ and backrooms/ select those libraries), fade out, save
    work/<slug>/<slug>_final.mp4 and Downloads/<title>.mp4. Returns a strip of 6 frames from the final video to check."""
    P = _paths(slug)
    frames = sorted(P["frames"].glob("f_*.png"))
    if not frames:
        return ["no frames rendered yet"]
    dur = len(frames) / fps
    words = json.load(open(P["words"], encoding="utf-8"))

    def ts(t):
        return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    lines = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
             "Style: W,Arial Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,8,3,2,60,60,610,1",
             "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for i, w in enumerate(words):
        txt = re.sub(r"[^\w'’$-]", "", w["w"])
        if not txt:
            continue
        s = w["s"]; e = max(words[i + 1]["s"] if i + 1 < len(words) else w["e"] + 0.8, s + 0.12)
        lines.append(f"Dialogue: 0,{ts(s)},{ts(e)},W,,0,0,0,,{{\\fscx80\\fscy80\\t(0,80,\\fscx100\\fscy100)}}{txt}")
    (P["dir"] / "captions.ass").write_text("\n".join(lines), encoding="utf-8")
    first = int(re.search(r"(\d+)", frames[0].stem).group(1))
    cmd = [FF, "-y", "-v", "error", "-framerate", str(fps), "-start_number", str(first), "-i", str(P["frames"] / "f_%04d.png"),
           "-i", str(P["voice"]), "-stream_loop", "-1", "-i", str(_music(music))]
    sfx = sfx or []
    for s in sfx:
        cmd += ["-i", str(_sfx_path(s["file"]))]
    fc = [f"[0:v]ass=captions.ass,fade=t=out:st={dur - 0.9:.2f}:d=0.9[v]",
          f"[2:a]volume={music_volume},afade=t=out:st={dur - 2:.2f}:d=2[m]", "[1:a]volume=1.0[vo]"]
    mix = ["[vo]", "[m]"]
    for k, s in enumerate(sfx):
        ms = int(float(s.get("time", 0)) * 1000)
        fc.append(f"[{3 + k}:a]volume={s.get('volume', 0.5)},adelay={ms}|{ms}[s{k}]"); mix.append(f"[s{k}]")
    fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:dropout_transition=0:normalize=0[a]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "medium",
            "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(P["out"])]
    code, out = _run(cmd, timeout=1800, cwd=str(P["dir"]))
    if code != 0:
        return ["ffmpeg failed:\n" + out[-3000:]]
    safe = re.sub(r'[\\/:*?"<>|]', "", title).strip().replace(" ", "_") or P["dir"].name
    dst = DOWNLOADS / f"{safe}.mp4"; shutil.copy2(P["out"], dst)
    shutil.copy2(P["out"], KIT / "examples" / f"{P['dir'].name}_{safe}.mp4")
    from PIL import Image as PI
    strip = PI.new("RGB", (270 * 6, 480))
    for k in range(6):
        t = dur * (k + 0.5) / 6
        jp = P["dir"] / f"chk_{k}.jpg"
        _run([FF, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(P["out"]), "-frames:v", "1", "-vf", "scale=270:480", str(jp)])
        if jp.exists():
            strip.paste(PI.open(jp), (k * 270, 0))
    sp = P["dir"] / "final_strip.jpg"; strip.save(sp, quality=88)
    return [f"done: {dst} ({dur:.1f} s). Check the strip; then cleanup_frames('{slug}') to free disk space.", _img(sp, 1620)]


@server.tool()
def cleanup_frames(slug: str) -> str:
    """Delete the rendered frame folder of a finished video (only after finalize_video succeeded and the mp4 was checked)."""
    P = _paths(slug)
    if not P["out"].exists():
        return "final mp4 not found; refusing to delete frames"
    shutil.rmtree(P["frames"], ignore_errors=True)
    shutil.rmtree(P["dir"] / "frames_lo", ignore_errors=True)
    return f"deleted {P['frames']} (+ frames_lo)"


# ------------------------------------------------------------------ CapCut text-to-speech automation (Windows)
# Positions are fractions of the PRIMARY SCREEN with CapCut maximized (measured on this PC). The generate button is found by colour.
CC = {"text_card": (0.1195, 0.149), "drop": (0.70, 0.600), "tab_text": (0.7005, 0.066), "tab_tts": (0.850, 0.066),
      "textbox": (0.8516, 0.19), "panel_blank": (0.893, 0.537), "adam": (0.7074, 0.2564)}
if os.name == "nt":
    import ctypes
    import ctypes.wintypes as _w
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try: ctypes.windll.user32.SetProcessDPIAware()
        except Exception: pass
    _u = ctypes.windll.user32


def _cc_hwnd():
    found = []
    def cb(h, l):
        n = _u.GetWindowTextLengthW(h)
        if _u.IsWindowVisible(h) and n:
            b = ctypes.create_unicode_buffer(n + 1); _u.GetWindowTextW(h, b, n + 1)
            if b.value == "CapCut":
                ex = _u.GetWindowLongW(h, -20)
                overlay = bool(ex & 0x8) or bool(ex & 0x80000) or bool(ex & 0x20)   # topmost / layered / transparent helper windows
                found.append((0 if overlay else 1, h))
        return True
    _u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, _w.HWND, _w.LPARAM)(cb), 0)
    return max(found)[1] if found else None   # the real editor frame (CapCut also has an invisible topmost overlay window)


def _pid(h):
    pid = _w.DWORD(); _u.GetWindowThreadProcessId(h, ctypes.byref(pid)); return pid.value


def _cc_is_front(h=None):
    h = h or _cc_hwnd()
    fg = _u.GetForegroundWindow()
    return bool(h) and bool(fg) and (fg == h or _pid(fg) == _pid(h))


def _studio():
    import importlib.util
    spec = importlib.util.spec_from_file_location("studio", TOOLS / "studio.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


AGENT = os.environ.get("ROBOX_AGENT", f"mcp-{os.getpid()}")


@server.tool()
def studio_board() -> str:
    """Shared job board of ALL agents making videos at the same time (slug, state, owner)."""
    return _studio().board_text()


@server.tool()
def job_add(title: str, rule: str = "", notes: str = "") -> str:
    """Add a new video job (use a topic that passed topic_check). Returns the job with its slug."""
    return json.dumps(_studio().job_add(title, rule, notes, added_by=AGENT), ensure_ascii=False)


@server.tool()
def job_claim(agent: str, slug: str = "") -> str:
    """Claim your OWN video job (agent = your unique name, e.g. 'opencode1', 'antigravity', 'qwen'). Never work on another agent's slug."""
    return json.dumps(_studio().job_claim(agent, slug), ensure_ascii=False)


@server.tool()
def job_update(slug: str, agent: str, state: str, note: str = "") -> str:
    """Report progress: state = script|voice|anim|preview_ok|render_queued|rendered|final|upload_queued|failed|open (open = give it back)."""
    return json.dumps(_studio().job_update(slug, agent, state, note), ensure_ascii=False)


def _cc_focus():
    """Bring CapCut to the front, maximized. Raises (and touches nothing) if Windows refuses or another agent is using CapCut."""
    ok, msg = _studio().lock_acquire("capcut", AGENT, ttl_s=300)      # one GUI: only one agent at a time
    if not ok:
        raise RuntimeError(msg + " — do other work and retry later")
    h = _cc_hwnd()
    if not h:
        raise RuntimeError("CapCut window not found — open CapCut with a project (any draft) first")
    k32 = ctypes.windll.kernel32
    for attempt in range(4):
        if _cc_is_front(h) and _u.IsZoomed(h):
            time.sleep(0.3); return h
        fg = _u.GetForegroundWindow()
        t_fg = _u.GetWindowThreadProcessId(fg, None); t_me = k32.GetCurrentThreadId()
        _u.AttachThreadInput(t_me, t_fg, True)
        try:
            if attempt >= 2:                          # minimize/restore forces activation
                _u.ShowWindow(h, 6); time.sleep(0.3)
            _u.ShowWindow(h, 9); time.sleep(0.15); _u.ShowWindow(h, 3)
            _u.keybd_event(0x12, 0, 0, 0); _u.keybd_event(0x12, 0, 2, 0)
            _u.BringWindowToTop(h); _u.SetForegroundWindow(h); _u.SetActiveWindow(h)
        finally:
            _u.AttachThreadInput(t_me, t_fg, False)
        time.sleep(0.7)
    if not _cc_is_front(h):
        raise RuntimeError("Windows did not let CapCut come to the front; click the CapCut window once, then retry")
    return h


def _guard():
    """Before every click/key: make sure CapCut is in front (other apps, e.g. the agent's own window, may steal focus)."""
    if not _cc_is_front():
        _cc_focus()                      # raises if Windows refuses -> nothing gets clicked in another app
        time.sleep(0.3)
    if not _cc_is_front():
        raise RuntimeError("CapCut lost focus (another window came in front) - stopped without touching anything else")


def _scr():
    return _u.GetSystemMetrics(0), _u.GetSystemMetrics(1)


def _px(fx, fy):
    W, H = _scr(); return int(fx * W), int(fy * H)


def _mouse(x, y, down_up=True, double=False):
    _guard()
    _u.SetCursorPos(x, y); time.sleep(0.25)
    for _ in range(2 if double else 1):
        _u.mouse_event(2, 0, 0, 0, 0); time.sleep(0.06); _u.mouse_event(4, 0, 0, 0, 0); time.sleep(0.08)


def _drag(a, b):
    _guard()
    _u.SetCursorPos(*a); time.sleep(0.3); _u.mouse_event(2, 0, 0, 0, 0); time.sleep(0.25)
    for k in range(1, 21):
        _u.SetCursorPos(int(a[0] + (b[0] - a[0]) * k / 20), int(a[1] + (b[1] - a[1]) * k / 20)); time.sleep(0.03)
    time.sleep(0.3); _u.mouse_event(4, 0, 0, 0, 0)


def _keys(*vks):
    _guard()
    for v in vks: _u.keybd_event(v, 0, 0, 0); time.sleep(0.03)
    for v in reversed(vks): _u.keybd_event(v, 0, 2, 0); time.sleep(0.03)
    time.sleep(0.2)


def _clip(text):
    k32 = ctypes.windll.kernel32
    k32.GlobalAlloc.restype = ctypes.c_void_p; k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = [ctypes.c_void_p]; k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    _u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    data = text.encode("utf-16-le") + b"\x00\x00"
    for _ in range(10):
        if _u.OpenClipboard(0): break
        time.sleep(0.1)
    _u.EmptyClipboard()
    hmem = k32.GlobalAlloc(0x0042, len(data)); p = k32.GlobalLock(hmem)
    ctypes.memmove(p, data, len(data)); k32.GlobalUnlock(hmem)
    _u.SetClipboardData(13, hmem); _u.CloseClipboard()


def _grab():
    from PIL import ImageGrab
    return ImageGrab.grab(all_screens=False)


def _teal_center(im, box):
    """Centre of the teal (CapCut accent) pixels inside box=(fx0,fy0,fx1,fy1) or None."""
    W, H = im.size
    x0, y0, x1, y1 = int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)
    crop = im.crop((x0, y0, x1, y1)).convert("RGB")
    xs, ys = [], []
    px = crop.load()
    for y in range(0, crop.size[1], 2):
        for x in range(0, crop.size[0], 2):
            r, g, b = px[x, y]
            if r < 90 and g > 150 and b > 150 and abs(g - b) < 60:
                xs.append(x); ys.append(y)
    if len(xs) < 30:
        return None
    return (x0 + sum(xs) / len(xs)) / W, (y0 + sum(ys) / len(ys)) / H


def _tts_wavs():
    return {f: f.stat().st_mtime for f in (Path(p) for p in glob.glob(str(CAPCUT_DRAFTS / "*" / "textReading" / "*.wav")))}


def _shot_img(grid=True) -> Image:
    from PIL import ImageDraw
    im = _grab().convert("RGB")
    if grid:
        d = ImageDraw.Draw(im); W, H = im.size
        for k in range(1, 10):
            d.line([(W * k / 10, 0), (W * k / 10, H)], fill=(255, 0, 255), width=1)
            d.line([(0, H * k / 10), (W, H * k / 10)], fill=(255, 0, 255), width=1)
            d.text((W * k / 10 + 3, 3), f"{k / 10:.1f}", fill=(255, 255, 0)); d.text((3, H * k / 10 + 3), f"{k / 10:.1f}", fill=(255, 255, 0))
    im.thumbnail((1600, 1600))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=80)
    return Image(data=buf.getvalue(), format="jpeg")


@server.tool()
def capcut_screenshot(grid: bool = True) -> Image:
    """Screenshot of the screen with CapCut in front (magenta grid labelled in screen fractions 0.1..0.9). Use with capcut_click."""
    _cc_focus()
    return _shot_img(grid)


@server.tool()
def capcut_click(fx: float, fy: float, double: bool = False) -> Image:
    """Click CapCut at screen fractions (fx, fy) (0..1, read from capcut_screenshot's grid). Returns a new screenshot."""
    _cc_focus(); _mouse(*_px(fx, fy), double=double); time.sleep(1.0)
    return _shot_img()


@server.tool()
def capcut_drag(fx1: float, fy1: float, fx2: float, fy2: float) -> Image:
    """Drag in CapCut from (fx1, fy1) to (fx2, fy2) (screen fractions). Returns a screenshot."""
    _cc_focus(); _drag(_px(fx1, fy1), _px(fx2, fy2)); time.sleep(1.2)
    return _shot_img()


@server.tool()
def capcut_paste(text: str, select_all_first: bool = True) -> Image:
    """Paste text into the currently focused CapCut text field (Ctrl+A then Ctrl+V). Click/double-click into the text box first."""
    _clip(text)
    if select_all_first: _keys(0x11, 0x41)
    _keys(0x11, 0x56); time.sleep(1.0)
    return _shot_img()


def _tts_once(text: str, log: list) -> str | None:
    before = _tts_wavs()
    _cc_focus()
    _keys(0x1B)                                                     # Esc: clear selection
    _drag(_px(*CC["text_card"]), _px(*CC["drop"])); time.sleep(2.0)  # new 'Varsayılan metin' clip (selected)
    _cc_focus(); _mouse(*_px(*CC["tab_text"])); time.sleep(1.5)
    _mouse(*_px(*CC["textbox"]), double=True); time.sleep(0.6)
    _clip(text); _keys(0x11, 0x41); _keys(0x11, 0x56); time.sleep(1.2)
    _cc_focus(); _mouse(*_px(*CC["panel_blank"])); time.sleep(0.8)
    _mouse(*_px(*CC["tab_tts"])); time.sleep(3.0)
    for _ in range(3):                                             # select Adam (verify teal outline on the tile)
        _cc_focus(); _mouse(*_px(*CC["adam"])); time.sleep(2.0)
        if _teal_center(_grab(), (0.685, 0.20, 0.735, 0.31)):
            break
    btn = None
    for _ in range(3):
        btn = _teal_center(_grab(), (0.88, 0.40, 0.995, 0.60))
        if btn: break
        time.sleep(1.0)
    if not btn:
        log.append("generate button not found"); return None
    for attempt in range(4):                                       # 'Konuşma oluştur' often needs 2 clicks
        _cc_focus(); _mouse(*_px(*btn)); time.sleep(1.2); _mouse(*_px(*btn))
        t0 = time.time()
        while time.time() - t0 < 45:
            new = [f for f, m in _tts_wavs().items() if f not in before]
            if new:
                time.sleep(2.0)
                return str(max(new, key=lambda f: f.stat().st_mtime))
            time.sleep(1.5)
        log.append(f"generate attempt {attempt + 1}: no new wav yet")
    return None


@server.tool()
def capcut_tts(text: str) -> list:
    """Fully automatic: makes ONE CapCut text-to-speech clip with the 'Adam' voice from `text` (< 500 chars) and returns the new wav path.
    The user must not touch mouse/keyboard while it runs (~30-60 s). On failure returns a screenshot: then use capcut_screenshot /
    capcut_click / capcut_drag / capcut_paste to do it step by step (new 'Varsayılan metin' clip -> Metin tab -> paste -> Metin okuma
    tab -> Adam -> Konuşma oluştur), and capcut_latest_wavs to pick up the file. Do NOT change speed in CapCut (build_voice does 1.2x)."""
    if len(text) > 495:
        return ["text too long for CapCut TTS (max ~495 chars); use split_script first"]
    log = []
    try:
        wav = _tts_once(text, log)
    except RuntimeError as e:
        return [f"stopped: {e}"]
    if wav:
        return [json.dumps({"wav": wav, "log": log})]
    return [json.dumps({"wav": None, "log": log}), _shot_img()]


@server.tool()
def capcut_voice_script(slug: str) -> list:
    """Split scripts/<slug>_script.md into chunks, generate every chunk with CapCut Adam (capcut_tts) in order, then run build_voice.
    Returns the sentence timeline. If a chunk fails it stops and returns which chunk + a screenshot so you can finish it manually."""
    P = _paths(slug)
    _run([PY, str(TOOLS / "chunk_script.py"), str(P["script"]), str(P["dir"] / "chunks"), "470"])
    chunks = [(P["dir"] / "chunks" / f"chunk{i}.txt").read_text(encoding="utf-8") for i in range(1, 50) if (P["dir"] / "chunks" / f"chunk{i}.txt").exists()]
    wavs = []
    for i, c in enumerate(chunks, 1):
        log = []
        try:
            w = _tts_once(c, log)
        except RuntimeError as e:
            return [f"stopped at chunk {i}: {e}. Done so far: {wavs}"]
        if not w:
            return [f"chunk {i}/{len(chunks)} failed ({log}). Done so far: {wavs}. Finish it manually, then build_voice(slug, wavs).", _shot_img()]
        wavs.append(w)
    return [build_voice(slug, wavs)]


# ------------------------------------------------------------------ youtube (upload + schedule with the owner's cookies)
YT = TOOLS / "youtube_upload.py"
YT_DIR = WORK / "_youtube"


def _yt():
    import importlib.util
    spec = importlib.util.spec_from_file_location("youtube_upload", YT)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


@server.tool()
def youtube_setup() -> str:
    """How to connect the YouTube channel (cookies) and use the upload queue. Call this first if uploads fail with 'no cookies'."""
    y = _yt()
    cf = y.cookie_file()
    return textwrap.dedent(f"""
    Cookies: {'FOUND ' + cf.name if cf else 'MISSING'}  (folder: {y.SECRETS})
    1. In Chrome/Edge, log in to youtube.com with the ROBOX IN THIS WORLD channel.
    2. Install a cookie export extension (e.g. "Get cookies.txt LOCALLY" or "Cookie-Editor"), open youtube.com, export.
    3. Save the file as {y.SECRETS / 'youtube_cookies.txt'} (Netscape .txt) or youtube_cookies.json.
       The cookies = full access to the account. Never paste them in chat, never share them.
    4. youtube_check_login() -> shows the channel name.
    Queue: finished videos go into {y.QUEUE} (youtube_queue(add_video=...)); oldest first. Optional <video>.json with title/description.
    Upload: youtube_plan(today=2, tomorrow=2) to see the schedule, then youtube_schedule(today=2, tomorrow=2), then youtube_upload_status().
    """).strip()


@server.tool()
def youtube_queue(add_video: str = "", slug: str = "", title: str = "", description: str = "") -> str:
    """List the upload queue. add_video = path of a finished mp4 to copy into the queue; slug = its video (e.g. 'video05').
    Title, description (hook + rule + comment question + subscribe line) and hashtags/tags are GENERATED from
    scripts/<slug>_script.md automatically (also matched by file name); title/description here override them.
    The metadata is saved as upload_queue/<video>.json (edit it if needed)."""
    y = _yt()
    msg = y.add_to_queue(add_video, title, description, slug) + "\n\n" if add_video else ""
    q = y.queue()
    rows = [f"{i + 1}. {Path(x['file']).name}  |  {x['title']}  |  {x['description'].splitlines()[-1]}" for i, x in enumerate(q)]
    return msg + (f"{len(q)} video(s) in queue:\n" + "\n".join(rows) if q else f"queue is empty ({y.QUEUE})")


# ------------------------------------------------------------------ trends + topics (what gets millions of views)
TR = TOOLS / "trends.py"


def _tr():
    import importlib.util
    spec = importlib.util.spec_from_file_location("trends", TR)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


@server.tool()
def trend_research(refresh: bool = False, min_views: int = 3_000_000, top: int = 30) -> str:
    """Top 'In this world' style Roblox Shorts on YouTube right now (>= min_views), with view counts, channels and title
    patterns. Data is cached 48 h (data/trends.json); refresh=True (or no data) starts a new scan in the background (~4 min)."""
    t = _tr()
    d = t.load()
    if refresh or not d or d.get("age_hours", 99) > 48 or d.get("min_views") != min_views:
        YT_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.Popen([PY, str(TR), "scan", f"min_views={min_views}"], stdout=open(YT_DIR / "trends_scan.txt", "w"),
                         stderr=subprocess.STDOUT, creationflags=NOWIN, cwd=str(TOOLS))
        old = f"\n\n(old data from {d['fetched']}):\n" + t.top_text(top) if d else ""
        return "scan started in the background (~4 min) -> call trend_research() again." + old
    return t.top_text(top)


@server.tool()
def topic_ideas(count: int = 5) -> str:
    """Brief for inventing NEW topics that can reach 1M+ views: the top hits (>= 3M), their title patterns, our used
    topics and the rules. Write `count` ideas from it, run topic_check on each, keep only GOOD + not similar ones."""
    t = _tr()
    d = t.load()
    if not d: return "no trend data yet -> trend_research() first"
    return textwrap.dedent(f"""
    WRITE {count} NEW "In this world" topics. Each = a TITLE + ONE RULE SENTENCE + a TWIST.
    What the >= {d['min_views']:,}-view hits have in common (study, never copy):
    - one strange LAW of the world in the title ("In This World, MUSIC is deadly", "He Could GLOW, But Only When He Was Embarrassed",
      "They have to carry their statue", "You Can PAUSE Anyone, But Only For 10 Seconds")
    - the rule is VISIBLE in the first 2 seconds (glow, number, colour, statue, shadow, clone...)
    - ONE word in CAPS, one emoji at the end, short title (~50 chars)
    - a relatable kid world (school, family, best friend, crush) + an emotional twist at 75% + a last line that flips the first
    RULES: never reuse a hit's rule or our own (list below); change BOTH the rule and the visible effect, not just the words.
    Then call topic_check(title, rule) for every idea: keep only verdict GOOD (>= 8/10, nothing too similar).

    TOP HITS:
    {t.top_text(25)}

    OUR VIDEOS (do not repeat):
    """).strip() + "\n" + "\n".join(t.our_topics())


@server.tool()
def topic_check(title: str, rule: str = "") -> str:
    """Is this topic original (not too close to a top hit or one of our videos) and does it follow the 1M checklist?"""
    c = _tr().check(title, rule)
    near = "\n".join(f"  {x['sim']:.2f}  {x['views'] / 1e6:.1f}M  {x['title']}" for x in c["closest_hits"])
    ours = "\n".join(f"  {x['sim']:.2f}  {x['topic'][:110]}" for x in c["closest_ours"])
    fix = "\n".join("  - " + f for f in c["fix"]) or "  (nothing)"
    return f"{c['verdict']}   score {c['score']}/{c['max']}\nclosest hits:\n{near}\nclosest of ours:\n{ours}\nimprove:\n{fix}"


@server.tool()
def youtube_plan(today: int = 0, tomorrow: int = 0, day_after: int = 0, times: str = "") -> str:
    """Dry run: which queued video would be published when. today/tomorrow/day_after = how many videos that day.
    times='13:00,19:00' forces clock times (used when the count per day matches). Nothing is uploaded."""
    y = _yt()
    return y.plan_text(y.plan(today, tomorrow, day_after, times))


@server.tool()
def youtube_check_login(show_browser: bool = False) -> list:
    """Open YouTube Studio with the saved cookies and report the logged-in channel (no changes to the channel)."""
    r = subprocess.run([PY, "-I", str(YT), "check"] + (["show"] if show_browser else []), capture_output=True, text=True,
                       timeout=300, creationflags=NOWIN)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return [f"login check failed: {(r.stderr or r.stdout)[-800:]}"]
    out = [f"logged in: {d['ok']}  channel: {d.get('channel') or '?'}  ({d.get('url')})"]
    if d.get("screenshot") and Path(d["screenshot"]).exists(): out.append(_img(Path(d["screenshot"]), 1200))
    return out


@server.tool()
def youtube_schedule(today: int = 0, tomorrow: int = 0, day_after: int = 0, times: str = "", show_browser: bool = False) -> str:
    """UPLOAD + SCHEDULE videos from the queue to the YouTube channel (publishes content: only when the owner asked for it).
    Example: today=2, tomorrow=2 -> 2 videos go out today, 2 tomorrow, spread 11:00-21:00 (or at `times`).
    Runs in the background; follow it with youtube_upload_status(). Uploaded files move to upload_queue/done/."""
    y = _yt()
    p = y.plan(today, tomorrow, day_after, times)
    if not any(x["file"] for x in p):
        return "nothing to upload: " + y.plan_text(p)
    if not y.cookie_file() and not y.PROFILE.exists():
        return "no cookies yet -> youtube_setup()"
    args = [PY, "-I", str(YT), "run", f"today={today}", f"tomorrow={tomorrow}", f"day_after={day_after}"]
    if times: args.append(f"times={times}")
    if show_browser: args.append("show")
    YT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.Popen(args, stdout=open(YT_DIR / "run_stdout.txt", "w"), stderr=subprocess.STDOUT, creationflags=NOWIN)
    return "started in background:\n" + y.plan_text(p) + "\n-> check with youtube_upload_status() (each video takes ~1-3 min)"


@server.tool()
def youtube_upload_status() -> list:
    """Progress / result of the last youtube_schedule run (log, links, last screenshot)."""
    y = _yt()
    log = y.RUN_LOG.read_text(encoding="utf-8") if y.RUN_LOG.exists() else "no run yet"
    out = [log[-2500:]]
    if y.RUN_RESULT.exists():
        res = json.loads(y.RUN_RESULT.read_text(encoding="utf-8"))
        out.append("RESULT:\n" + "\n".join(
            f"{'OK ' if r.get('ok') else 'FAIL'} {r.get('when', '')} {r.get('file', '')} {r.get('url', '')} {r.get('error', '')}" for r in res))
        last = next((r.get("screenshot") for r in reversed(res) if r.get("screenshot")), None)
        if last and Path(last).exists(): out.append(_img(Path(last), 1200))
    return out



# ------------------------------------------------------------------ FILMS (multi-segment short films, learned on video06)
FILM_KIT = TOOLS / "film"


def _film_dir(slug: str) -> Path:
    return _slug_dir(slug) / "film"


def _film_procs(fd: Path):
    out = []
    ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                         "Get-CimInstance Win32_Process | ? { $_.ProcessId -ne $PID -and $_.Name -notmatch 'powershell|explorer' -and $_.CommandLine -like '*"
                         + str(fd).replace("'", "''") + "*' } | % { $_.ProcessId.ToString() + '|' + $_.Name }"],
                        capture_output=True, text=True, creationflags=NOWIN).stdout
    for line in ps.splitlines():
        if "|" in line:
            pid, name = line.split("|", 1); out.append((int(pid), name.strip()))
    return out


@server.tool()
def film_new(slug: str, title: str, segments: str = "", start_from_example: bool = False) -> str:
    """Start a SHORT FILM (several worlds / chapters, minutes long, horizontal): creates work/<slug>/film with the film kit
    (film_common, wade_fast, steps_extract, post, run_film) + film.json. segments: JSON like {"city":[1,1440],"br":[1441,4560]}
    (global frames, 24 fps; one segment = one world = one Blender run). start_from_example=True also copies video06's four
    real segment scripts as seg_*.py to adapt. Then: write seg_<name>.py per segment -> film_preview -> fix -> film_render.
    READ guide('film') FIRST (speed + safety rules learned the hard way)."""
    fd = _film_dir(slug); fd.mkdir(parents=True, exist_ok=True)
    for f in ("film_common.py", "wade_fast.py", "steps_extract.py", "post.py", "run_film.py"):
        shutil.copy2(FILM_KIT / f, fd / f)
    cfg = json.loads((FILM_KIT / "film.example.json").read_text(encoding="utf-8"))
    cfg.update({"title": title, "out_name": "RoboxKit_" + re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_") + ".mp4",
                "cards": [], "music": [], "sfx": [], "loops": [], "rerender": [], "steps": {}})
    if segments:
        cfg["segments"] = json.loads(segments)
    cfg["last_frame"] = max(v[1] for v in cfg["segments"].values())
    if not (fd / "film.json").exists():
        (fd / "film.json").write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    made = []
    for seg in cfg["segments"]:
        p = fd / f"seg_{seg}.py"
        ex = FILM_KIT / "examples_video06" / f"seg_{seg}.py"
        if p.exists(): continue
        if start_from_example and ex.exists():
            p.write_text(ex.read_text(encoding="utf-8").replace(r"C:\RoboxKit\work\video06\film", str(fd)), encoding="utf-8")
        else:
            a, b = cfg["segments"][seg]
            p.write_text(f'"""{title} - segment {seg} (film frames {a}-{b})."""\n'
                         f'exec(open(r"{fd / "film_common.py"}", encoding="utf-8").read(), globals())\n'
                         f'# 1) world: maps.apply_map(...) / backrooms_vr(...) / poolrooms / suburb ... + unkey_view(0)\n'
                         f'F0, F1 = seg_range("{seg}")\npark_all(F0, CAST4)\npurge_unused()     # FIRST, before any per-frame work\n'
                         f'# 2) animation + cameras with the anim_pro helpers (guide("animation")) and shot/move/close\n'
                         f'finish("{seg}")\n', encoding="utf-8")
        made.append(p.name)
    return (f"film folder: {fd}\nfilm.json: segments {cfg['segments']}, out {cfg['out_name']}\nsegment scripts: {made or 'kept existing'}\n"
            "Next: edit seg_*.py, film.json (cards/music/sfx/steps), film_preview(slug, seg), film_render(slug).")


@server.tool()
def film_preview(slug: str, segment: str, frames: str = "") -> str:
    """Builds one segment and renders a still for every shot (or the given frames "3640,3700") in the BACKGROUND, hidden.
    Returns at once; call film_previews(slug, segment) a few minutes later for the contact sheet (and any error)."""
    fd = _film_dir(slug); src = fd / f"seg_{segment}_prev_src.blend"
    shutil.copy2(KIT / json.loads((fd / "film.json").read_text(encoding="utf-8")).get("source_blend", r"blender\video05_ik_scene.blend"), src)
    for p in (fd / "prev").glob(f"{segment}_*.png") if (fd / "prev").exists() else []:
        p.unlink()
    args = [str(BLENDER), "-b", str(src), "--python", str(fd / f"seg_{segment}.py"), "--", "stills"] + ([frames] if frames else [])
    subprocess.Popen(args, stdout=open(fd / f"log_prev_{segment}.txt", "w"), stderr=subprocess.STDOUT, creationflags=NOWIN)
    return f"preview of {segment} started (hidden). Typical: 3-10 min. Then film_previews('{slug}', '{segment}')."


@server.tool()
def film_previews(slug: str, segment: str) -> list:
    """Contact sheet of the preview stills of a segment (+ the error if the build failed)."""
    from PIL import Image as PILImage, ImageDraw as _D
    fd = _film_dir(slug); fs = sorted((fd / "prev").glob(f"{segment}_*.png")) if (fd / "prev").exists() else []
    log = (fd / f"log_prev_{segment}.txt").read_text(encoding="utf-8", errors="ignore") if (fd / f"log_prev_{segment}.txt").exists() else ""
    err = "\n".join(l for l in log.splitlines() if ('.py", line' in l and "addon" not in l) or "Error:" in l)[-1500:]
    if not fs:
        return [f"no stills yet. {'ERROR:\n' + err if err else 'still building (check again in a few minutes)'}"]
    W, H, cols = 400, 225, 5; rows = (len(fs) + cols - 1) // cols
    sheet = PILImage.new("RGB", (W * cols, H * rows))
    for i, f in enumerate(fs):
        im = PILImage.open(f).convert("RGB").resize((W, H)); _D.Draw(im).text((6, 6), f.stem.split("_")[-1], fill=(255, 255, 0))
        sheet.paste(im, ((i % cols) * W, (i // cols) * H))
    out = fd / f"prev_{segment}.jpg"; sheet.save(out, quality=88)
    return [f"{len(fs)} stills" + (f"\nwarnings/errors:\n{err}" if err else ""), _img(out, 2000)]


@server.tool()
def film_render(slug: str, parallel: int = 2, segments: str = "all", post: bool = True) -> str:
    """Full render of the film in the background: run_film.py renders the segments (2 Blenders at once on 16 GB RAM),
    resumes from existing frames (safe to call again after a crash), keeps the PC awake, opens NO windows, then post
    (rerender fixes -> AI upscale -> chapter cards -> footsteps/SFX/music -> mp4 in Downloads). Watch with film_status."""
    fd = _film_dir(slug)
    for pid, name in _film_procs(fd):
        if "run_film" in name or name.lower().startswith("pythonw"):
            return f"already running (pid {pid}) -> film_status('{slug}')"
    for f in ("film_common.py", "wade_fast.py", "steps_extract.py", "post.py", "run_film.py"):
        if not (fd / f).exists(): shutil.copy2(FILM_KIT / f, fd / f)
    pyw = Path(PY).with_name("pythonw.exe")
    subprocess.Popen([str(pyw if pyw.exists() else PY), str(fd / "run_film.py"), str(fd), str(parallel), segments, "1" if post else "0"],
                     creationflags=NOWIN, cwd=str(fd))
    return f"film render started in the background ({parallel} parallel). film_status('{slug}') for progress + ETA."


@server.tool()
def film_status(slug: str) -> str:
    """Progress of a film: frames per segment, render speed, ETA, post step, errors in the logs, the final mp4."""
    fd = _film_dir(slug)
    if not (fd / "film.json").exists():
        return f"no film here: {fd / 'film.json'} missing -> film_new('{slug}', title, segments) first"
    cfg = json.loads((fd / "film.json").read_text(encoding="utf-8"))
    lo = fd / "frames_lo"; have = {int(p.stem) for p in lo.glob("*.png") if p.stat().st_size > 0} if lo.exists() else set()
    rows = []
    for seg, (a, b) in cfg["segments"].items():
        n = sum(1 for f in range(a, b + 1) if f in have); rows.append(f"{seg:>8}: {n}/{b - a + 1} ({100 * n // (b - a + 1)}%)")
    times = sorted(p.stat().st_mtime for p in lo.glob("*.png")) if lo.exists() else []
    rate = ""
    if len(times) > 40:
        rec = [t for t in times if t > times[-1] - 600]
        if len(rec) > 5:
            spf = (rec[-1] - rec[0]) / (len(rec) - 1); left = cfg["last_frame"] - len(have)
            rate = f"speed {spf:.1f} s/frame (all Blenders together), render left ~{left * spf / 60:.0f} min + post ~30-45 min"
    st = json.loads((fd / "run_status.json").read_text()) if (fd / "run_status.json").exists() else {}
    errs = []
    for lg in fd.glob("log_*.txt"):
        t = lg.read_text(encoding="utf-8", errors="ignore")
        bad = [l for l in t.splitlines() if '.py", line' in l and "addon" not in l]
        if bad: errs.append(f"{lg.name}: {bad[-1].strip()}")
    post = (fd / "post_status.txt").read_text(encoding="utf-8").strip().splitlines()[-3:] if (fd / "post_status.txt").exists() else []
    mp4 = Path.home() / "Downloads" / cfg["out_name"]
    return "\n".join([f"state: {st.get('state', 'not started')}  running: {st.get('running')}  queue: {st.get('queue')}  (updated {st.get('updated')})"]
                     + rows + ([rate] if rate else []) + (["post: " + " | ".join(post)] if post else [])
                     + (["ERRORS:"] + errs if errs else []) + ([f"FINAL: {mp4} ({mp4.stat().st_size // 1_000_000} MB)"] if mp4.exists() else []))


@server.tool()
def film_stop(slug: str) -> str:
    """Stops ONLY this film's runner and its Blenders (finished frames stay; film_render resumes later)."""
    fd = _film_dir(slug); killed = []
    for pid, name in _film_procs(fd):
        subprocess.run(["taskkill", "/PID", str(pid), "/F", "/T"], capture_output=True, creationflags=NOWIN); killed.append(f"{pid} {name}")
    return "stopped: " + (", ".join(killed) or "nothing was running")


@server.tool()
def inthisworld_auto_topic(count: int = 8) -> str:
    """AUTOMATIC 'In this world' topic finder: refreshes the YouTube trend data when it is older than 48 h, then returns the
    brief. YOU then: write `count` candidates (title + rule + twist), topic_check every one, pick the best GOOD one
    (highest score, lowest similarity), and start it with new_video(slug, base="ik", map=<a NEW realistic map>) and the
    realism + animation rules (guide('realism_vfx'), guide('animation')). Never copy a hit; never reuse our topics."""
    t = _tr(); d = t.load()
    if not d or d.get("age_hours", 99) > 48:
        YT_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.Popen([PY, str(TR), "scan", "min_views=3000000"], stdout=open(YT_DIR / "trends_scan.txt", "w"),
                         stderr=subprocess.STDOUT, creationflags=NOWIN, cwd=str(TOOLS))
        if not d: return "trend scan started (~4 min, background) -> call inthisworld_auto_topic() again."
    return ("AUTO TOPIC PIPELINE: 1) write candidates from the brief  2) topic_check each  3) pick the best GOOD  4) new_video\n"
            "5) realistic look: IK cast, new photo map/HDRI, SBS sky in reflections, VFX as in guide('realism_vfx'), animation as in guide('animation')\n\n"
            + topic_ideas(count))


@server.tool()
def yt_report() -> str:
    """The latest YouTube competitor analysis (Gneef, RyoRants, Zeeflay, Mashles, Ryex, Beans + OUR channel): median and
    top views, best posting hours, winning title patterns, best length. READ THIS before choosing a topic and a title."""
    p = KIT / "data" / "yt_report.md"
    if not p.exists(): return "no analysis yet -> yt_analyze()"
    age = (time.time() - p.stat().st_mtime) / 3600
    return (f"(analysis is {age:.0f} h old{' — run yt_analyze() to refresh' if age > 72 else ''})\n\n" + p.read_text(encoding="utf-8"))[:12000]


@server.tool()
def yt_analyze(channels: str = "") -> str:
    """Refresh the YouTube analysis in the BACKGROUND (~5-10 min). channels: '@Gneef @RyoRants ...' (empty = default list).
    Uses the YouTube Data API key from secrets/youtube_api_key.txt if the owner saved one, else yt-dlp. Then yt_report()."""
    args = [PY, str(TOOLS / "yt_analyzer.py"), "analyze"] + channels.split()
    subprocess.Popen(args, stdout=open(KIT / "data" / "yt_run.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT,
                     creationflags=NOWIN, cwd=str(TOOLS), env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return "analysis started in the background; call yt_report() in ~10 min (log: data/yt_run.log)"


# ------------------------------------------------------------------ prompt
@server.prompt()
def make_animation(topic: str = "your choice") -> str:
    """Full brief to make a new ROBOX IN THIS WORLD animation the same way the originals were made."""
    p = (KIT / "PROMPT.md").read_text(encoding="utf-8")
    m = re.search(r"```\n(.*?)```", p, re.S)
    body = m.group(1) if m else p
    return body.replace("{TOPIC or \"your choice\"}", topic).replace("TOPIC", topic)


if __name__ == "__main__":
    server.run("stdio")
