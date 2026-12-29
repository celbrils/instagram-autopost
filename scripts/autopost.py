"""
Veröffentlicht fällige Posts aus dem Ordner posts/ automatisch auf Instagram.

Ablauf pro Lauf:
  1. Alle Ordner in posts/ mit einer post.json lesen.
  2. Fällige Posts finden (publish_at liegt in der Vergangenheit, status ist nicht "posted").
  3. Bilder in JPEG umwandeln (Instagram akzeptiert für Bilder nur JPEG) und ins Repo pushen,
     damit sie unter einer öffentlichen URL erreichbar sind.
  4. Über die Instagram-API (Instagram Login, graph.instagram.com) Container anlegen,
     warten bis sie fertig sind, dann veröffentlichen.
  5. Ergebnis (Media-ID, Link, Zeitpunkt) in post.json zurückschreiben.

Umgebungsvariablen:
  IG_USER_ID        Instagram-Konto-ID (aus dem Meta-Entwickler-Dashboard)
  IG_ACCESS_TOKEN   Instagram-User-Access-Token (beginnt meist mit "IGAA")
  GITHUB_REPOSITORY wird von GitHub Actions gesetzt, z. B. "deinname/instagram-autopost"
  DRY_RUN           "1" = nur anzeigen, was passieren würde, nichts veröffentlichen
"""

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image

API_VERSION = os.environ.get("IG_API_VERSION") or "v26.0"
# "instagram" = Token aus "API-Einrichtung mit Instagram-Login" (graph.instagram.com)
# "facebook"  = Token aus "API-Einrichtung mit Facebook-Login" (graph.facebook.com, Instagram mit Facebook-Seite verknüpft)
_TOKEN_START = os.environ.get("IG_ACCESS_TOKEN", "").strip().strip('"').strip("'").strip()[:3].upper()
# Automatisch erkennen: Facebook-Tokens beginnen mit "EAA", Instagram-Tokens mit "IG".
# Die Variable IG_LOGIN ist nur noch nötig, wenn die Erkennung einmal nicht passt.
if _TOKEN_START == "EAA":
    LOGIN = "facebook"
elif _TOKEN_START.startswith("IG"):
    LOGIN = "instagram"
else:
    LOGIN = (os.environ.get("IG_LOGIN") or "instagram").strip().lower()
HOST = "graph.facebook.com" if LOGIN == "facebook" else "graph.instagram.com"
API = f"https://{HOST}/{API_VERSION}"
ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "posts"
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_EXT = {".mp4", ".mov"}
MAX_CAPTION = 2200
MAX_HASHTAGS = 30
DRY_RUN = os.environ.get("DRY_RUN", "0") == "1"
# Höchstens so viele Posts pro Lauf. Wenn mehrere gleichzeitig fällig sind (z. B. nach einer Pause),
# erscheinen sie so im Abstand von etwa 30 Minuten statt alle auf einmal.
MAX_PER_RUN = int(os.environ.get("MAX_PER_RUN", "1"))


def log(msg):
    print(msg, flush=True)


def fail(msg):
    print(f"::error::{msg}", flush=True)
    sys.exit(1)


# ---------- Posts finden ----------

def load_posts():
    posts = []
    for folder in sorted(p for p in POSTS.iterdir() if p.is_dir()):
        meta_file = folder / "post.json"
        if not meta_file.exists():
            continue
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        caption_file = folder / "caption.txt"
        if "caption" not in meta and caption_file.exists():
            meta["caption"] = caption_file.read_text(encoding="utf-8").strip()
            meta["_caption_from_file"] = True
        posts.append((folder, meta))
    return posts


def media_files(folder):
    files = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXT | VIDEO_EXT]
    # Reihenfolge nach Dateiname: 1.png, 2.png, ... (natürliche Sortierung)
    def key(f):
        stem = f.stem
        return (0, int(stem)) if stem.isdigit() else (1, stem)
    return sorted(files, key=key)


def is_due(meta, now):
    if meta.get("status") == "posted":
        return False
    when = meta.get("publish_at")
    if not when:
        return False
    publish_at = datetime.fromisoformat(when)
    if publish_at.tzinfo is None:
        fail(f"publish_at ohne Zeitzone: {when}. Bitte z. B. '2026-12-30T18:00:00+01:00' schreiben.")
    return publish_at <= now


