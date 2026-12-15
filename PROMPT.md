# Prompt to paste into OpenCode / Antigravity (the robox MCP must be connected)

Short version (the agent pulls everything else from the MCP):
```
Use the robox MCP to make a new ROBOX IN THIS WORLD animation about: TOPIC
First call guide("rules"), guide("pipeline"), guide("lessons"), guide("helpers"), guide("sets") and avatar_sheet(), and read scripts/ + look at examples/ to learn the style. Then follow the workflow in guide("rules") end to end: new_video -> script -> capcut_voice_script (makes the Adam voice in CapCut automatically; tell me before so I don't touch the mouse) -> anim script -> preview_shots (look at every shot and fix problems until clean) -> render_final -> render_status -> finalize_video with a few SFX -> cleanup_frames. Obey every hard rule (original story, R6 avatars, face pack expressions, everything textured, no z-fighting, skybox, cinematic not-too-bright light, moving characters, cameras never inside geometry, word-by-word captions, TEMPOREX music). Never claim something works without looking at a render. Don't ask me questions unless you are blocked.
```

Long version (without relying on MCP prompts):
```
You are working inside the ROBOX IN THIS WORLD animation kit (this folder). First read AGENTS.md, docs/PIPELINE.md, docs/LESSONS.md and docs/MCP_SETUP.md completely, and look at the three finished videos in examples/ (extract a few frames with ffmpeg) and the scripts in scripts/ to learn the style.

Then make one new video end to end, exactly in that style:
1. Invent an ORIGINAL "In this world, ..." story (English, 45-75 s, emotional or funny twist, callback ending). Topic: {TOPIC or "your choice"}. Save it as scripts/videoNN_script.md with a voiceover block, cast table and shot list.
2. Make the Adam voice (CapCut, 1.2x + pitch change via tools/make_voice.py), cut silences, get word timings with tools/word_times.py.
3. Start from a copy of blender/video03_scene.blend (or video02_scene.blend), reuse the rigged R6 cast and face system, add or replace sets from Sketchfab (CC-BY or Free Standard only) or Roblox Toolbox when the story needs them, and write tools/videoNN_anim.py using the shared helpers.
4. Follow every hard rule in AGENTS.md: real R6 Roblox avatars with normal skin and catalog clothes, faces from the face pack with emotions and blinking, everything textured, NO z-fighting, skybox in every outdoor shot, cinematic but not too bright lighting, characters that actually move, cameras that never clip into geometry, word-by-word captions, the TEMPOREX music, and a few well-timed SFX from assets/sfx.
5. Preview every shot (tools/v02_preview.py + contact sheet), inspect the images yourself, fix every problem, repeat until each shot is clean. Do not claim anything works without looking at a render.
6. Render in background Blender, mux with an adapted tools/make_final_v03.py (captions + voice + music + SFX), check frames of the final mp4, save it to %USERPROFILE%\Downloads\<Title>.mp4, list the CC-BY credits for the description, and delete the temporary frame folder.
Do not ask me questions unless you are completely blocked; make sensible decisions and keep going.
```
