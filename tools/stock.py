"""Справжні відеокадри з Pixabay (ліцензія Pixabay: безкоштовно, без обов'язкового підпису; автора все одно пишемо в опис).

  python tools/stock.py "<запит англійською>" <папка> [скільки=2]

Качає кліпи 1280-1920 px (будь-якої орієнтації, V2 сам обріже під 9:16) у <папка>/<slug>_N.mp4
і друкує JSON-список [{path, author, url, duration}]. Ключ: змінна PIXABAY_API_KEY.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

q, out = sys.argv[1], Path(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 2
key = os.environ.get("PIXABAY_API_KEY")
if not key:
    print(json.dumps({"error": "немає PIXABAY_API_KEY"}))
    sys.exit(1)
out.mkdir(parents=True, exist_ok=True)
slug = re.sub(r"[^a-z0-9]+", "_", q.lower()).strip("_")[:30] or "clip"
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "provse-autopilot"}), timeout=60)
data = json.load(get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": key, "q": q, "per_page": 20, "safesearch": "true"})))
res = []
for v in data.get("hits", []):
    if v.get("duration", 0) < 4:
        continue
    vids = v.get("videos", {})
    f = next((vids[k] for k in ("medium", "large", "small") if vids.get(k, {}).get("url")
              and 1280 <= max(vids[k].get("width", 0), vids[k].get("height", 0)) <= 1920 and vids[k].get("size", 0) < 60_000_000), None)
    if not f:
        continue
    p = out / f"{slug}_{len(res) + 1}.mp4"
    p.write_bytes(get(f["url"]).read())
    res.append({"path": str(p), "author": v.get("user"), "url": v.get("pageURL"), "duration": v["duration"]})
    if len(res) >= n:
        break
print(json.dumps(res, ensure_ascii=False))