def validate(folder, meta, files):
    caption = meta.get("caption", "")
    if len(caption) > MAX_CAPTION:
        fail(f"{folder.name}: Caption ist länger als {MAX_CAPTION} Zeichen.")
    if caption.count("#") > MAX_HASHTAGS:
        fail(f"{folder.name}: mehr als {MAX_HASHTAGS} Hashtags.")
    if not files:
        fail(f"{folder.name}: keine Bilder oder Videos gefunden.")
    if len(files) > 10:
        fail(f"{folder.name}: ein Karussell darf höchstens 10 Elemente haben.")


# ---------- Bilder vorbereiten und öffentlich machen ----------

def to_jpeg(folder, files):
    """Wandelt Bilder in JPEG um (Ordner _jpg/). Videos bleiben unverändert."""
    out_dir = folder / "_jpg"
    out_dir.mkdir(exist_ok=True)
    result = []
    for f in files:
        if f.suffix.lower() in VIDEO_EXT:
            result.append(f)
            continue
        target = out_dir / f"{f.stem}.jpg"
        if not target.exists():
            img = Image.open(f)
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                bg = Image.new("RGB", img.size, (255, 255, 255))
                bg.paste(img, mask=img.split()[-1])
                img = bg
            else:
                img = img.convert("RGB")
            img.save(target, "JPEG", quality=92, optimize=True)
        result.append(target)
    return result


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def push_and_get_sha(message):
    git("add", "-A", "posts")
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode != 0
    if staged:
        git("commit", "-m", message)
        git("push")
    return git("rev-parse", "HEAD")


def public_url(path, sha):
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        fail("GITHUB_REPOSITORY fehlt. Das Skript ist für GitHub Actions gedacht.")
    rel = path.relative_to(ROOT).as_posix()
    # Link auf den genauen Commit, damit kein veralteter Cache ausgeliefert wird.
    return f"https://raw.githubusercontent.com/{repo}/{sha}/{rel}"


# ---------- Instagram-API ----------

def api(method, path, **params):
    # Leerzeichen, Zeilenumbrüche oder Anführungszeichen beim Einfügen des Secrets ignorieren
    token = os.environ["IG_ACCESS_TOKEN"].strip().strip('"').strip("'").strip()
    send = {"params": params} if method == "GET" else {"data": params}  # lange Captions im Body, nicht in der URL
    if LOGIN == "facebook":
        params = {**params, "access_token": token}
        send = {"params": params} if method == "GET" else {"data": params}
    r = requests.request(method, f"{API}/{path}", headers={"Authorization": f"Bearer {token}"}, timeout=60, **send)
    data = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        hint = ""
        if r.status_code in (400, 401) and "parse" in str(err.get("message", "")).lower():
            hint = (" | Tipp: Beginnt dein Token mit 'IGAA', setze die Variable IG_LOGIN auf 'instagram'. "
                    "Beginnt es mit 'EAA', setze IG_LOGIN auf 'facebook'. "
                    f"Aktuell eingestellt: '{LOGIN}'. Prüfe auch, ob das Secret vollständig und ohne Leerzeichen eingefügt ist.")
        fail(f"Instagram-API-Fehler ({r.status_code}) bei {path}: {err.get('message', r.text)}{hint}")
    return data


def wait_ready(container_id, timeout=600):
    """Wartet, bis ein Container fertig verarbeitet ist (Videos brauchen länger)."""
    start = time.time()
    while time.time() - start < timeout:
        status = api("GET", container_id, fields="status_code,status").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            info = api("GET", container_id, fields="status")
            fail(f"Container {container_id} fehlgeschlagen: {info.get('status')}")
        time.sleep(5)
    fail(f"Container {container_id} war nach {timeout} Sekunden nicht fertig.")


def item_params(url, is_video):
    return {"media_type": "VIDEO", "video_url": url} if is_video else {"image_url": url}


def publish(meta, urls_and_types):
    ig_user = os.environ["IG_USER_ID"]
    caption = meta.get("caption", "")
    extra = {}
    if meta.get("ai_generated") and LOGIN != "facebook":
        extra["is_ai_generated"] = "true"

    if len(urls_and_types) == 1:
        url, is_video, path = urls_and_types[0]
        if is_video:
            container = upload_reel(ig_user, path, caption, extra) or \
                api("POST", f"{ig_user}/media", caption=caption, media_type="REELS", video_url=url, **extra)["id"]
        else:
            container = api("POST", f"{ig_user}/media", caption=caption, image_url=url, **extra)["id"]
    else:
        children = []
        for url, is_video, _ in urls_and_types:
            cid = api("POST", f"{ig_user}/media", is_carousel_item="true", **item_params(url, is_video))["id"]
            wait_ready(cid)
            children.append(cid)
        container = api("POST", f"{ig_user}/media", media_type="CAROUSEL",
                        children=",".join(children), caption=caption, **extra)["id"]

    wait_ready(container)
    media_id = api("POST", f"{ig_user}/media_publish", creation_id=container)["id"]
    permalink = api("GET", media_id, fields="permalink").get("permalink", "")
    return media_id, permalink


