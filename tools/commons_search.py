"""Пошук фото на Wikimedia Commons: друкує назву файлу, розмір, автора й ліцензію. Запити через «;»."""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
UA = {"User-Agent": "PROVse-autopilot/1.0 (github.com/denfidiriv-cmyk/provse-autopilot)"}
for q in sys.argv[1].split(";"):
    print("##", q.strip())
    p = dict(action="query", format="json", generator="search", gsrsearch=q.strip() + " filetype:bitmap", gsrnamespace=6,
             gsrlimit=14, prop="imageinfo", iiprop="size|extmetadata", iiextmetadatafilter="Artist|LicenseShortName|DateTimeOriginal")
    r = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p), headers=UA)
    for n in range(4):
        try:
            d = json.load(urllib.request.urlopen(r, timeout=30))
            if "too-busy" not in str(d.get("error")): break
            time.sleep(15)
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == 3: raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 20 * (n + 1))  # чекаємо, скільки просить сайт
    if "query" not in d: print("@@ порожньо:", json.dumps(d, ensure_ascii=False)[:300])
    for x in d.get("query", {}).get("pages", {}).values():
        i = x["imageinfo"][0]; m = i.get("extmetadata", {})
        g = lambda k: re.sub(r"<[^>]+>|\s+", " ", m.get(k, {}).get("value", "")).strip()[:50]
        if i["width"] >= 1500: print("@@", x["title"][5:], "|", f"{i['width']}x{i['height']}", "|", g("Artist"), "|", g("LicenseShortName"), "|", g("DateTimeOriginal"))
    time.sleep(5)
