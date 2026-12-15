# Robox In This World Creator Kit

**An open-source production kit for making vertical "In this world…" Roblox-style story Shorts (1080×1920, 24 fps, 45–90 s) with an AI agent — script, voice, animation, render and final mux, driven end-to-end through one MCP server.**

<p align="center">
  <img src="docs/images/with-mcp.png" alt="With MCP: one agent, one MCP server, the whole pipeline runs itself" width="820">
</p>

<p align="center">
  <img src="docs/images/without-mcp.png" alt="Without MCP: manual workflow, every step wired by hand" width="820">
</p>

The kit wraps a real, hand-built animation pipeline (Blender + CapCut + ffmpeg + Roblox Studio) as an **MCP server** (`mcp/robox_mcp.py`). Any MCP-capable agent (OpenCode, Claude Code, Antigravity, Cursor…) connects to it and can then make a complete video the same way it was made originally — no path guessing, no forgotten steps.

---

## What you get

| Path | What it is |
|---|---|
| `mcp/robox_mcp.py` | The MCP server: ~60 tools — `guide`, `new_video`, `split_script`, `capcut_voice_script`, `build_voice`, `preview_shots`, `top_view`, `run_blender_code`, `render_final`, `finalize_video`, `cleanup_frames`, topic research, YouTube scheduling, films… |
| `tools/` | ~80 production scripts (Python for Blender/ffmpeg/PIL, Lua for Roblox Studio): IK rig, `anim_pro` animation, realism/VFX layer, face system, captions, mux, ambience, dashboard. |
| `docs/` | `PIPELINE.md` (how), `LESSONS.md` (every bug and its fix), `MCP_SETUP.md`, `ANIMATION.md`, `REALISM_VFX.md`, `FILM.md`. |
| `roblox/` | `build_avatars.lua` + catalog pools — build the R6 cast inside Roblox Studio. |
| `scripts/` | Example scripts (tone, length, shot lists). |
| `studio_app/` | Source of the multi-agent studio dashboard (C#). |
| `third_party/blender-skills/` | MIT art-direction skill library (arjun988/blender-skills) used for sets and lighting. |
| `assets/` | The small redistributable assets (free font, face pack PNGs, VFX decals). Big assets are built by *you* — see `assets/README.md`. |
| `AGENTS.md`, `PROMPT.md` | The rules the agent must follow, and the prompt to paste. |

## Requirements

- **Blender 5.2** + the **MCP for Blender** addon (`uvx mcp-for-blender install-addon`, then *Start MCP Server* in the sidebar, Sketchfab enabled).
- **Python 3.11+** with `pip install mcp pillow numpy faster-whisper imageio-ffmpeg`.
- **ffmpeg** (on `PATH`, or via the `ROBOX_FFMPEG` env var).
- **Roblox Studio** (with its built-in MCP) to build avatars from the catalog and to pull Toolbox models.
- **CapCut desktop** for the "Adam" text-to-speech voice (a computer-use-capable agent drives it, or you make the voice clips yourself).
- An **MCP-capable AI agent** (OpenCode, Claude Code, Cursor, Antigravity…).

## Install

```bat
:: 1. clone next to the drive root (the tools expect a short path)
git clone https://github.com/<you>/robox-in-this-world-creator-kit.git C:\RoboxKit

:: 2. python deps
pip install mcp pillow numpy faster-whisper imageio-ffmpeg
```

3. Point your agent at the server (`opencode.json` is included — copy it to your agent's config):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "robox": { "type": "local", "command": ["python", "C:\\RoboxKit\\mcp\\robox_mcp.py"], "enabled": true },
    "blender": { "type": "local", "command": ["uvx", "mcp-for-blender"], "enabled": true },
    "roblox_studio": { "type": "local", "command": ["cmd.exe", "/c", "cd /d %LOCALAPPDATA%\\Roblox && .\\mcp.bat"], "enabled": true }
  }
}
```

4. Start **Blender** (addon server running) and **Roblox Studio**, open the folder in your agent, paste the prompt from `PROMPT.md`, and give it a topic.

> Smoke test: `python mcp/test_client.py`

## How a video is made

1. `guide("rules")` + `guide("pipeline")` + `guide("lessons")` — the agent reads the whole playbook.
2. Write an **original** "In this world, …" story → `scripts/<slug>_script.md`.
3. `capcut_voice_script(slug)` — CapCut makes the Adam voice automatically → `build_voice` → sentence timeline.
4. `new_video(slug)` copies a production scene and an example anim script → edit the shot table → `preview_shots` (the agent **looks** at the contact sheet and fixes every shot).
5. `render_final(slug)` → `render_status` → `finalize_video(...)` (word-by-word captions + music + SFX) → `cleanup_frames`.

## What is **not** in the repo

To keep this repo small and legal, the heavy/private pieces are **not** shipped:

- the packed production `.blend` scenes and the large media (HDRIs, music, SFX, example videos);
- the Roblox avatar exports and face sequences;
- `secrets/` (cookies, API keys), `work/` scratch and the upload queue.

You rebuild those yourself — **`assets/README.md`** explains exactly how (export avatars with `roblox/build_avatars.lua`, download CC0 HDRIs from Poly Haven, generate ambience with `tools/make_ambience.py`, and pull sets from **your own** Sketchfab account through the Blender MCP).

## Rights & credits

- Kit code: **MIT** (see `LICENSE`). `third_party/blender-skills` keeps its own MIT license.
- Fonts: *Luckiest Guy* (SIL OFL). Roblox, CapCut, Blender and any third-party sets/assets keep their own licenses — for every CC-BY model you use in a video, credit the author in the description.

---

### Türkçe özet

**Robox In This World Creator Kit**, "In this world…" tarzı dikey Roblox hikâye Shorts'larını bir yapay zekâ ajanıyla baştan sona üretmek için açık kaynak bir kittir. Bütün üretim hattı tek bir MCP sunucusu (`mcp/robox_mcp.py`) olarak sunulur; ajan (OpenCode, Claude Code, Cursor…) bağlanır ve videoyu orijinaliyle aynı şekilde yapar. Büyük dosyalar (sahneler, ses, videolar) ve özel veriler (çerezler, anahtarlar) depoda yoktur; kendi avatar ve asset'lerinizi `assets/README.md`'deki adımlarla oluşturursunuz.
