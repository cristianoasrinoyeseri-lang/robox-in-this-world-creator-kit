"""ROBOX IN THIS WORLD Studio — several AIs make videos at the same time (OpenCode, Antigravity, Qwen Code, Gemini CLI,
Claude Code, and API workers on any OpenAI-compatible gateway: NVIDIA, OpenRouter, Qwen/DashScope, Groq, DeepSeek, Ollama...).

How it stays safe with many agents:
  * JOB BOARD  work/_studio/board.json  — every agent claims its own video (no two agents on one slug).
  * LOCKS      work/_studio/locks/      — one CapCut voice job at a time (one GUI), one Roblox Studio job at a time.
  * RENDER QUEUE work/_studio/render_queue/ — final renders run one after another (one GPU), in the background.

    python studio.py dashboard            -> http://127.0.0.1:8765  (board, locks, queue, GPU, workers)
    python studio.py worker  <profile>    -> API agent from secrets/api_workers.json makes videos until the board is empty
    python studio.py start-all            -> start every profile with "autostart": true (each in its own window)
    python studio.py setup-clients        -> add the robox MCP to Qwen Code / Gemini CLI configs (OpenCode/Antigravity already have it)
    python studio.py render-runner        -> (started automatically) runs the render queue
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ST = KIT / "work" / "_studio"
BOARD = ST / "board.json"
LOCKS = ST / "locks"
RQ = ST / "render_queue"
WORKERS = ST / "workers"
LOGS = ST / "logs"
SECRETS = KIT / "secrets"
PROFILES = SECRETS / "api_workers.json"
MCP_SCRIPT = KIT / "mcp" / "robox_mcp.py"
PY = sys.executable
NOWIN = 0x08000000 if os.name == "nt" else 0
DETACHED = 0x00000008 | 0x00000200 if os.name == "nt" else 0       # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
STATES = ["open", "claimed", "script", "voice", "anim", "preview_ok", "render_queued", "rendering", "rendered", "final",
          "upload_queued", "uploaded", "failed"]
STALE_H = 3.0                                   # a claimed job with no update for this long can be taken over

for d in (ST, LOCKS, RQ, WORKERS, LOGS): d.mkdir(parents=True, exist_ok=True)


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _age_h(ts: str) -> float:
    try: return (dt.datetime.now() - dt.datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600
    except Exception: return 99.0


def pid_alive(pid: int) -> bool:
    if not pid: return False
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))      # PROCESS_QUERY_LIMITED_INFORMATION
        if not h: return False
        code = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code)); ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259                                             # STILL_ACTIVE
    try: os.kill(pid, 0); return True
    except OSError: return False


# ------------------------------------------------------------------ tiny cross-process mutex (for the board file)
class _Mutex:
    def __init__(self, name, timeout=20):
        self.p = LOCKS / f"_{name}.mutex"; self.timeout = timeout

    def __enter__(self):
        t0 = time.time()
        while True:
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return self
            except FileExistsError:
                try:
                    if time.time() - self.p.stat().st_mtime > 30: self.p.unlink(missing_ok=True); continue   # crashed holder
                except FileNotFoundError: continue
                if time.time() - t0 > self.timeout: raise TimeoutError(f"mutex {self.p.name} busy")
                time.sleep(0.05)

    def __exit__(self, *a):
        self.p.unlink(missing_ok=True)


def _read_board() -> dict:
    if not BOARD.exists(): return {"jobs": []}
    try: return json.loads(BOARD.read_text(encoding="utf-8"))
    except Exception: return {"jobs": []}


def _write_board(b: dict):
    tmp = BOARD.with_suffix(".tmp"); tmp.write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(tmp, BOARD)


def _slugify(title: str, existing: set) -> str:
    n = 1 + max([int(m.group(1)) for s in existing for m in [re.match(r"video(\d+)", s)] if m] + [5])
    base = f"video{n:02d}"
    while base in existing: n += 1; base = f"video{n:02d}"
    return base


# ------------------------------------------------------------------ job board
def job_add(title: str, rule: str = "", notes: str = "", slug: str = "", added_by: str = "") -> dict:
    with _Mutex("board"):
        b = _read_board(); existing = {j["slug"] for j in b["jobs"]} | {p.stem.replace("_script", "") for p in (KIT / "scripts").glob("*_script.md")}
        if slug and slug in {j["slug"] for j in b["jobs"]}: return {"error": f"slug {slug} already on the board"}
        if any(j["title"].strip().lower() == title.strip().lower() for j in b["jobs"]): return {"error": "same title already on the board"}
        j = {"slug": slug or _slugify(title, existing), "title": title, "rule": rule, "notes": notes, "state": "open", "owner": "",
             "added_by": added_by, "created": now(), "updated": now(), "history": []}
        b["jobs"].append(j); _write_board(b)
    return j


def job_claim(agent: str, slug: str = "") -> dict:
    """Give `agent` its own job: the asked slug, else the oldest open one, else a stale claimed one (owner silent > 3 h)."""
    with _Mutex("board"):
        b = _read_board()
        mine = [j for j in b["jobs"] if j["owner"] == agent and j["state"] not in ("uploaded", "failed", "final", "upload_queued")]
        if mine and not slug: return {**mine[0], "note": "you already own this job — finish it first"}
        pick = None
        for j in b["jobs"]:
            if slug and j["slug"] != slug: continue
            if j["state"] == "open" or (j["owner"] != agent and j["state"] not in ("uploaded", "final", "upload_queued", "failed")
                                         and _age_h(j["updated"]) > STALE_H and j["state"] not in ("render_queued", "rendering")):
                pick = j; break
        if not pick: return {"error": "no open job" + (f" with slug {slug}" if slug else "") + " — add one with job_add (topic_ideas -> topic_check)"}
        pick["history"].append(f"{now()} claimed by {agent}" + (f" (taken from {pick['owner']})" if pick["owner"] else ""))
        pick.update({"owner": agent, "state": "claimed" if pick["state"] == "open" else pick["state"], "updated": now()})
        _write_board(b)
    return pick


def job_update(slug: str, agent: str, state: str, note: str = "") -> dict:
    if state not in STATES: return {"error": f"state must be one of {STATES}"}
    with _Mutex("board"):
        b = _read_board()
        j = next((x for x in b["jobs"] if x["slug"] == slug), None)
        if not j: return {"error": f"no job {slug}"}
        if j["owner"] and j["owner"] != agent and state != "open": return {"error": f"{slug} belongs to {j['owner']}"}
        j["state"] = state; j["updated"] = now(); j["history"].append(f"{now()} {agent}: {state}" + (f" — {note}" if note else ""))
        if state == "open": j["owner"] = ""
        if note: j["notes"] = note
        _write_board(b)
    return j


def board_text() -> str:
    b = _read_board()
    if not b["jobs"]: return "board is empty — job_add(title, rule) (use topic_ideas + topic_check first)"
    rows = [f"{j['slug']:9} {j['state']:13} {j['owner'] or '-':16} {j['updated'][5:16]}  {j['title'][:60]}" for j in b["jobs"]]
    return "SLUG      STATE         OWNER            UPDATED      TITLE\n" + "\n".join(rows)


# ------------------------------------------------------------------ resource locks (CapCut GUI, Roblox Studio, ...)
def lock_acquire(name: str, owner: str, ttl_s: int = 1800) -> tuple[bool, str]:
    p = LOCKS / f"{name}.json"
    with _Mutex("locks"):
        if p.exists():
            try: d = json.loads(p.read_text(encoding="utf-8"))
            except Exception: d = {}
            fresh = time.time() - d.get("t", 0) < ttl_s and pid_alive(d.get("pid", 0))
            if fresh and d.get("owner") != owner:
                return False, f"{name} is busy: {d.get('owner')} since {time.strftime('%H:%M:%S', time.localtime(d.get('t', 0)))}"
        p.write_text(json.dumps({"owner": owner, "pid": os.getpid(), "t": time.time()}), encoding="utf-8")
    return True, "ok"


def lock_release(name: str, owner: str):
    p = LOCKS / f"{name}.json"
    with _Mutex("locks"):
        try:
            if json.loads(p.read_text(encoding="utf-8")).get("owner") == owner: p.unlink()
        except Exception: pass


def locks_state() -> list[dict]:
    out = []
    for p in LOCKS.glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8")); d["name"] = p.stem; d["alive"] = pid_alive(d.get("pid", 0)); out.append(d)
        except Exception: pass
    return out


# ------------------------------------------------------------------ render queue (one GPU -> one final render at a time)
def render_enqueue(slug: str, bat: str, log: str, owner: str = "") -> dict:
    j = {"slug": slug, "bat": bat, "log": log, "owner": owner, "state": "queued", "queued": now()}
    p = RQ / f"{time.strftime('%Y%m%d_%H%M%S')}_{slug}.json"
    for old in RQ.glob(f"*_{slug}.json"):            # re-render of the same video replaces its waiting entry
        try:
            if json.loads(old.read_text(encoding="utf-8"))["state"] == "queued": old.unlink()
        except Exception: pass
    p.write_text(json.dumps(j, indent=1), encoding="utf-8")
    ensure_runner()
    return {**j, "position": queue_position(slug)}


def queue_items() -> list[dict]:
    out = []
    for p in sorted(RQ.glob("*.json")):
        try: out.append({**json.loads(p.read_text(encoding="utf-8")), "file": p.name})
        except Exception: pass
    return out


def queue_position(slug: str) -> int | None:
    pend = [q for q in queue_items() if q["state"] in ("queued", "running")]
    for i, q in enumerate(pend):
        if q["slug"] == slug: return i            # 0 = rendering now
    return None


def ensure_runner():
    p = LOCKS / "render_runner.json"
    try:
        if pid_alive(json.loads(p.read_text(encoding="utf-8"))["pid"]): return
    except Exception: pass
    # through WMI (Win32_Process.Create): the runner is NOT a child of the MCP server / agent, so closing an AI client
    # (which kills its process tree) never kills the render queue
    cmd = f'cmd.exe /c ""{PY}" "{Path(__file__)}" render-runner >> "{LOGS / "render_runner.txt"}" 2>&1"'
    ps = ("Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='" + cmd.replace("'", "''") +
          "'; CurrentDirectory='" + str(KIT) + "'} | Out-Null")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=NOWIN, timeout=60)
    for _ in range(30):                                 # wait until it has registered (so two enqueues don't start two runners)
        try:
            if pid_alive(json.loads(p.read_text(encoding="utf-8"))["pid"]): return
        except Exception: pass
        time.sleep(0.3)


def render_runner():
    (LOCKS / "render_runner.json").write_text(json.dumps({"owner": "render-runner", "pid": os.getpid(), "t": time.time()}))
    idle = 0
    while idle < 600:                                 # exits after 10 idle minutes; restarted by the next enqueue
        pend = [q for q in queue_items() if q["state"] == "queued"]
        if not pend:
            time.sleep(3); idle += 3; continue
        idle = 0
        q = pend[0]; qp = RQ / q["file"]
        q.update({"state": "running", "started": now()}); qp.write_text(json.dumps({k: v for k, v in q.items() if k != "file"}, indent=1))
        _board_state(q["slug"], "rendering")
        rc = subprocess.call(["cmd.exe", "/c", q["bat"]], creationflags=NOWIN)
        q.update({"state": "done" if rc == 0 else f"failed rc={rc}", "finished": now()})
        qp.write_text(json.dumps({k: v for k, v in q.items() if k != "file"}, indent=1))
        _board_state(q["slug"], "rendered" if rc == 0 else "failed")
    (LOCKS / "render_runner.json").unlink(missing_ok=True)


def _board_state(slug, state):
    try:
        with _Mutex("board"):
            b = _read_board(); j = next((x for x in b["jobs"] if x["slug"] == slug), None)
            if j: j["state"] = state; j["updated"] = now(); j["history"].append(f"{now()} render-queue: {state}"); _write_board(b)
    except Exception: pass


# ------------------------------------------------------------------ dashboard
def _gpu():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=5, creationflags=NOWIN)
        u, m, t = [x.strip() for x in r.stdout.split(",")]
        return {"util": int(u), "mem": int(m), "total": int(t)}
    except Exception: return {}


def state() -> dict:
    ws = []
    for p in WORKERS.glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8")); d["alive"] = pid_alive(d.get("pid", 0)); ws.append(d)
        except Exception: pass
    return {"time": now(), "board": _read_board()["jobs"], "locks": locks_state(), "queue": queue_items()[-30:], "gpu": _gpu(), "workers": ws}


DASH = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ROBOX IN THIS WORLD Studio</title><style>
:root{--bg:#0f1115;--card:#171a21;--ink:#e8eaf0;--mut:#8a90a0;--acc:#5aa9ff;--ok:#38c172;--warn:#f0b429;--bad:#ef5350}
body{margin:0;background:var(--bg);color:var(--ink);font:14px system-ui,Segoe UI,sans-serif}
header{padding:14px 18px;border-bottom:1px solid #252a35;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
h1{font-size:18px;margin:0}.pill{background:#222734;border-radius:99px;padding:4px 10px;color:var(--mut)}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;padding:14px}
section{background:var(--card);border-radius:10px;padding:12px 14px;overflow:auto}h2{font-size:14px;margin:0 0 8px;color:var(--mut)}
table{border-collapse:collapse;width:100%}td,th{padding:5px 6px;border-bottom:1px solid #222734;text-align:left;font-size:13px;vertical-align:top}
.s{border-radius:6px;padding:1px 6px;font-size:12px;background:#222734}.s.open{color:var(--acc)}.s.uploaded,.s.final,.s.rendered,.s.done{color:var(--ok)}
.s.failed{color:var(--bad)}.s.rendering,.s.running,.s.voice{color:var(--warn)}.dead{color:var(--bad)}.live{color:var(--ok)}
</style></head><body><header><h1>ROBOX IN THIS WORLD Studio</h1><span class="pill" id="t"></span><span class="pill" id="g"></span></header>
<main><section style="grid-column:1/-1"><h2>VIDEOS</h2><table id="b"></table></section>
<section><h2>WORKERS</h2><table id="w"></table></section><section><h2>LOCKS</h2><table id="l"></table></section>
<section><h2>RENDER QUEUE</h2><table id="q"></table></section></main>
<script>
const e=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
async function tick(){try{const d=await (await fetch('/api/state')).json();
document.getElementById('t').textContent=d.time;
document.getElementById('g').textContent=d.gpu.util!=null?`GPU ${d.gpu.util}% · ${d.gpu.mem}/${d.gpu.total} MB`:'GPU ?';
document.getElementById('b').innerHTML='<tr><th>slug</th><th>state</th><th>owner</th><th>title</th><th>last</th></tr>'+d.board.map(j=>`<tr><td>${e(j.slug)}</td><td><span class="s ${e(j.state)}">${e(j.state)}</span></td><td>${e(j.owner||'-')}</td><td>${e(j.title)}</td><td>${e((j.history||[]).slice(-1)[0]||'')}</td></tr>`).join('');
document.getElementById('w').innerHTML='<tr><th>worker</th><th>model</th><th>status</th></tr>'+d.workers.map(w=>`<tr><td class="${w.alive?'live':'dead'}">${e(w.name)}</td><td>${e(w.model)}</td><td>${e(w.status)}</td></tr>`).join('');
document.getElementById('l').innerHTML='<tr><th>lock</th><th>owner</th></tr>'+d.locks.map(l=>`<tr><td>${e(l.name)}</td><td class="${l.alive?'live':'dead'}">${e(l.owner)}</td></tr>`).join('');
document.getElementById('q').innerHTML='<tr><th>slug</th><th>state</th><th>queued</th></tr>'+d.queue.map(q=>`<tr><td>${e(q.slug)}</td><td><span class="s ${e(q.state.split(' ')[0])}">${e(q.state)}</span></td><td>${e(q.queued)}</td></tr>`).join('');
}catch(x){}}tick();setInterval(tick,3000);</script></body></html>"""


