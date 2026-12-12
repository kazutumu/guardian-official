"""Inspect public note RSS for the next editorial update. Never publishes."""
import argparse
import datetime
import email.utils
import json
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
FEED = "https://note.com/wise_pony4168/rss"
LINK = re.compile(r"https://note\.com/wise_pony4168/n/(n[0-9a-f]{12})")
COVER = re.compile(r"https://assets\.st-note\.com/production/uploads/images/[0-9]+/[A-Za-z0-9_.%-]+\.(?:png|jpe?g|webp)(?:\?width=[0-9]{2,4})?", re.I)
RSS_MEDIA = "{http://search.yahoo.com/mrss/}thumbnail"
MAX = 2 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def parse(raw):
    if len(raw) > MAX or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("RSS is too large or has an unsupported declaration")
    root = ET.fromstring(raw)
    if root.tag != "rss" or root.find("channel") is None:
        raise ValueError("RSS channel missing")
    seen = set()
    out = []
    for item in root.findall("./channel/item")[:40]:
        link = (item.findtext("link") or "").strip()
        match = LINK.fullmatch(link)
        title = " ".join((item.findtext("title") or "").split())[:200]
        if not match or not title or match[1] in seen:
            continue
        seen.add(match[1])
        th = item.find(RSS_MEDIA)
        src = th.get("url", "").strip() if th is not None else ""
        published = None
        try:
            d = email.utils.parsedate_to_datetime(item.findtext("pubDate") or "")
            if d.tzinfo:
                published = d.astimezone(datetime.timezone(datetime.timedelta(hours=9))).isoformat()
        except (ValueError, TypeError):
            pass
        out.append({"id":match[1], "title":title, "url":link,
                    "published_jst":published, "image_url":src if COVER.fullmatch(src) else None})
    if not out:
        raise ValueError("RSS returned no matching public articles")
    return out

def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new", action="store_true", help="Exclude items already in the site catalog")
    p.add_argument("--fixture", type=Path, help="Read a saved RSS fixture instead of network")
    args = p.parse_args()
    if args.fixture:
        with args.fixture.open("rb") as f:
            raw = f.read(MAX + 1)
    else:
        opener = urllib.request.build_opener(NoRedirect)
        q = urllib.request.Request(FEED, headers={"Accept":"application/rss+xml, application/xml", "User-Agent":"Guardian official site editorial check"})
        with opener.open(q, timeout=12) as f:
            raw = f.read(MAX + 1)
    listed = {row["url"] for row in json.loads((HERE / "catalog.json").read_text("utf-8"))["notes"]}
    result = [{**row, "on_site":row["url"] in listed} for row in parse(raw)]
    print(json.dumps([row for row in result if not args.new or not row["on_site"]], ensure_ascii=False, indent=2))

if __name__ == "__main__":
    try:
        run()
    except (ValueError, ET.ParseError, urllib.error.URLError, OSError) as e:
        raise SystemExit("note RSS check stopped: " + str(e))
