"""Пошук фото на Wikimedia Commons: друкує назву файлу, розмір, автора й ліцензію. Запити через «;»."""
import json, re, sys, time, urllib.parse, urllib.request
UA = {"User-Agent": "PROVse-autopilot/1.0 (github.com/denfidiriv-cmyk/provse-autopilot)"}
for q in sys.argv[1].split(";"):
    print("##", q.strip())
    p = dict(action="query", format="json", generator="search", gsrsearch=q.strip() + " filetype:bitmap", gsrnamespace=6,
             gsrlimit=14, prop="imageinfo", iiprop="size|extmetadata", iiextmetadatafilter="Artist|LicenseShortName|DateTimeOriginal")
    r = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p), headers=UA)
    for x in json.load(urllib.request.urlopen(r, timeout=30)).get("query", {}).get("pages", {}).values():
        i = x["imageinfo"][0]; m = i.get("extmetadata", {})
        g = lambda k: re.sub(r"<[^>]+>|\s+", " ", m.get(k, {}).get("value", "")).strip()[:50]
        if i["width"] >= 1500: print("@@", x["title"][5:], "|", f"{i['width']}x{i['height']}", "|", g("Artist"), "|", g("LicenseShortName"), "|", g("DateTimeOriginal"))
    time.sleep(1)
