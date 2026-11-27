# EpiEye – Website (epieye.app)

Statische Website, zweisprachig (Englisch unter `/`, Deutsch unter `/de/`). Keine Cookies, kein Tracking, keine externen Schriften.

- `quelle/` – Texte und Gestaltung: `bauen.py` (alle Texte EN + DE), `stil.css`, `signal.js` (Live-Kurve), `effekte.js` (Animationen), `assets/`
- `docs/` – fertige Website, wird von `python quelle/bauen.py` neu erzeugt. Diesen Ordner veröffentlicht GitHub Pages.

Ansehen ohne Server: `docs/index.html` doppelklicken.

Veröffentlicht über GitHub Pages: Repo `TurgayTurk/epieye-website`, Branch `main`, Ordner `/docs`, eigene Domain epieye.app
(`docs/CNAME`), DNS bei Hostinger (4 A-, 4 AAAA-Einträge, CNAME www).

Ändern: Text in `quelle/bauen.py` anpassen → `python quelle/bauen.py` → committen → pushen. Nach 1–2 Minuten ist es online.
