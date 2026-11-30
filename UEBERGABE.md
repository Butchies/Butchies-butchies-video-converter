# Übergabe-Prompt – Butchies Video Converter AI (Stand 30.11.2026)

Eigenständiges Windows-Programm (Filme umwandeln, Ordner-Abgleich, Qualitätsprüfung). Aufbau, alle Funktionen je Version und Regeln stehen in `CLAUDE.md` – zuerst lesen. Nutzer: Deutsch, technisch unerfahren, einfach erklären; bei Releases Fortschritt in Prozent (ca. alle 5 %) angeben. Nicht mit dem Encode Studio zusammenlegen.

## Was gemacht wurde
- Version **2.9.10** (29.11.2026): Konverter mit mehreren Arbeitern (Prozessor + 2 Grafikkarten), Auto-Qualität/Zielgröße, VMAF-Suche, Ton-Aufbereiter, Nacht-Planer, Zwei-Monitor-Ansicht, Ordner-Abgleich mit Rechtsklick-Menü, Qualitätsprüfung Kopie vs. Original, Gruppen-Namen, Selbst-Update direkt von GitHub (ab 2.9.5), Systemprüfung.
- Letzte Änderungen: 2.9.4 (fehlende Spuren blockieren Vormerken nicht), 2.9.7 „Alle markieren“, 2.9.8 „Markierte verarbeiten“ startet direkt + Fortschritt beim Prüfen, 2.9.9 Grafikkarten-Bitrate richtig begrenzt (keine falschen „Qualität 73“-Sprünge), 2.9.10 Fortschrittsbalken springt nicht mehr zurück.

## Was offen ist
- In den Dateien ist keine offene Aufgabenliste geführt – offen ist, was der Nutzer als Nächstes meldet. Zuerst nachfragen, ob 2.9.9/2.9.10 bei ihm (342 Filme von der NAS) jetzt sauber laufen.
- Wiederkehrende Risiken: 2 Monitore mit gemischten GPUs (iGPU 760M + externe RX 7600M XT), Bitrate/Qualität je Encoder, Dateien „in Arbeit“ im Ordner-Abgleich.

## Ablauf bei Änderungen
`VERSION` in `butchies_video_converter.py` erhöhen → „Neu in …“ oben in `RELEASE.md` → push `main` → Workflow `build.yml` baut `Butchies_Video_Converter-Setup.exe` (Release `v<VERSION>`); das Programm aktualisiert sich selbst.