def upload_reel(ig_user, path, caption, extra):
    """Lädt ein Reel direkt hoch (ohne öffentliche Video-Adresse). Gibt None zurück, wenn das nicht klappt."""
    try:
        token = os.environ["IG_ACCESS_TOKEN"].strip().strip('"').strip("'").strip()
        data = api("POST", f"{ig_user}/media", caption=caption, media_type="REELS",
                   upload_type="resumable", share_to_feed="true", **extra)
        cid = data["id"]
        uri = data.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{API_VERSION}/{cid}"
        size = path.stat().st_size
        with open(path, "rb") as fh:
            r = requests.post(uri, data=fh, timeout=300, headers={
                "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
        if r.status_code >= 400:
            log(f"Direkter Video-Upload fehlgeschlagen ({r.status_code}), versuche es über die Video-Adresse.")
            return None
        log(f"Reel hochgeladen ({size // 1024} KB), Instagram verarbeitet das Video …")
        return cid
    except SystemExit:
        log("Direkter Video-Upload nicht möglich, versuche es über die Video-Adresse.")
        return None


def check_limit():
    ig_user = os.environ["IG_USER_ID"]
    data = api("GET", f"{ig_user}/content_publishing_limit", fields="quota_usage,config")
    entry = (data.get("data") or [{}])[0]
    used = entry.get("quota_usage", 0)
    total = entry.get("config", {}).get("quota_total", 50)
    log(f"Veröffentlichungs-Limit: {used} von {total} in den letzten 24 Stunden genutzt.")
    return used < total


# ---------- Hauptprogramm ----------

def check_connection():
    """Prüft im Testlauf, ob Token und Konto-ID funktionieren, ohne etwas zu posten."""
    if not (os.environ.get("IG_USER_ID") and os.environ.get("IG_ACCESS_TOKEN")):
        log("Hinweis: Secrets IG_USER_ID / IG_ACCESS_TOKEN fehlen, Verbindung wird nicht geprüft.")
        return
    info = api("GET", os.environ["IG_USER_ID"], fields="username")
    log(f"Verbindung OK: angemeldet als @{info.get('username', '?')} (Login: {LOGIN}).")
    check_limit()


def main():
    now = datetime.now(timezone.utc)
    if DRY_RUN:
        check_connection()
    due = [(f, m) for f, m in load_posts() if is_due(m, now)]
    if not due:
        log("Keine fälligen Posts.")
        return
    due.sort(key=lambda fm: datetime.fromisoformat(fm[1]["publish_at"]))
    if len(due) > MAX_PER_RUN:
        log(f"{len(due)} Posts fällig, veröffentliche {MAX_PER_RUN} jetzt, den Rest in den nächsten Läufen.")
        due = due[:MAX_PER_RUN]

    for folder, meta in due:
        files = media_files(folder)
        validate(folder, meta, files)
        log(f"Fällig: {folder.name} ({len(files)} Datei(en), geplant für {meta['publish_at']})")

    if DRY_RUN:
        log("Testlauf (DRY_RUN=1): Es wird nichts veröffentlicht.")
        return

    for var in ("IG_USER_ID", "IG_ACCESS_TOKEN"):
        if not os.environ.get(var):
            fail(f"Secret {var} fehlt. Bitte in GitHub unter Settings → Secrets → Actions anlegen.")

    if not check_limit():
        fail("Tageslimit erreicht. Die Posts werden beim nächsten Lauf versucht.")

    # Bilder aller fälligen Posts umwandeln und in einem Commit veröffentlichen.
    prepared = {folder: to_jpeg(folder, media_files(folder)) for folder, _ in due}
    sha = push_and_get_sha("Bilder für Instagram vorbereitet")

    for folder, meta in due:
        urls = [(public_url(p, sha), p.suffix.lower() in VIDEO_EXT, p) for p in prepared[folder]]
        log(f"Veröffentliche {folder.name} …")
        media_id, permalink = publish(meta, urls)
        meta.update({"status": "posted", "media_id": media_id, "permalink": permalink,
                     "posted_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        if meta.pop("_caption_from_file", False):
            meta.pop("caption", None)
        (folder / "post.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        log(f"Veröffentlicht: {permalink or media_id}")

    push_and_get_sha("Instagram-Posts als veröffentlicht markiert")


if __name__ == "__main__":
    main()
