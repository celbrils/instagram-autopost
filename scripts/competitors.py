"""
Analysiert öffentliche Kennzahlen ähnlicher Instagram-Konten über die offizielle
Business-Discovery-Funktion der Instagram-API (nur Business-/Creator-Konten, nur Token "EAA").
Liste der Konten: generator/competitors.json
Ergebnis: KONKURRENZ.md

Umgebungsvariablen: IG_USER_ID, IG_ACCESS_TOKEN
"""

import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import requests

API_VERSION = os.environ.get("IG_API_VERSION") or "v26.0"
TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip().strip('"').strip("'").strip()
USER_ID = os.environ.get("IG_USER_ID", "").strip()
ROOT = Path(__file__).resolve().parent.parent
API = f"https://graph.facebook.com/{API_VERSION}"
FIELDS = ("business_discovery.username({u}){{username,followers_count,media_count,"
          "media.limit(40){{caption,media_type,media_product_type,like_count,comments_count,"
          "timestamp,permalink}}}}")


def fetch(username):
    r = requests.get(f"{API}/{USER_ID}", timeout=60,
                     params={"fields": FIELDS.format(u=username), "access_token": TOKEN})
    data = r.json()
    if r.status_code != 200:
        print(f"  @{username}: übersprungen ({data.get('error', {}).get('message', '')[:120]})")
        return None
    return data["business_discovery"]


def fmt_of(m):
    if m.get("media_product_type") == "REELS":
        return "reel"
    return {"CAROUSEL_ALBUM": "carousel", "VIDEO": "reel", "IMAGE": "image"}.get(m.get("media_type"), "other")


def first_line(caption):
    for line in (caption or "").splitlines():
        if line.strip():
            return line.strip()[:80]
    return ""


def main():
    if TOKEN[:3].upper() != "EAA":
        sys.exit("::error::Business Discovery braucht einen Facebook-Login-Token (beginnt mit EAA).")
    names = json.loads((ROOT / "generator" / "competitors.json").read_text(encoding="utf-8"))["accounts"]

    L = [f"# Konkurrenz-Analyse", "",
         f"Stand: {datetime.now(timezone.utc):%d.%m.%Y %H:%M} UTC. Öffentliche Kennzahlen (Likes, Kommentare) der letzten bis zu 40 Beiträge. "
         "Reichweite und Saves sind bei fremden Konten nicht sichtbar.", ""]
    allrows = []
    for u in names:
        bd = fetch(u)
        if not bd:
            continue
        foll = max(bd.get("followers_count") or 1, 1)
        media = bd.get("media", {}).get("data", [])
        if not media:
            continue
        rows = []
        for m in media:
            cap = m.get("caption") or ""
            ts = datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
            rows.append({"acc": bd["username"], "fmt": fmt_of(m), "likes": m.get("like_count", 0),
                         "comments": m.get("comments_count", 0), "tags": len(re.findall(r"#\w+", cap)),
                         "len": len(cap), "hook": first_line(cap), "hour": ts.hour,
                         "url": m["permalink"], "er": (m.get("like_count", 0) + m.get("comments_count", 0)) / foll * 100})
        allrows += rows
        L += [f"## @{bd['username']}", "",
              f"{foll} Follower · {len(rows)} Beiträge ausgewertet · Ø Likes {sum(r['likes'] for r in rows)/len(rows):.0f} · "
              f"Ø Kommentare {sum(r['comments'] for r in rows)/len(rows):.1f} · Ø Interaktionsrate {sum(r['er'] for r in rows)/len(rows):.2f} %"
              f" · Ø Hashtags {sum(r['tags'] for r in rows)/len(rows):.1f}", "",
              "Formate: " + ", ".join(f"{k} {v}" for k, v in Counter(r["fmt"] for r in rows).most_common()), "",
              "| Interaktionsrate | Format | Hook (erste Zeile) | Likes | Hashtags |", "|---|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: r["er"], reverse=True)[:5]:
            L.append(f"| {r['er']:.2f} % | [{r['fmt']}]({r['url']}) | {r['hook'].replace('|', '/')} | {r['likes']} | {r['tags']} |")
        L.append("")

    if allrows:
        by = defaultdict(list)
        for r in allrows:
            by[r["fmt"]].append(r["er"])
        L += ["## Gesamt über alle Konten", "", "| Format | Beiträge | Ø Interaktionsrate |", "|---|---|---|"]
        for k, v in sorted(by.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
            L.append(f"| {k} | {len(v)} | {sum(v)/len(v):.2f} % |")
        top = sorted(allrows, key=lambda r: r["er"], reverse=True)[:max(10, len(allrows) // 10)]
        L += ["", f"Bei den besten {len(top)} Beiträgen: Ø {sum(r['tags'] for r in top)/len(top):.1f} Hashtags, "
              f"Ø Caption-Länge {sum(r['len'] for r in top)/len(top):.0f} Zeichen, häufigste Uhrzeit (UTC) "
              f"{Counter(r['hour'] for r in top).most_common(1)[0][0]}:00.", ""]
    else:
        L.append("Keine Konten lesbar. Prüfe die Nutzernamen in generator/competitors.json.")
    (ROOT / "KONKURRENZ.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("KONKURRENZ.md geschrieben.")


if __name__ == "__main__":
    main()
