# Auftrag: Filmdatenbank (Bau 3.0.71) – NUR LESEN, nicht ändern

Nutzerwunsch (Vorschau abgenommen, "OK baue"): 
1. Neuer Reiter „Filmdatenbank“ in den Einstellungen (setNav-Seitenleiste): TMDB-Schlüssel + Prüfen, Region, Sprache, Haken „Unterordner mitlesen“ (Standard AUS, nur diese Funktion), Haken Info-Box Monitor 1 / Monitor 2 / Kinderfilme getrennt, Knöpfe Jetzt scannen / Zwischenspeicher leeren, „Meine Internetseiten“ (Name, Adresse mit {titel}/{jahr}, an/aus, Testen, Hinzufügen, Haken „KI prüft die Seiten selbst“).
2. Scan: Filme aus Ordner A und B (DIR.A/DIR.B, mit/ohne Unterordner) -> Titel+Jahr per fmtName -> TMDB (Suche, dann Sammlung belongs_to_collection, Teile der Sammlung) -> je Sammlung vorhanden/fehlt (Film in A ODER B zählt). Ergebnis in Datei HOME/filmdb.json (Cache, nur Neues nachfragen). Läuft im Hintergrund (Task, Balken).
3. Info-Box auf Monitor 1 (Intern) und Monitor 2 (Extern), wie die Karten missCard/intCntCard (SHOWS, shKey), schmaler auf M2. Zeigt Sammlungen, fehlende Filme, „Neu & bald“. Klick auf Film -> Links-Fenster.
4. Links-Fenster: Film (Titel, Jahr), Status fehlt/vorhanden, „Meine Internetseiten“ (je Seite gefunden / nicht gefunden + Öffnen bzw. Suche öffnen), immer dabei TMDB, JustWatch, Trailer. Prüfen nur wenn der Haken an ist und die Seite es erlaubt; sonst nur Suchlink. Nichts kaufen/laden.
5. Neu & bald: TMDB now_playing/upcoming (Region DE), Treffer aus eigenen Sammlungen hervorheben.

Regeln: nichts löschen/verschieben/umbenennen; keine neuen Emojis außer Symbol-Map M (+ ✓ ✕ ▶); nichts flackert (listPatch/setH/qPatch, Schleifen-Texte mit setT); Hell-Blau-Design; Python: Linux-Pfade nie mit Path; Version 3.0.71 + FINAL.txt + RELEASE.md („Neu in 1.0“ oben) + CLAUDE.md-Notiz; erst lokal mit Playwright testen, dann pushen. TMDB-Schlüssel nie loggen. URL-Vorlagen nur http/https.
