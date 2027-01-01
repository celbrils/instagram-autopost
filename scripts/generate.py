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
_rt = (os.environ.get("REEL_TIMES") or "16:00").strip()
REEL_TIMES = [] if _rt.lower() in ("none", "aus", "off", "0") else [t.strip() for t in _rt.split(",") if t.strip()]
FPS = 30


def log(m): print(m, flush=True)


MAX_TAGS = 5  # Instagram erlaubt seit Ende 2025 offenbar höchstens 5 Hashtags pro Post


def limit_hashtags(caption, n=MAX_TAGS):
    """Behält nur die ersten n Hashtags der Caption (die wichtigsten stehen vorn)."""
    seen = 0

    def keep(m):
        nonlocal seen
        seen += 1
        return m.group(0) if seen <= n else ""
    out = re.sub(r"#\w+", keep, caption)
    return re.sub(r"[ \t]+\n", "\n", out).rstrip()


def load_json(name, default):
    f = GEN / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default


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


def wanted_slots(now, times=None):
    out = []
    for d in range(0, 3):
        day = (now + timedelta(days=d)).date()
        for t in (TIMES if times is None else times):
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


def reel_queue(bank):
    """Reihenfolge für Reels: Tipps, Zitate, Listen, This-or-that im Wechsel, jedes 4. Reel eine Bingo-Karte."""
    # von hinten beginnen, damit Reel und Bild-Post am selben Tag nicht dasselbe Thema haben
    pools = {k: [b for b in bank if b["type"] == k][::-1] for k in ("tip", "quote", "list", "thisorthat")}
    pools["setup"] = load_json("setups.json", [])
    bingo = [b for b in bank if b["type"] == "bingo"]
    items = [[b["icon"], b["item"]] for b in bingo][:24]
    while len(items) < 24:
        items.append(items[len(items) % max(1, len(bingo))] if bingo else ["spark", "your idea"])
    q, i, j = [], 0, 0
    order = ("tip", "setup", "thisorthat", "quote", "list")
    while any(pools.values()):
        if i % 4 == 3:
            rot = (i // 4) % len(items)
            it = items[rot:] + items[:rot]
            it = it[:12] + [["FREE", ""]] + it[12:23]
            q.append({"type": "bingo", "items": it, "title": "2027 bingo",
                      "caption": "24 ideas for your 2027 bingo card.\n\nfive in a row and it's bingo. which square is first?"})
        else:
            for off in range(len(order)):
                k = order[(j + off) % len(order)]
                if pools[k]:
                    q.append(pools[k].pop(0)); break
            j += 1
        i += 1
    return q


def render_reel(spec, out_dir):
    from playwright.sync_api import sync_playwright
    frames = out_dir / "_frames"
    frames.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto((GEN / "reel.html").as_uri())
        pg.wait_for_load_state("networkidle")
        dur = pg.evaluate("([s,h]) => renderReel(s,h)", [spec, HANDLE])
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(600)
        el = pg.locator("#v")
        n = int(dur * FPS)
        for i in range(n):
            pg.evaluate(f"setT({i / FPS})")
            el.screenshot(path=str(frames / f"f{i:04d}.jpg"), type="jpeg", quality=90)
        b.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(frames / "f%04d.jpg"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-profile:v", "high",
                    "-movflags", "+faststart", str(out_dir / "reel.mp4")], check=True)
    for f in frames.iterdir():
        f.unlink()
    frames.rmdir()
    return dur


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
        (out / "caption.txt").write_text(limit_hashtags(spec["caption"]) + "\n", encoding="utf-8")
        (out / "post.json").write_text(json.dumps({"publish_at": dt.isoformat(), "ai_generated": False}, indent=2) + "\n", encoding="utf-8")
        log(f"Angelegt: {name} ({n} Bild{'er' if n > 1 else ''}, {dt:%d.%m. %H:%M} Uhr)")
    # Reels
    rq = reel_queue(bank)
    hooks_bank = load_json("hooks.json", {})
    have = existing_slots()
    for dt in [d for d in wanted_slots(now, REEL_TIMES) if d.strftime("%Y-%m-%d %H:%M") not in have]:
        k = state.get("reel_next", 0)
        if k >= len(rq):
            k = 0
        spec = dict(rq[k])
        state["reel_next"] = k + 1
        hooks = hooks_bank.get(spec["type"]) or []
        if hooks and not spec.get("hook"):
            n = state.setdefault("hook_next", {}).get(spec["type"], 0)
            spec["hook"] = hooks[n % len(hooks)]
            state["hook_next"][spec["type"]] = n + 1
        name = f"{dt:%Y-%m-%d-%H%M}-reel-{spec['type']}-{slug(spec.get('title') or spec.get('text') or '')}"
        out = POSTS / name
        out.mkdir(parents=True, exist_ok=True)
        dur = render_reel(spec, out)
        cap = spec["caption"]
        if "free on the app store" not in cap:
            cap += "\n\nyearly edit is free on the app store, link in bio."
        (out / "caption.txt").write_text(limit_hashtags(cap) + "\n", encoding="utf-8")
        (out / "post.json").write_text(json.dumps({"publish_at": dt.isoformat(), "ai_generated": False}, indent=2) + "\n", encoding="utf-8")
        log(f"Reel angelegt: {name} ({dur:.0f} Sekunden, {dt:%d.%m. %H:%M} Uhr)")
        todo.append(dt)
    STATE.write_text(json.dumps(state) + "\n")
    git("add", "-A")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode != 0:
        git("commit", "-m", f"Neue Posts angelegt ({len(todo)})")
        git("push")
        log("Gespeichert.")


if __name__ == "__main__":
    main()
