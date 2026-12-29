"""
Erstellt automatisch neue Instagram-Posts aus der Ideenbank generator/content.json.

Für jeden Zeitpunkt (Standard: 09:00, 13:00, 19:00 Uhr deutscher Zeit) in den nächsten
36 Stunden, für den es noch keinen Post gibt, nimmt das Skript die nächste Idee,
rendert die Bilder (1080 × 1350 px) und legt einen fertigen Ordner in posts/ an.
autopost.py veröffentlicht ihn dann zur geplanten Zeit.

Einstellungen (optional, als GitHub-Variablen):
  POST_TIMES   z. B. "09:00,13:00,19:00"
  IG_HANDLE    z. B. "@yearlyedit.app" (erscheint klein auf den Bildern)
"""
import json, os, re, subprocess, sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "generator"
POSTS = ROOT / "posts"
STATE = GEN / "state.json"
TZ = ZoneInfo("Europe/Berlin")
TIMES = [t.strip() for t in (os.environ.get("POST_TIMES") or "09:00,13:00,19:00").split(",") if t.strip()]
HANDLE = os.environ.get("IG_HANDLE") or "@yearlyedit.app"
HORIZON_H = int(os.environ.get("HORIZON_HOURS") or 36)


def log(m): print(m, flush=True)


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "post"


def existing_slots():
    """Zeitpunkte, für die schon ein Post existiert (egal ob veröffentlicht oder nicht)."""
    slots = set()
    for f in POSTS.glob("*/post.json"):
        try:
            slots.add(datetime.fromisoformat(json.loads(f.read_text())["publish_at"]).astimezone(TZ).strftime("%Y-%m-%d %H:%M"))
        except Exception:
            pass
    return slots


def wanted_slots(now):
    out = []
    for d in range(0, 3):
        day = (now + timedelta(days=d)).date()
        for t in TIMES:
            h, m = map(int, t.split(":"))
            dt = datetime(day.year, day.month, day.day, h, m, tzinfo=TZ)
            if now + timedelta(minutes=20) <= dt <= now + timedelta(hours=HORIZON_H):
                out.append(dt)
    return out


def render(spec, out_dir):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        pg.goto((GEN / "render.html").as_uri())
        pg.wait_for_load_state("networkidle")
        n = pg.evaluate("([s,h]) => renderPost(s,h)", [spec, HANDLE])
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(600)
        for i in range(1, n + 1):
            pg.locator(f"#s{i}").screenshot(path=str(out_dir / f"{i}.png"))
        b.close()
    return n


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def main():
    bank = json.loads((GEN / "content.json").read_text(encoding="utf-8"))
    state = json.loads(STATE.read_text()) if STATE.exists() else {"next": 0, "round": 1}
    now = datetime.now(TZ)
    have = existing_slots()
    todo = [dt for dt in wanted_slots(now) if dt.strftime("%Y-%m-%d %H:%M") not in have]
    if not todo:
        log("Alle Posts für die nächsten Stunden sind schon angelegt.")
    for dt in todo:
        if state["next"] >= len(bank):
            state["next"] = 0
            state["round"] = state.get("round", 1) + 1
            log("Hinweis: Die Ideenbank ist einmal durch und beginnt von vorne. Zeit für neue Ideen in content.json.")
        spec = bank[state["next"]]
        state["next"] += 1
        name = f"{dt:%Y-%m-%d-%H%M}-{spec['type']}-{slug(spec.get('title') or spec.get('text') or spec.get('item') or '')}"
        out = POSTS / name
        out.mkdir(parents=True, exist_ok=True)
        n = render(spec, out)
        (out / "caption.txt").write_text(spec["caption"] + "\n", encoding="utf-8")
        (out / "post.json").write_text(json.dumps({"publish_at": dt.isoformat(), "ai_generated": False}, indent=2) + "\n", encoding="utf-8")
        log(f"Angelegt: {name} ({n} Bild{'er' if n > 1 else ''}, {dt:%d.%m. %H:%M} Uhr)")
    STATE.write_text(json.dumps(state) + "\n")
    git("add", "-A")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode != 0:
        git("commit", "-m", f"Neue Posts angelegt ({len(todo)})")
        git("push")
        log("Gespeichert.")


if __name__ == "__main__":
    main()
