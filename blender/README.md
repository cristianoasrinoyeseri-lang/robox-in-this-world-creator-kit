# blender/

The packed production scenes (`video02_scene.blend`, `video03_scene.blend`, `video05_ik_scene.blend`)
are **not** shipped in this repo — they are large and they embed the avatar/face assets.

`new_video(slug, base="ik")` (from the MCP server) copies a production scene into `work/<slug>/`.
To have that work you need a scene on disk here.

## Build the scene yourself

```bat
:: 1. import + rig the cast (needs assets/av30/, see ../assets/README.md)
blender -b --python ..\tools\ikrig_build.py -- prepare

:: 2. build the full IK scene
blender -b --python ..\tools\build_ik_scene.py
```

Then open the scene once in Blender, add the skybox / lights / compositor bloom you want
(`docs/PIPELINE.md` §7) and save it as `blender/video05_ik_scene.blend`.

Alternatively start a video from an existing scene and let the agent replace the shot section of the
animation script (`AGENTS.md` → *The `robox` MCP server*).
