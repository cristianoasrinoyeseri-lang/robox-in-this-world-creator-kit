# Tools & MCP servers the agent needs

| Tool | What for | How it was connected here |
|---|---|---|
| **robox** (this kit, `mcp/robox_mcp.py`) | the whole pipeline as tools: guide, new_video, split_script, capcut_latest_wavs, build_voice, preview_shots, top_view, view_image, run_blender_code, apply_animation, render_final, render_status, finalize_video (captions+music+SFX), cleanup_frames, list_sfx, avatar_sheet; prompt `make_animation` | `python C:\RoboxKit\mcp\robox_mcp.py` (needs `pip install mcp pillow numpy faster-whisper`; Blender path via env `ROBOX_BLENDER`, ffmpeg via `ROBOX_FFMPEG`). Installed in OpenCode (`~/.config/opencode/opencode.json`) and Antigravity (`~/.gemini/antigravity/mcp_config.json`, `~/.gemini/config/mcp_config.json`). Smoke test: `python mcp/test_client.py`. |
| **Blender 5.2** + **MCP for Blender** addon | building sets, rigging, animation, preview and final renders; Sketchfab search/import | Addon "Interface: MCP for Blender" (install/update: `uvx mcp-for-blender install-addon`, then in Blender press *Start MCP Server* in the sidebar and tick **Sketchfab**). MCP server command: `uvx mcp-for-blender`. Tools used: `execute_blender_code`, `search_assets`, `import_asset`, `look`. |
| **Roblox Studio MCP** (built into Studio) | building avatars from the catalog, Toolbox assets, screenshots, Lua | Command: `cmd.exe /c "cd /d %LOCALAPPDATA%\Roblox && .\mcp.bat"` (Studio must be open with the place). Tools used: `execute_luau`, `screen_capture`, `search_asset`, `insert_asset`. |
| **CapCut desktop** | Adam text-to-speech | Driven by computer use (screenshots + clicks). If your agent has no computer use, ask the user to make the voice chunks (`docs/PIPELINE.md` §2). |
| **Python 3** | voice processing, captions, mux, contact sheets | `pip install pillow numpy faster-whisper imageio-ffmpeg` |
| **ffmpeg** | mux/encode | the imageio-ffmpeg binary (path in `tools/make_voice.py` → `FF`) |

## OpenCode example (`opencode.json` in this folder)
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "blender": { "type": "local", "command": ["uvx", "mcp-for-blender"], "enabled": true },
    "roblox_studio": { "type": "local", "command": ["cmd.exe", "/c", "cd /d %LOCALAPPDATA%\\Roblox && .\\mcp.bat"], "enabled": true }
  }
}
```
Other agents (Claude Code, Cursor, Codex…) use the same two commands in their own MCP config. Start Blender (with the addon server running) and Roblox Studio **before** the agent.
