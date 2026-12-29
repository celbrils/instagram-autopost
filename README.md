# Instagram Autopost für @yearly.edit

Dieses Projekt veröffentlicht Posts automatisch auf Instagram. Du legst einen Ordner mit Bildern, Caption und Uhrzeit an, und GitHub postet ihn zur geplanten Zeit über die offizielle Instagram-API. Dein Instagram-Passwort wird dafür nie gebraucht.

**So funktioniert es:** Alle 30 Minuten prüft GitHub Actions, ob ein Post fällig ist. Wenn ja, werden die Bilder in JPEG umgewandelt, unter einer öffentlichen GitHub-Adresse bereitgestellt und über die Instagram-API veröffentlicht. Danach wird der Post als „posted“ markiert. Einmal pro Woche verlängert ein zweiter Ablauf automatisch den Zugangsschlüssel, der sonst nach 60 Tagen abläuft.

---

## Einrichtung (einmalig, ca. 30–45 Minuten)

### 1. Instagram auf ein professionelles Konto umstellen

In der Instagram-App: Profil → Menü → **Konto-Typ und Tools** → **Zu professionellem Konto wechseln** → Creator oder Business. Das ist kostenlos und Voraussetzung für die API.

### 2. Meta-App anlegen und Token erzeugen

1. Öffne **developers.facebook.com**, melde dich an und registriere dich bei Bedarf als Entwicklerin.
2. **Meine Apps → App erstellen.** Wähle als Anwendungsfall die Verwaltung von Nachrichten und Inhalten auf Instagram.
3. Öffne im Dashboard den Bereich **API-Einrichtung mit Instagram-Login** (API setup with Instagram login).
4. Füge unter „Zugriffsschlüssel generieren“ dein Konto **@yearly.edit** hinzu, melde dich mit Instagram an und erlaube die Berechtigungen, insbesondere `instagram_business_content_publish`.
5. Klicke auf **Token generieren** und kopiere das Token (es beginnt meist mit `IGAA…`).
6. Notiere die **Instagram-Konto-ID**, die neben deinem Konto angezeigt wird.

Für dein eigenes Konto reicht der Entwicklungsmodus der App. Eine App-Prüfung durch Meta ist nur nötig, wenn fremde Konten deine App nutzen sollen. Die Meta-Oberfläche ändert sich gelegentlich; wenn ein Menüpunkt anders heißt, hilft die offizielle Anleitung „Instagram API with Instagram Login“.

### 2b. Alternative: Einrichtung mit Facebook-Login

Wenn im Meta-Dashboard nur **„API-Einrichtung mit Facebook-Login“** angeboten wird, funktioniert auch dieser Weg. Vorteil: Das Token läuft nicht ab.

**Voraussetzungen**

1. Eine **Facebook-Seite** für Yearly Edit (facebook.com → Menü → Seiten → Neue Seite erstellen).
2. Instagram mit der Seite verknüpfen: Auf der Facebook-Seite unter **Einstellungen → Verknüpfte Konten → Instagram** mit @yearly.edit verbinden.

**Token erzeugen** (alles im Browser, ohne Programmierung)

1. Im Meta-Dashboard unter **App-Einstellungen → Allgemein** die **App-ID** notieren.
2. Den **Graph API Explorer** öffnen (developers.facebook.com/tools/explorer). Rechts oben deine App auswählen.
3. Bei **Berechtigungen** hinzufügen: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`, `business_management`.
4. **Generate Access Token** klicken und bestätigen. Dabei die Seite und @yearly.edit auswählen.
5. Das Token in den **Access Token Debugger** kopieren (developers.facebook.com/tools/debug/accesstoken), auf **Debug** und dann unten auf **Extend Access Token** klicken. Das neue, langlebige Token kopieren.
6. Zurück im Graph API Explorer das langlebige Token oben einfügen und diese Abfrage senden: `me/accounts`
   Bei deiner Seite stehen `id` (Seiten-ID) und `access_token` (Seiten-Token). **Dieses Seiten-Token ist dein `IG_ACCESS_TOKEN`.** Im Debugger sollte bei „Läuft ab“ jetzt **Nie** stehen.
7. Abfrage senden: `DEINE_SEITEN_ID?fields=instagram_business_account`
   Die angezeigte `id` ist deine **`IG_USER_ID`**.

**In GitHub zusätzlich eintragen:** Settings → Secrets and variables → Actions → Reiter **Variables** → **New repository variable**: Name `IG_LOGIN`, Wert `facebook`. Das Secret `GH_PAT` brauchst du bei diesem Weg nicht.

### 3. GitHub-Repository anlegen

1. Erstelle ein kostenloses Konto auf **github.com**.
2. **New repository** → Name z. B. `instagram-autopost` → **Public** auswählen → erstellen.
   Das Repository muss öffentlich sein, weil Instagram die Bilder von einer öffentlichen Adresse lädt. Geplante Posts sind dadurch vorab für alle sichtbar, die das Repository finden.
3. Lade alle Dateien aus diesem Ordner hoch (**Add file → Upload files**, inklusive des Ordners `.github`).
   Tipp: Der Ordner `.github` ist auf dem Mac versteckt. Mit `Cmd + Shift + .` im Finder einblenden.

### 4. Secrets eintragen

Im Repository: **Settings → Secrets and variables → Actions → New repository secret**

| Name | Inhalt |
|---|---|
| `IG_USER_ID` | deine Instagram-Konto-ID aus Schritt 2 |
| `IG_ACCESS_TOKEN` | das Token aus Schritt 2 |
| `GH_PAT` | ein GitHub-Token, damit das Instagram-Token automatisch verlängert werden kann (siehe unten) |

**GH_PAT erstellen:** github.com → Profilbild → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**. Nur dieses Repository auswählen, unter Berechtigungen **Secrets: Read and write** setzen. Ablaufdatum z. B. 1 Jahr, dann Token kopieren und als `GH_PAT` eintragen.

### 5. Testen

1. Im Repository auf **Actions** gehen und die Workflows aktivieren, falls GitHub danach fragt.
2. **Instagram Autopost → Run workflow**, „Testlauf ohne Veröffentlichen“ angehakt lassen → starten.
3. Im Protokoll sollte stehen, welche Posts fällig sind, bzw. „Keine fälligen Posts“.
4. **Instagram-Token verlängern → Run workflow** einmal manuell starten. Wenn dort „Token verlängert“ steht, funktioniert die automatische Verlängerung.

Für einen echten Test: Setze in `posts/2026-12-29-1800-bingo-ideas/post.json` die Uhrzeit auf einige Minuten in der Vergangenheit und starte **Run workflow** ohne Testlauf-Haken. Der Post erscheint dann sofort auf Instagram.

---

## Neue Posts anlegen

Für jeden Post einen neuen Ordner in `posts/` anlegen, am besten mit Datum im Namen:

```
posts/
  2027-01-02-bingo-reel/
    post.json
    caption.txt
    1.png
    2.png
    3.png
