# Automatische Posts

Dieses Paket erstellt jeden Tag automatisch neue Posts und legt sie in `posts/` ab. Das bestehende Autopost veröffentlicht sie dann zur geplanten Zeit. Du musst nichts mehr hochladen oder committen.

## So funktioniert es

- Zweimal am Tag (ca. 3 und 15 Uhr) läuft „Posts erstellen“.
- Für die nächsten 36 Stunden legt es pro Zeitpunkt einen Post an: **09:00, 13:00 und 19:00 Uhr**.
- Die Inhalte kommen aus `generator/content.json`, einer Ideenbank mit 81 Posts (Tipps, Zitate, Bingo-Ideen, „This or that“, Listen-Karussells, App-Features), also genug für 27 Tage. Danach beginnt sie von vorne.
- Die Bilder werden im illustrierten Braun-Creme-Stil erzeugt.
- Zusätzlich entsteht jeden Tag **ein animiertes Reel** (9:16, 8–12 Sekunden, ohne Musik) um **16:00 Uhr**: Tipps, Zitate, Listen, „This or that“ mit Countdown und jedes vierte Mal eine Bingo-Karte, die sich füllt.

## Einstellungen (optional)

Unter Settings → Secrets and variables → Actions → **Variables**:

| Name | Beispiel | Wirkung |
|---|---|---|
| `POST_TIMES` | `09:00,13:00,19:00` | Uhrzeiten (deutsche Zeit), auch weniger oder mehr möglich |
| `IG_HANDLE` | `@yearlyedit.app` | Name, der klein auf den Bildern steht |
| `REEL_TIMES` | `16:00` | Uhrzeit(en) für Reels; leer lassen (Wert `none`) = keine Reels |

## Posts ansehen oder ändern

- Die nächsten Posts liegen immer in `posts/` (Ordnername = Datum und Uhrzeit).
- Einen Post nicht veröffentlichen: den Ordner löschen, bevor die Zeit erreicht ist.
- Neue Ideen: in `generator/content.json` ergänzen oder Claude bitten, neue Ideen in diesem Format zu schreiben.