def dashboard(port=8765):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self):
            body, ct = (json.dumps(state()).encode(), "application/json") if self.path.startswith("/api/state") else (DASH.encode(), "text/html; charset=utf-8")
            self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
    print(f"ROBOX IN THIS WORLD Studio dashboard: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


# ------------------------------------------------------------------ API worker (any OpenAI-compatible gateway)
EXAMPLE_PROFILES = {
    "_help": "Fill in api_key (or set the env var named in api_key_env) yourself. Never paste keys into a chat. "
             "base_url = any OpenAI-compatible endpoint. vision=true only if the model accepts images.",
    "profiles": {
        "nvidia_kimi": {"base_url": "https://integrate.api.nvidia.com/v1", "model": "moonshotai/kimi-k3", "api_key_env": "NVIDIA_API_KEY",
                        "vision": False, "autostart": False},
        "openrouter_qwen": {"base_url": "https://openrouter.ai/api/v1", "model": "qwen/qwen3-coder", "api_key_env": "OPENROUTER_API_KEY",
                            "vision": False, "autostart": False},
        "dashscope_qwen": {"base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "model": "qwen-max", "api_key_env": "DASHSCOPE_API_KEY",
                           "vision": False, "autostart": False},
        "ollama_local": {"base_url": "http://127.0.0.1:11434/v1", "model": "qwen2.5:14b", "api_key": "ollama", "vision": False, "autostart": False},
    },
}

WORKER_PROTOCOL = """You are {name}, one of several AI workers making ROBOX IN THIS WORLD videos AT THE SAME TIME as other agents.
Protocol (strict):
1. job_claim(agent="{name}") — you get your OWN video (slug). If the board is empty: trend_research -> topic_ideas -> topic_check ->
   job_add(title, rule) -> job_claim. Never touch another agent's slug.
2. Follow the normal pipeline for YOUR slug (guide('rules'/'pipeline'/'lessons') first). After each stage call
   job_update(slug, agent="{name}", state=...) with: script, voice, anim, preview_ok, render_queued.
3. CapCut is shared: if a capcut tool answers "busy", do other work (animation, previews) and retry later.
4. render_final only queues the render (one GPU); keep checking render_status; when rendered: finalize_video -> state final ->
   youtube_queue(add_video=..., slug=...) -> state upload_queued. Do NOT upload unless the owner asked.
5. Then claim the next job. Stop when job_claim says there is no open job and you could not add a GOOD topic."""


def _status(name, **kw):
    p = WORKERS / f"{name}.json"
    d = {}
    if p.exists():
        try: d = json.loads(p.read_text(encoding="utf-8"))
        except Exception: d = {}
    d.update({"name": name, "pid": os.getpid(), "t": now(), **kw}); p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


def worker(profile: str, max_steps: int = 600, model: str = ""):
    """model: overrides the profile's model (any model the gateway offers, e.g. 'qwen/qwen3-coder:free' on OpenRouter).
    The agent name comes from ROBOX_AGENT (set by the Studio exe) so 10 agents can share one gateway profile."""
    import asyncio
    cfg = json.loads(PROFILES.read_text(encoding="utf-8"))["profiles"][profile]
    if model: cfg = {**cfg, "model": model}
    key = cfg.get("api_key") or os.environ.get(cfg.get("api_key_env", ""), "")
    if not key: raise SystemExit(f"profile {profile}: no api key (fill api_key or set env {cfg.get('api_key_env')}) in {PROFILES}")
    name = os.environ.get("ROBOX_AGENT") or cfg.get("name", profile)
    asyncio.run(_worker_loop(name, cfg, key, max_steps))


async def _worker_loop(name, cfg, key, max_steps):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from openai import OpenAI
    client = OpenAI(base_url=cfg["base_url"], api_key=key)
    params = StdioServerParameters(command=PY, args=[str(MCP_SCRIPT)], env={**os.environ, "ROBOX_AGENT": name})
    log = open(LOGS / f"worker_{name}.log", "a", encoding="utf-8")
    _status(name, model=cfg["model"], status="starting")
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            tools = (await s.list_tools()).tools
            otools = [{"type": "function", "function": {"name": t.name, "description": (t.description or "")[:1000],
                                                        "parameters": (getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {"type": "object", "properties": {}})}} for t in tools]
            sysmsg = (getattr(init, "instructions", "") or "") + "\n\n" + WORKER_PROTOCOL.format(name=name)
            msgs = [{"role": "system", "content": sysmsg}, {"role": "user", "content": "Start: claim a job and make the video."}]
            for step in range(max_steps):
                _status(name, model=cfg["model"], status=f"step {step}")
                resp = client.chat.completions.create(model=cfg["model"], messages=_trim(msgs), tools=otools, temperature=cfg.get("temperature", 0.6))
                m = resp.choices[0].message
                msgs.append({"role": "assistant", "content": m.content or "", **({"tool_calls": [tc.model_dump() for tc in m.tool_calls]} if m.tool_calls else {})})
                log.write(f"\n[{now()}] ASSISTANT: {(m.content or '')[:2000]}\n"); log.flush()
                if not m.tool_calls:
                    if "no open job" in (m.content or "").lower() or step > 3 and not m.content:
                        break
                    msgs.append({"role": "user", "content": "Continue with the protocol (use the tools)."}); continue
                for tc in m.tool_calls:
                    try: args = json.loads(tc.function.arguments or "{}")
                    except Exception: args = {}
                    _status(name, model=cfg["model"], status=f"{tc.function.name}")
                    try:
                        res = await s.call_tool(tc.function.name, args)
                        texts, images = [], []
                        for c in res.content:
                            if getattr(c, "type", "") == "text": texts.append(c.text)
                            elif getattr(c, "type", "") == "image": images.append(c)
                        out = "\n".join(texts)[:6000] or ("(image returned)" if images else "(no output)")
                    except Exception as e:
                        out, images = f"TOOL ERROR: {e}", []
                    log.write(f"[{now()}] TOOL {tc.function.name}({json.dumps(args)[:300]}) -> {out[:800]}\n"); log.flush()
                    msgs.append({"role": "tool", "tool_call_id": tc.id, "content": out})
                    if images and cfg.get("vision"):
                        msgs.append({"role": "user", "content": [{"type": "text", "text": f"Image from {tc.function.name}:"}] +
                                     [{"type": "image_url", "image_url": {"url": f"data:{getattr(i, 'mime_type', None) or getattr(i, 'mimeType', 'image/jpeg')};base64,{i.data}"}} for i in images[:2]]})
    _status(name, model=cfg["model"], status="finished")


def _trim(msgs, keep=60):
    """system + first user + the last `keep` messages (never cut between a tool call and its results)."""
    if len(msgs) <= keep + 2: return msgs
    tail = msgs[-keep:]
    while tail and tail[0]["role"] == "tool": tail = tail[1:]
    return msgs[:2] + [{"role": "user", "content": "(older steps trimmed; check job board / files for progress)"}] + tail


def start_all():
    cfg = json.loads(PROFILES.read_text(encoding="utf-8"))["profiles"]
    for name, p in cfg.items():
        if p.get("autostart"):
            subprocess.Popen(["cmd.exe", "/c", "start", f"LEO worker {name}", PY, str(Path(__file__)), "worker", name], cwd=str(KIT))
            print("started", name)


def progress() -> list[dict]:
    """Per job: owner agent, state, rendered frames / total (from render_range.json), 50% frames before the AI upscale,
    final mp4 present, render-queue state. Used by the Studio exe's Check button."""
    q = {x["slug"]: x["state"] for x in queue_items()}
    out = []
    for j in _read_board()["jobs"]:
        d = KIT / "work" / j["slug"]
        def cnt(sub, minsize):
            p = d / sub
            return len([f for f in p.glob("f_*.png") if f.stat().st_size > minsize]) if p.exists() else 0
        total = None
        rr = d / "render_range.json"
        if rr.exists():
            try: r = json.loads(rr.read_text(encoding="utf-8")); total = r["end"] - r["start"] + 1
            except Exception: pass
        out.append({"slug": j["slug"], "owner": j.get("owner") or "", "state": j.get("state", ""), "title": j.get("title", ""),
                    "frames": cnt("frames", 2048), "frames_lo": cnt("frames_lo", 1024), "total": total,
                    "final": any(d.glob("*_final.mp4")) if d.exists() else False, "queue": q.get(j["slug"], ""),
                    "updated": j.get("updated", "")})
    return out


def setup_clients(which=("qwen",)):
    """Add the robox MCP to Qwen Code (~/.qwen/settings.json) and/or Gemini CLI (~/.gemini/settings.json)."""
    entry = {"command": PY, "args": [str(MCP_SCRIPT)], "timeout": 1800000}
    out = []
    for p in [Path.home() / f".{w}" / "settings.json" for w in which]:
        p.parent.mkdir(parents=True, exist_ok=True)
        d = {}
        if p.exists():
            try: d = json.loads(p.read_text(encoding="utf-8"))
            except Exception: out.append(f"{p}: not valid JSON, skipped"); continue
            p.with_suffix(".json.bak").write_text(json.dumps(d, indent=2), encoding="utf-8")
        d.setdefault("mcpServers", {})["robox"] = entry
        p.write_text(json.dumps(d, indent=2), encoding="utf-8"); out.append(f"{p}: robox MCP added")
    return out


if __name__ == "__main__":
    a = sys.argv[1:] or ["dashboard"]
    if a[0] == "dashboard": dashboard(int(a[1]) if len(a) > 1 else 8765)
    elif a[0] == "render-runner": render_runner()
    elif a[0] == "worker": worker(a[1], model=a[a.index("--model") + 1] if "--model" in a else "")
    elif a[0] == "progress": print(json.dumps(progress(), ensure_ascii=False))
    elif a[0] == "profile-names":   # names only (no keys): for the Studio exe's dropdown
        try:
            pr = json.loads(PROFILES.read_text(encoding="utf-8")).get("profiles", {})
            if "--keyed" in a:   # only profiles with a usable key (the key itself is never printed)
                def _has(c):
                    k = c.get("api_key") or os.environ.get(c.get("api_key_env", ""), "")
                    return bool(k) and len(k) >= 12 and not k.upper().startswith(("PUT", "YOUR", "PASTE"))
                pr = {n: c for n, c in pr.items() if _has(c)}
            print("\n".join(pr.keys()))
        except Exception: pass
    elif a[0] == "start-all": start_all()
    elif a[0] == "setup-clients": print("\n".join(setup_clients()))
    elif a[0] == "board": print(board_text())
    elif a[0] == "state-json": print(json.dumps(state(), ensure_ascii=False, default=str))
    elif a[0] == "ensure-runner": ensure_runner(); print("render runner ok")
    elif a[0] == "job-add": print(json.dumps(job_add(a[1], a[2] if len(a) > 2 else "", added_by="studio-exe"), ensure_ascii=False))
    elif a[0] == "init-profiles":
        if PROFILES.exists(): print("exists:", PROFILES)
        else:
            SECRETS.mkdir(exist_ok=True); PROFILES.write_text(json.dumps(EXAMPLE_PROFILES, indent=2), encoding="utf-8"); print("created", PROFILES)