```

**post.json**

```json
{
  "publish_at": "2027-01-02T18:00:00+01:00",
  "ai_generated": false
}
```

- `publish_at`: Datum und Uhrzeit mit Zeitzone. `+01:00` ist deutsche Winterzeit, `+02:00` Sommerzeit.
- `ai_generated`: `true`, wenn die Bilder mit KI erzeugt wurden. Instagram zeigt dann den Hinweis „KI-Info“ an.

**caption.txt:** die Caption inklusive Hashtags (höchstens 2.200 Zeichen und 30 Hashtags).

**Dateien:**

- 1 Bild = normaler Bild-Post
- 2 bis 10 Bilder = Karussell, Reihenfolge nach Dateiname (1, 2, 3 …)
- 1 Video (`.mp4`) = Reel
- Empfohlenes Format: 1080 × 1350 px (4:5). PNG, JPG und WEBP werden automatisch in JPEG umgewandelt.

Nach dem Veröffentlichen schreibt das Skript `status`, `media_id`, `permalink` und `posted_at` in die `post.json`. Dieser Ordner wird danach nie wieder gepostet.

**Mit Claude:** Bitte Claude, dir einen Post-Ordner (Bilder, `caption.txt`, `post.json`) zu erstellen, und lade ihn in `posts/` hoch. Mit Claude Code kann Claude die Ordner auch direkt ins Repository committen.

---

## Gut zu wissen

- **Ein Post pro Lauf:** Sind mehrere Posts gleichzeitig fällig (z. B. weil du die Einrichtung erst abends fertig hast), veröffentlicht das Skript pro Lauf nur einen, also etwa alle 30 Minuten einen. So erscheinen nie alle auf einmal.
- **Pünktlichkeit:** GitHub startet geplante Abläufe manchmal einige Minuten zu spät. Ein Post für 18:00 Uhr erscheint also meist zwischen 18:00 und 18:40 Uhr.
- **Limit:** Instagram erlaubt über die API höchstens 50 Posts pro Konto in 24 Stunden; ein Karussell zählt als ein Post.
- **Ruhende Repositories:** Bei öffentlichen Repositories ohne neue Commits pausiert GitHub geplante Abläufe nach 60 Tagen. Da das Skript nach jedem Post selbst committet, passiert das nur, wenn du lange gar nichts postest. Dann einfach unter **Actions** wieder aktivieren.
- **Token abgelaufen:** Falls die Verlängerung einmal fehlschlägt (z. B. weil 60 Tage nichts lief), im Meta-Dashboard ein neues Token erzeugen und das Secret `IG_ACCESS_TOKEN` ersetzen.
- **Stories** werden von diesem Skript nicht gepostet.
- **Fehler:** Unter **Actions** siehst du bei jedem Lauf ein Protokoll. GitHub schickt dir außerdem eine E-Mail, wenn ein Lauf fehlschlägt.

## Dateien in diesem Projekt

| Datei | Zweck |
|---|---|
| `scripts/autopost.py` | findet fällige Posts und veröffentlicht sie |
| `scripts/refresh_token.py` | verlängert das Instagram-Token |
| `.github/workflows/autopost.yml` | startet das Posten alle 30 Minuten |
| `.github/workflows/refresh-token.yml` | verlängert das Token jeden Montag |
| `posts/` | Bingo-Post am 29.12.2026 um 18:00 Uhr und Resolution-Post am 30.12.2026 um 19:00 Uhr |
