"""Writes the 5 newest Same Day AI guides into README.md between the LATEST markers.

Source: https://samedayai.co/feed.xml (every guide with its publish date), newest first. The newest guide from
https://samedayai.co/latest.json is put first when several share a date. Standard library only.
Exits 0 without touching README.md if the feed can't be read, so a network blip never empties the list.
"""
import datetime
import email.utils
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

FEED = "https://samedayai.co/feed.xml"
LATEST = "https://samedayai.co/latest.json"
UA = {"User-Agent": "samedayai-profile-readme/1.0 (+https://github.com/samedayai/samedayai)"}
UTM = "utm_source=github&utm_medium=profile&utm_campaign=latest"
COUNT = 5


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main():
    try:
        root = ET.fromstring(fetch(FEED))
    except Exception as e:  # keep the current list
        print(f"feed unavailable, leaving README unchanged: {e}")
        return 0
    newest = None
    try:
        newest = json.loads(fetch(LATEST)).get("slug")
    except Exception:
        pass

    items = []
    for it in root.iter("item"):
        title = html.unescape((it.findtext("title") or "").strip())
        link = (it.findtext("link") or "").strip()
        date = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
        if not title or not link.startswith("https://samedayai.co/"):
            continue
        slug = link.rstrip("/").rsplit("/", 1)[-1]
        items.append((date.date(), slug == newest, title, link))
    if not items:
        print("feed has no items, leaving README unchanged")
        return 0
    items.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)

    lines = []
    for day, _, title, link in items[:COUNT]:
        title = title.replace("|", "-").replace("[", "(").replace("]", ")")
        lines.append(f"- [{title}]({link}?{UTM}) <sub>{day.day} {day.strftime('%b %Y')}</sub>")
    block = "\n".join(lines) + "\n"

    path = "README.md"
    text = open(path, encoding="utf-8").read()
    new = re.sub(r"(<!-- LATEST:START -->\n).*?(<!-- LATEST:END -->)", lambda m: m.group(1) + block + m.group(2), text, flags=re.S)
    if new == text:
        print("no change")
        return 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print(f"README updated with {len(lines)} guides ({datetime.date.today().isoformat()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
