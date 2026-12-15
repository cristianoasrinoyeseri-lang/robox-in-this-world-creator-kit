"""Split the voiceover block of a script .md into TTS chunks (CapCut limit 500 chars)."""
import re
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding="utf-8")
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 470
body = src.split("```")[1].strip()
sents = re.split(r'(?<=[.?!"])\s+', body.replace("\n", " "))
chunks, cur = [], ""
for s in sents:
    if cur and len(cur) + len(s) + 1 > limit:
        chunks.append(cur.strip()); cur = ""
    cur += s + " "
chunks.append(cur.strip())
for i, c in enumerate(chunks, 1):
    (out / f"chunk{i}.txt").write_text(c, encoding="utf-8")
    print(i, len(c), c[:50], "...", c[-30:])
