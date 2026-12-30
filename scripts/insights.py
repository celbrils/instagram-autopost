"""
Liest die Instagram-Statistik der veröffentlichten Posts und schreibt:
  generator/insights.json   Kennzahlen pro Post
  generator/weights.json    Gewichtung pro Post-Art (für generate.py)
  STATISTIK.md              Bericht für die Inhaberin

Umgebungsvariablen: IG_USER_ID, IG_ACCESS_TOKEN (wie bei autopost.py)
"""

import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

API_VERSION = os.environ.get("IG_API_VERSION") or "v26.0"
TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip().strip('"').strip("'").strip()
USER_ID = os.environ.get("IG_USER_ID", "").strip()
LOGIN = "facebook" if TOKEN[:3].upper() == "EAA" else "instagram"
if not TOKEN.upper().startswith(("EAA", "IG")):
    LOGIN = (os.environ.get("IG_LOGIN") or "instagram").strip().lower()
API = f"https://{'graph.facebook.com' if LOGIN == 'facebook' else 'graph.instagram.com'}/{API_VERSION}"

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "posts"
GEN = ROOT / "generator"
MIN_AGE_H = 24
METRICS = ["reach", "saved", "shares", "likes", "comments", "views", "total_interactions"]


def get(path, **params):
    params["access_token"] = TOKEN
    r = requests.get(f"{API}/{path}", params=params, timeout=60)
    try:
        data = r.json()
    except ValueError:
        data = {"error": {"message": r.text[:200]}}
    return r.status_code, data


def media_insights(media_id):
    """Fragt alle Kennzahlen ab. Wird eine abgelehnt, wird sie einzeln weggelassen."""
    out = {}
    for m in METRICS:
        code, data = get(f"{media_id}/insights", metric=m)
        if code == 200 and data.get("data"):
            out[m] = data["data"][0]["values"][0]["value"]
        else:
            msg = data.get("error", {}).get("message", "")
            if "permission" in msg.lower() or code in (400, 403) and "(#10)" in msg:
                print(f"::warning::{m}: {msg}")
    return out


def score(m):
    return (m.get("reach", 0) + 4 * m.get("saved", 0) + 4 * m.get("shares", 0)
            + 3 * m.get("comments", 0) + m.get("likes", 0))


def kind_of(folder_name):
    # JJJJ-MM-TT-HHMM-typ-slug  oder  ...-reel-typ-slug
    parts = folder_name.split("-")
    if len(parts) < 6:
        return "image", "unknown"
    if parts[4] == "reel":
        return "reel", parts[5]
    return "image", parts[4]


