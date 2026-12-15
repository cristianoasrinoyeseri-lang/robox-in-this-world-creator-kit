"""NVIDIA build.nvidia.com models for the Studio agents (OpenAI-compatible API).
The key lives in secrets/nvidia_api_key.txt (the owner saves it through the Studio's Settings page); it is never printed.

  python nvidia_models.py sync            -> fetch the model list, rank it, add the 'nvidia' provider to opencode.json,
                                             write work/_studio/nvidia_rank.txt (best first) and print the ranking
  python nvidia_models.py test [model]    -> one tiny request: OK or the error (key masked)
  python nvidia_models.py status          -> 'key: yes/no', number of ranked models"""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
KEYF = KIT / "secrets" / "nvidia_api_key.txt"
RANK = KIT / "work" / "_studio" / "nvidia_rank.txt"
OCJSON = KIT / "opencode.json"
BASE = "https://integrate.api.nvidia.com/v1"
# strong agentic / tool-calling families first
PREF = ["kimi-k3", "deepseek-v4", "qwen3-coder", "glm-5", "kimi-k2", "deepseek-v3", "qwen3.5", "qwen3", "gpt-oss", "llama-4",
        "nemotron-super", "nemotron-ultra", "nemotron", "mistral-large", "devstral", "llama-3.3"]
SKIP = ["embed", "rerank", "guard", "reward", "parse", "clip", "whisper", "tts", "asr", "safety", "detect", "retriev", "bge",
        "paligemma", "flux", "sdxl", "stable-diffusion", "ocr", "segment", "vista", "cosmos", "usdcode", "fuyu", "kosmos", "neva",
        "deplot", "vila", "riva", "audio", "speech", "translate", "pii", "nemoretriever", "chatqa", "-instruct-1b", "-1b-", "-3b-"]


def key():
    if not KEYF.exists(): raise SystemExit("no key: save it in Studio > Ayarlar > NVIDIA API anahtarı")
    k = KEYF.read_text(encoding="utf-8-sig").strip().splitlines()[0].strip()
    if len(k) < 20: raise SystemExit("the saved NVIDIA key looks wrong (too short)")
    return k


def _mask(s: str) -> str:
    return re.sub(r"nvapi-[A-Za-z0-9_-]+", "nvapi-***", s)


def _req(path, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method="POST" if body is not None else "GET",
                               headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp: return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"NVIDIA API error {e.code}: {_mask(e.read().decode('utf-8', 'ignore'))[:300]}")
    except urllib.error.URLError as e:
        raise SystemExit(f"NVIDIA API not reachable: {e.reason}")


def rank(ids):
    chat = [i for i in ids if not any(s in i.lower() for s in SKIP)]
    def score(i):
        low = i.lower()
        for n, p in enumerate(PREF):
            if p in low: return (n, -len(low))
        return (len(PREF), 0)
    return sorted(chat, key=score)


def sync():
    ids = [m["id"] for m in _req("/models").get("data", [])]
    ranked = rank(ids)
    RANK.parent.mkdir(parents=True, exist_ok=True)
    RANK.write_text("\n".join(ranked[:15]), encoding="utf-8")
    cfg = json.loads(OCJSON.read_text(encoding="utf-8")) if OCJSON.exists() else {"$schema": "https://opencode.ai/config.json"}
    cfg.setdefault("provider", {})["nvidia"] = {
        "npm": "@ai-sdk/openai-compatible", "name": "NVIDIA build",
        "options": {"baseURL": BASE, "apiKey": "{file:" + KEYF.as_posix() + "}"},
        "models": {m: {"name": m.split("/")[-1]} for m in ranked[:40]}}
    OCJSON.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(ids)} models on NVIDIA, {len(ranked)} chat models, best first:")
    print("\n".join(ranked[:15]))


def test(model=None):
    m = model or (RANK.read_text(encoding="utf-8").splitlines()[0] if RANK.exists() else "meta/llama-3.3-70b-instruct")
    r = _req("/chat/completions", {"model": m, "messages": [{"role": "user", "content": "Reply with the single word OK"}], "max_tokens": 8}, 90)
    print(f"{m}: OK ({(r['choices'][0]['message'].get('content') or '').strip()[:20]})")


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    if a[0] == "sync": sync()
    elif a[0] == "test": test(a[1] if len(a) > 1 else None)
    else:
        n = len(RANK.read_text(encoding="utf-8").splitlines()) if RANK.exists() else 0
        print(f"key: {'yes' if KEYF.exists() else 'no'}  ranked models: {n}")
