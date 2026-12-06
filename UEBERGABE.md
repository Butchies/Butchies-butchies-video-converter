# Übergabe für Claude (Stand 06.12.2026, Bau 3.0.63)

Lies zuerst `CLAUDE.md`. Der Nutzer schreibt Deutsch, ist technisch unerfahren: kurz und einfach erklären, nicht raten, bei Unklarheit EINE kurze Frage stellen. Nichts hochladen ohne sein ausdrückliches „ok“. Bei Releases Ladebalken in Prozent (ca. alle 5 %).

## Stand
- Veröffentlicht: 3.0.63 = Code von 3.0.60 + Prüfung beim Hineinziehen (`preExists`).
- 3.0.61 war nur ein Test (Code von 3.0.48), 3.0.62 = Code von 3.0.60. Die Nummern werden nur hochgezählt, weil der Updater höhere Tags braucht. Angezeigte Version bleibt „1.0“.

## Was geht (vom Nutzer bestätigt oder getestet)
- Bau 3.0.48 (Commit 5de79a1): Prüfung „schon umgewandelt“ im Format-Modus beim Start (`compatStart`) – Nutzer sagt: geht.
- 3.0.57: keine Namenszusätze „(Ton)/(Schärfe)“, alte Dateien werden beim Start zurückbenannt (`unsuffix`).
- 3.0.58: fertige Filme werden sofort mit „Fehlende Filme“ abgeglichen (`missFeed`).
- 3.0.59: „Schärfe + Ton“ nimmt nur Arbeiter aus der Nutzerauswahl (`parSlots`), Ton immer automatisch.

## Was NICHT ging / offen
- „Liste leeren“ (3.0.49–3.0.60) löschte die Originale automatisch in den Papierkorb. Der Nutzer fühlte sich getäuscht: er will, dass das Programm NICHTS von selbst löscht, nur anzeigt. In 3.0.63 ist das noch so drin (`clearList`); in der Arbeitskopie wurde zwischenzeitlich der alte Stand (Liste nur leeren, `$('#bClear').onclick=()=>{if(RUN.on)return;Q=[];selId=null;renderQ();update()}`) vorbereitet, aber NICHT veröffentlicht. Vor dem nächsten Release klären, was er genau will.
- Extern-Fenster: Der Nutzer zeigte ein Foto von 2.17.4 (Knöpfe oben rechts, Karte „Heute“, Format-Auswahl sichtbar, ohne KI-Monitor/„Fehlende Filme“/Zurücksetzen, Name groß statt in der Leiste). Änderungen dafür wurden gebaut, dann auf seinen Wunsch zurückgenommen („es geht nicht um Extern“). Nichts davon ist im Code. Nur nach klarer Ansage und mit Vorschau-Bild wieder angehen.
- „Schon da“-Prüfung: Beim Hineinziehen gab es nie eine. 3.0.63 prüft jetzt sofort (Ausgabeordner per `/api/exists` + Name/Jahr in Ordner B bei `*butchies-groove*`). Der Teil mit Ordner B wurde im Test nicht sauber durchgespielt (`DIR.B` füllte sich im Testlauf nicht). Mit Häkchen `#sShp` (Schärfe + Ton) ist die Prüfung absichtlich AUS: dort entscheidet die Ton-Datenbank (`sndSkip`), denn die Datei existiert und soll neu gerechnet werden.
- Ungeklärt: Kann bei „Schärfe + Ton“ ein zweites Exemplar (Doppelte) entstehen? Der Start-Check in `realRun` sucht nur nach genau demselben Dateinamen.
- Nutzerwunsch unklar geblieben: Was er an den Warteschlangen-Zeilen („übersprungen“, „ca. 2 Min“, „−31 %“) ändern wollte. Nachfragen statt raten.

## Arbeitsregeln aus diesem Gespräch
- Nicht ungefragt Dinge ändern, die nicht verlangt wurden. Erst genau verstehen, dann bauen, dann ein Bild/Test zeigen, dann auf „ok“ warten.
- Nutzer testet selbst auf seinem PC; lokale Tests nur mit Testdateien (`python3 butchies_video_converter.py --no-window` + Playwright).
- Vor dem Release: Syntaxprüfung der Skripte in `ui/index.html`, `VERSION` + `FINAL.txt` erhöhen, `RELEASE.md` und `CLAUDE.md` ergänzen.