def main():
    if not TOKEN or not USER_ID:
        sys.exit("::error::IG_USER_ID oder IG_ACCESS_TOKEN fehlt.")

    code, acc = get(USER_ID, fields="username,followers_count,media_count")
    if code != 200:
        sys.exit(f"::error::Konto nicht lesbar: {acc.get('error', {}).get('message', acc)}")
    print(f"Konto: @{acc.get('username')}, Follower: {acc.get('followers_count')}")

    now = datetime.now(timezone.utc)
    rows = []
    for folder in sorted(p for p in POSTS.iterdir() if p.is_dir()):
        mf = folder / "post.json"
        if not mf.exists():
            continue
        meta = json.loads(mf.read_text(encoding="utf-8"))
        if meta.get("status") != "posted" or not meta.get("media_id"):
            continue
        posted = datetime.fromisoformat(meta["posted_at"])
        age_h = (now - posted).total_seconds() / 3600
        fmt, typ = kind_of(folder.name)
        ins = media_insights(meta["media_id"])
        rows.append({"folder": folder.name, "format": fmt, "type": typ,
                     "permalink": meta.get("permalink"), "posted_at": meta["posted_at"],
                     "hour": datetime.fromisoformat(meta["publish_at"]).hour,
                     "age_h": round(age_h, 1), "mature": age_h >= MIN_AGE_H,
                     **ins, "score": score(ins)})
        print(f"  {folder.name}: {ins}")

    (GEN / "insights.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---- Gewichtung pro Art, relativ zum Durchschnitt des Formats ----
    mature = [r for r in rows if r["mature"]]
    weights = {}
    for fmt in ("image", "reel"):
        grp = [r for r in mature if r["format"] == fmt]
        if not grp:
            continue
        avg = sum(r["score"] for r in grp) / len(grp) or 1
        by_type = defaultdict(list)
        for r in grp:
            by_type[r["type"]].append(r["score"])
        weights[fmt] = {}
        for t, s in by_type.items():
            raw = (sum(s) / len(s)) / avg
            n = len(s)
            blended = (raw * n + 1.0 * 3) / (n + 3)  # wenige Posts -> nahe 1
            weights[fmt][t] = round(min(3.0, max(0.3, blended)), 2)
    (GEN / "weights.json").write_text(json.dumps(weights, indent=2), encoding="utf-8")

    # ---- Bericht ----
    def avg(rs, k):
        return round(sum(r.get(k, 0) for r in rs) / len(rs), 1) if rs else 0

    L = ["# Statistik", "",
         f"Stand: {now:%d.%m.%Y %H:%M} UTC · @{acc.get('username')} · "
         f"**{acc.get('followers_count')} Follower** · {acc.get('media_count')} Beiträge", ""]
    week = [r for r in rows if (now - datetime.fromisoformat(r["posted_at"])) <= timedelta(days=7)]
    L += ["## Letzte 7 Tage", "",
          f"{len(week)} Posts · Reichweite gesamt {sum(r.get('reach', 0) for r in week)} · "
          f"Likes {sum(r.get('likes', 0) for r in week)} · Saves {sum(r.get('saved', 0) for r in week)} · "
          f"Shares {sum(r.get('shares', 0) for r in week)}", ""]

    L += ["## Nach Art (nur Posts älter als 24 h)", "",
          "| Format | Art | Posts | Ø Reichweite | Ø Likes | Ø Saves | Ø Shares | Ø Score | Gewicht |",
          "|---|---|---|---|---|---|---|---|---|"]
    keys = sorted({(r["format"], r["type"]) for r in mature})
    for fmt, t in keys:
        g = [r for r in mature if r["format"] == fmt and r["type"] == t]
        L.append(f"| {fmt} | {t} | {len(g)} | {avg(g,'reach')} | {avg(g,'likes')} | {avg(g,'saved')} | "
                 f"{avg(g,'shares')} | {avg(g,'score')} | {weights.get(fmt, {}).get(t, '–')} |")
    if not keys:
        L.append("| noch keine Posts älter als 24 h | | | | | | | | |")

    L += ["", "## Top 5", "", "| Post | Reichweite | Likes | Saves | Shares | Score |", "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["score"], reverse=True)[:5]:
        L.append(f"| [{r['folder']}]({r['permalink']}) | {r.get('reach',0)} | {r.get('likes',0)} | "
                 f"{r.get('saved',0)} | {r.get('shares',0)} | {r['score']} |")

    L += ["", "## Empfehlungen", ""]
    tips = []
    imgs, reels = [r for r in mature if r["format"] == "image"], [r for r in mature if r["format"] == "reel"]
    if imgs and reels:
        a, b = avg(reels, "reach"), avg(imgs, "reach")
        tips.append(f"Reels erreichen im Schnitt {a} Konten, Bild-Posts {b}. "
                    + ("Mehr Reels testen." if a > b else "Bild-Posts laufen aktuell besser."))
    by_hour = defaultdict(list)
    for r in mature:
        by_hour[r["hour"]].append(r["score"])
    if len(by_hour) > 1:
        best = max(by_hour, key=lambda h: sum(by_hour[h]) / len(by_hour[h]))
        tips.append(f"Beste Uhrzeit bisher: {best}:00 Uhr (Ø Score {round(sum(by_hour[best])/len(by_hour[best]),1)}).")
    if len(mature) < 10:
        tips.append("Noch wenige Daten (< 10 Posts älter als 24 h), Aussagen sind unsicher.")
    L += [f"- {t}" for t in tips] or ["- Noch nicht genug Daten."]
    (ROOT / "STATISTIK.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("STATISTIK.md geschrieben.")


if __name__ == "__main__":
    main()
