"""
Verlängert das Instagram-Access-Token (gültig 60 Tage) und speichert das neue Token
als GitHub-Secret IG_ACCESS_TOKEN. Läuft wöchentlich über GitHub Actions.

Umgebungsvariablen:
  IG_ACCESS_TOKEN   aktuelles Token
  GH_TOKEN          GitHub-Token mit Schreibrecht auf Secrets (für "gh secret set")
"""
import os
import subprocess
import sys

import requests

if (os.environ.get("IG_LOGIN") or "instagram").strip().lower() == "facebook":
    print("Facebook-Login: Das Seiten-Token läuft nicht ab, keine Verlängerung nötig.")
    sys.exit(0)

token = os.environ.get("IG_ACCESS_TOKEN")
if not token:
    print("::error::Secret IG_ACCESS_TOKEN fehlt.")
    sys.exit(1)

r = requests.get("https://graph.instagram.com/refresh_access_token",
                 params={"grant_type": "ig_refresh_token", "access_token": token}, timeout=60)
data = r.json()
if r.status_code >= 400 or "access_token" not in data:
    print(f"::error::Token konnte nicht verlängert werden: {data}")
    print("Erzeuge im Meta-Entwickler-Dashboard ein neues Token und trage es als Secret IG_ACCESS_TOKEN ein.")
    sys.exit(1)

new = data["access_token"]
print(f"::add-mask::{new}")
subprocess.run(["gh", "secret", "set", "IG_ACCESS_TOKEN", "--body", new], check=True)
days = int(data.get("expires_in", 0)) // 86400
print(f"Token verlängert, gültig für weitere {days} Tage.")
