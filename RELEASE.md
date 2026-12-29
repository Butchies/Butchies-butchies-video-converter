**Neu in 1.0 – Final**
- Automatisch, „nur Ton/Format“: Bleibt das Bild unverändert (weil Umrechnen zu schlecht wäre), prüft das Programm am Ende nur noch den Ton – vorher kam bei H.264-Filmen der Fehler „Bild ist nicht H.265“.
- Ordner-Abgleich: neuer Knopf „Bilder-Scan“. Er sucht in Ordner B Bilder (Poster, Cover …), die nicht nach Butchies-Groove benannt sind, und zeigt sie in drei Gruppen: gehört zu einem Film (mit Vorschlag zum passenden Umbenennen), kein passender Film, doppelte Bilder. Du hakst ab, was umbenannt oder in den Papierkorb soll (nichts wird endgültig gelöscht).
- Automatisch: Wäre das Bild zu schlecht (unter deiner Mindest-Qualität), bleibt das Bild – aber der Ton wird trotzdem neu gemacht (AAC Stereo), statt den Film ganz zu überspringen.
- Automatisch: zielt direkt auf deine Mindest-Qualität und verkleinert schon ab 8 % Ersparnis (vorher 20 %).
- Zielgröße „Auto“ (Normal und Automatisch) geht jetzt bis zu deiner Mindest-Qualität herunter (mindestens 70). Vorher war die Untergrenze fest Note 75, deshalb sparten schon gut gepackte H.265-Filme nur ca. 13 %.
- Format „Automatisch“: Bleibt das Bild unverändert („Bild 1:1“), steht jetzt in Klammern der Grund (z. B. „Note wäre nur 67 (Mindest-Qualität 70)“ oder „würde nur ca. 12 % sparen (ab 20 %)“).
- Format „Automatisch“ (auch mit „Schärfe & Ton“) rechnet das Bild jetzt genau wie „Normal“: gleiche Zielgröße und Qualität aus deinen Einstellungen, je Arbeiter (Prozessor/Grafikkarte). Fällt die Qualität unter deine Mindest-Qualität (z. B. 70), wird das Bild nicht umgewandelt, das Original bleibt.
- Format „Automatisch“ nutzt jetzt deine Mindest-Qualität (z. B. 70) als Ziel. Vorher hielt die KI die Note des Originals minus 8 und verkleinerte H.265-Filme dadurch fast nie.
- Format „Automatisch“ mit Haken „Schärfe & Ton“: Die KI verkleinert jetzt auch Filme, die schon H.265 sind, wenn sich Platz sparen lässt (vorher blieb das Bild unverändert, nur der Ton wurde neu gemacht).
- Filmdatenbank: Filme wie „Mad Max 3 Beyond Thunderdome“ werden erkannt, auch wenn der Film bei TMDB ohne die Nummer heißt („Mad Max – Jenseits der Donnerkuppel“). Das gilt nur bei gleichem Erscheinungsjahr, damit „Cars 2“ nicht mit „Cars“ verwechselt wird.
- Filmdatenbank erkennt mehr Filme: „II“ = „2“ = „Teil 2“, „Zwei“ = „2“, ä/ö/ü = ae/oe/ue, „&“ = „und“, und fehlt im Dateinamen nur der Untertitel („Hotel Transsilvanien 3“), zählt der Film trotzdem. Die Suche versteht dasselbe.
- Filmdatenbank: Bei „vorhanden“ steht jetzt, an welcher Datei der Film erkannt wurde. Stimmt das nicht, gibt es den Knopf „Habe ich nicht“.
- Filmdatenbank: Titel und Jahr aus den Dateinamen werden besser erkannt (z. B. „Wonder Woman 1984 (2020)“, Dateiendung, Filme in eigenen Ordnern), TMDB-Abfragen werden bei Fehlern wiederholt, unsichere Treffer zählen nicht mehr als „vorhanden“, bis zu 6000 Filme.
- Format „Automatisch“: Filme, die schon denselben Codec (H.265) haben, werden jetzt mitgeprüft – über 2 GB werden sie verkleinert, sobald sie danach unter 2 GB passen.
- Format „Automatisch (KI entscheidet je Film)“: Die KI hält die Datei jetzt am liebsten unter 2 GB, solange die Bildnote dabei mindestens 75 bleibt.
- Auto-Größe zielt jetzt knapp über deiner Mindest-Qualität statt auf die Mitte und bleibt am liebsten unter 2 GB (solange die Note dabei mindestens 75 bleibt). Spart deutlich mehr Platz bei gleichem Bildeindruck.
- „Schärfe + Ton“ verteilt die Filme jetzt auf alle angehakten Arbeiter (beide Grafikkarten und Prozessor) statt alles auf die erste Grafikkarte zu legen.
- KI-Suche „Gibt es die Datei schon?“: Häkchen vor jedem Treffer (auch „Alle markieren“), Knöpfe Umbenennen und Löschen für mehrere Dateien auf einmal, dazu ✏️ und 🗑 in jeder Zeile. Gelöscht wird wie überall nur in den Papierkorb.
- Fehlende Filme: das Jahr steht jetzt bei jedem Film (auch aus „.2015.“ oder „[2015]“ im Namen). Die KI-Suche achtet genau auf Fortsetzungs-Nummern – „Honey 2“ liefert nicht mehr „Honey“ oder „Honey 3“.

- Filmdatenbank erkennt mehr Filme: Filme in eigenen Unterordnern zählen jetzt standardmäßig mit, Vergleich auch mit Originaltiteln und Kurztiteln („Alien“ = „Alien – Das unheimliche Wesen …“). Neu: Im Fenster eines Films „Habe ich schon“, falls doch einer fehlt.

- Nach Internet-/NAS-Ausfall geht es wieder von selbst weiter: Hängt ein Film ohne Fortschritt (4 Min.), wird er beendet und neu gestartet. „Stopp“ wirkt jetzt sofort, auch wenn die Verbindung hängt – der Arbeiter wird bei Bedarf ersetzt.

- „Fehlende Filme“: neue Suche (mehrere Wörter, Umlaute/Groß-Klein egal, Zähler) und Knopf „Film suchen“ je Film (Links + deine Internetseiten per KI).

- „Fehlende Filme“: Zeile „Große Ansicht mit Covern“ in der Karte und Knopf „Große Ansicht“ im Fenster – öffnet direkt den Reiter mit Covern.

- Filmdatenbank, große Ansicht: neuer Reiter „Fehlende Filme“ mit Covern (fehlende grau, wieder aufgetauchte in Farbe), Suche nach Titel/Jahr; Klick = Links und Film suchen auf deinen Internetseiten.

- Sammlungs-Fenster (z. B. „Halloween Filmreihe“) zeigt wieder die Film-Cover (vorhandene in Farbe, fehlende grau).

- Nach einem Netzausfall macht Intern jetzt von selbst weiter: bricht ein Film ab, versucht das Programm ihn bis zu 2× nach je 60 s neu (vorher nur Extern, 1×). Reste des Abbruchs (.teil-Datei) werden vor dem Neustart weggeräumt bzw. umgangen, wenn sie noch gesperrt sind.

- Filmdatenbank: neue Auswahl „Komplette Sammlungen“ in der großen Ansicht; der Kasten zeigt, wie viele Sammlungen komplett sind.

- Filmdatenbank: Erkennung deutlich besser – nimmt den passendsten TMDB-Treffer (nicht blind den ersten), probiert ohne Jahr nochmal und gleicht fehlende Teile einer Sammlung zusätzlich mit deinen Dateinamen ab. Vorhandene Filme werden nicht mehr als „fehlt“ gezeigt. Beim nächsten Scan wird alles neu geprüft.

- Filmdatenbank große Ansicht: bessere Suche (Titel, Sammlung, Jahr; Umlaute/Groß-Klein egal; mehrere Wörter), Auswahl Alle/Nur vorhandene/Nur fehlende/Nur kommende, Trefferzahl.

- Filmdatenbank: Cover von vorhandenen Filmen wurden von der blauen Fläche verdeckt – jetzt sichtbar; fehlende Filme grau ohne durchscheinenden Text.

- Filmdatenbank: große Ansicht mit Film-Covern (Sammlungen, Alle Filme, Neu & bald), Suche, „nur fehlende“; Klick auf ein Cover öffnet die Links. Fehlende Filme sind grau mit „fehlt“.

- **Fehler behoben: Die Filmdatenbank las keine Filme ein.** Der Scan hielt jede Datei für „in einem Unterordner“ und übersprang sie, solange „Unterordner mitlesen“ aus war (Standard). Jetzt werden Filme direkt im Ordner A/B gelesen, Unterordner nur mit dem Haken. Ohne gefundene Filme sagt die Meldung jetzt, woran es liegt.

- **Filmdatenbank: Einrichtung per Link.** Einstellungen → Filmdatenbank → Abschnitt „Datenbank“ → **+**. Du gibst den Link einer Seite ein, die KI liest die Startseite, findet das Suchfeld und schlägt Suchadressen vor (Suchformular, OpenSearch, sonst gängige Adressen), jede mit Probe-Suche. Du wählst eine aus, änderst Name und Adresse selbst, schaltest „Direkten Link zum Film suchen“ an oder aus, testest mit einem Film und speicherst. Bestehende Seiten lassen sich mit „Ändern“ erneut einrichten.

- **Filmdatenbank: direkter Link zum Film.** Bei deinen eigenen Internetseiten liest die KI die Ergebnisseite der Suche und gibt dir den Link, dessen Text zum Filmtitel passt (Knopf „Film öffnen“). „Suche öffnen“ bleibt daneben. Seiten, die ihre Ergebnisse erst per Skript nachladen oder eine Anmeldung brauchen, liefern nur die Suche.

- **Filmdatenbank (neu):** Einstellungen → „Filmdatenbank“. Das Programm liest deine Filme aus Ordner A und B (Unterordner nur bei eigenem Haken, Standard aus), fragt bei TMDB die Sammlungen ab und zeigt, welche Teile du hast und welche fehlen. Info-Box auf Monitor 1 und Monitor 2 (einzeln abschaltbar), Klick auf eine Sammlung zeigt alle Teile, Klick auf „Links“ öffnet das Links-Fenster: eigene Internetseiten (Name + Suchadresse mit {titel}/{jahr}, an/aus, Testen; die KI prüft, ob der Film dort steht), dazu immer TMDB, JustWatch und Trailer. „Neu & bald“ zeigt neue und kommende Filme (Region einstellbar), Treffer aus deinen Sammlungen oben. Es wird nichts gelöscht, verschoben oder umbenannt.

- **Extern: klare Meldung, wenn ein Film auf einem Laufwerk dieses PCs liegt** (z. B. D:\Downloads). Der Extern kommt nur an Filme auf dem NAS heran; solche Filme werden nicht mehr losgeschickt (vorher kam im Fehler-Protokoll „nicht eingebunden“), sondern bleiben mit Hinweis stehen.

- **Fehler behoben: Filme aus dem Extern-Fenster wurden auf dem Intern-PC gerechnet.** Beim Start mit „Schärfe + Ton“ liefen sie auf diesem PC statt auf Extern (Anzeige „Intern“, Extern leer). Jetzt gehen Filme der Extern-Liste immer an Extern.

- **Fehler behoben: Laufende Intern-Filme wurden im Fenster nicht angezeigt** (KI-Monitor stand auf „bereit“, obwohl oben „Intern 51 %“ lief). Das Fenster übernimmt jetzt laufende Filme vom Programm selbst: Liste, Monitor und Stopp-Knopf zeigen den echten Stand.

- **Fehler behoben: Der „Start“-Knopf blieb gesperrt, solange ein Film auf Extern lief** (und „Schärfe + Ton“ / „Nur Ton“ meldeten „Es läuft gerade schon etwas“). Jetzt zählt nur die eigene Seite: Extern läuft, Intern lässt sich trotzdem starten – und umgekehrt.

- **Fehler behoben: Intern startete nicht, solange Extern lief.** „Schärfe + Ton“-Filme auf der Grafikkarte warteten fälschlich auf jeden laufenden Extern-Film. Jetzt warten Intern und Extern nur noch auf Filme des eigenen Rechners.

- **Extern: Schalter „RAM-Puffer“ (Auto und Manuell, Standard aus):** Ist er an, holt das Programm die wartenden Filme selbst in den Arbeitsspeicher vom Extern (bis zu 10, immer mind. 10 GB RAM frei, /dev/shm = ca. 32 GB) und wandelt Film 1 schon um, während die nächsten nachkopiert werden. Das Ergebnis geht direkt aufs NAS. Passt ein Film nicht, liest Extern ihn wie bisher vom NAS.
- **„Schärfe + Ton“: Ton wieder manuell wählbar** (Stimmen: KI / leicht / stark, Gleiche Lautstärke, Leise Stellen anheben). Standard bleibt KI.

- **„Liste leeren“ nimmt auch übersprungene Filme aus der Liste** (es wird nichts gelöscht, die Originale bleiben). „Ton schon neu“-Filme zeigen wieder die orange Karte „⏭ übersprungen“ mit dem Grund.

- Beim Hineinziehen wird sofort geprüft, ob die fertige Datei schon da ist (auch Name+Jahr in Ordner B) – Anzeige „übersprungen“, nichts wird gelöscht. Nicht bei „Schärfe + Ton“ (dort entscheidet die Ton-Datenbank).

- Zurück auf den Stand von Bau 3.0.60 (Nutzerwunsch): alles aus 3.0.49–3.0.60 ist wieder drin.

- Zurück auf den Stand von Bau 3.0.48 (Nutzerwunsch): alle späteren Änderungen (3.0.49–3.0.60) sind wieder raus.

- **„Liste leeren“ löscht die Originale wieder (auch Intern):** Der Pfad der fertigen Datei wurde nur im Extern-Fenster gemerkt. Jetzt prüft das Programm bei jedem Film die neue Datei (da, fertig, gleich lang) und legt das Original in den Papierkorb.
- **Fertige Datei wird erkannt:** Gibt es die Ausgabedatei (gleicher Name im Ausgabeordner bzw. neben dem Original) schon, wird der Film übersprungen und nicht noch einmal umgewandelt.


- **Grafikkarte nur nach deiner Auswahl:** „Schärfe + Ton neu rechnen“ nimmt nur noch die Arbeiter, die du ausgewählt hast, und sucht sich nie selbst eine Grafikkarte aus. Bleibt das Bild unverändert (nur Ton), wird gar keine Grafikkarte benutzt. Der Ton ist immer „KI entscheidet“.


- **Fehlende Filme sofort abgehakt:** Ist ein Film fertig umgewandelt, wird er sofort per Filmname bei „Fehlende Filme“ als „wieder da“ eingetragen – egal in welchem Ordner er liegt, ohne Neu-Einlesen und ohne Suche. Gilt für Intern und Extern.


- **Dateinamen ohne „(Ton)“:** Ton- und Schärfe-Dateien bekommen keinen Zusatz mehr im Namen. Alte Dateien mit „(Ton)“, „(Schärfe)“ oder „(Schärfe + Ton)“ werden beim Start wieder normal benannt (nur wenn der Name frei ist).


- **Datenbank „Ton neu“:** Das Programm merkt sich, welche Filme schon den neuen Ton/das neue Bild haben (neue Datei und Original). Zu sehen im Film-Protokoll im Reiter „Ton neu“. Beim Umwandeln werden diese Filme automatisch übersprungen („Ton schon neu“), nur der Knopf „trotzdem“ oder die eigene Auswahl per Rechtsklick/„In Datei“ rechnet sie neu.

- **Fehlende Filme sofort aktuell:** Ein fertig umgewandelter Film wird gleich in die Ordner-Liste eingetragen und mit „Fehlende Filme“ abgeglichen, ohne neu einzulesen. Der Knopf „Fehlende Filme“ zeigt die Liste sofort, das Neu-Einlesen läuft danach im Hintergrund.

- **Kein Flackern mehr:** Beim Anklicken wird die Liste (auch bei Extern) und die Analyse-Box nicht mehr komplett neu gezeichnet, sondern nur das, was sich wirklich ändert. Markierte Filme (Strg/Shift-Klick) sehen jetzt aus wie die ausgewählte Zeile (blau).

- **Schärfe + Ton neu rechnen (Echo Show):** Neue Datei „… (Schärfe + Ton)“ aus einem fertigen Film, das Original bleibt. Bild und Ton haben getrennte Haken, jeweils „KI entscheidet“ oder eigene Auswahl. Die KI schärft höchstens Leicht bis Mittel, die Stimmen stehen im Vordergrund. Ergebnis immer H.265 Main 8 Bit mit AAC Stereo 48 kHz, die fertige Datei wird noch einmal geprüft. Aufruf: Knopf „In Datei“ im Player, Rechtsklick in der Liste oder der Haken „+ Schärfe & Ton“ neben „Automatisch“.

- **Warteschlange markieren und weiterleiten:** Strg+Klick, Shift+Klick und Strg+A markieren Filme (rot). Rechtsklick öffnet ein Menü: Weiterleiten an Extern (bzw. Intern), Reihenfolge ändern, Ordner zeigen, Aus Liste entfernen. Weitergeleitete Filme verschwinden aus der Liste und ein Hinweis zeigt, wohin sie gegangen sind. Die Häkchen „mit umwandeln“ bleiben unberührt.
- **Fehlende Filme (Karte):** zeigt nur Filme, die von „fehlt“ auf „wieder da“ gewechselt sind (bis 20, die ersten 5 offen). Klick auf einen Film öffnet ein Info-Fenster.
- **Zähler Intern** steht jetzt links, über „Fehlende Filme“.

- **Neues Einstellungsfenster:** Links Suche und Liste (Programm, Info-Anzeigen, System), in der Mitte die Einstellung, rechts eine Vorschau der Seitenleiste für Monitor 1 und 2.
- **Info-Anzeigen:** Netzwerk, Zähler und Fehlende Filme lassen sich je Monitor ein- oder ausschalten. Jeder Monitor zeigt die Werte seines eigenen Rechners. Neu: Zähler auch für Intern, Karte „Fehlende Filme“ (links, ausklappbar, standardmäßig aus).
- **System:** „Temporäre Dateien“ zeigt alte Arbeitsordner, Update-Downloads und Zwischenspeicher und leert sie (Filme, Listen, Protokolle bleiben). „Auf Standard“ setzt die Einstellungen zurück, Listen, Zähler und Zugang bleiben.

- Monitor 2 schließen (X) schließt nur dieses Fenster – das Programm läuft auf Monitor 1 weiter. Schließt du Monitor 1, geht alles zu.
- **„Liste leeren“ räumt auf:** Fertige Filme gehen aus der Liste. Vorher prüft das Programm kurz, ob die neue Datei da ist (fertig, nicht winzig, gleich lang). Nur dann kommt das alte Original in den Papierkorb (Windows-Papierkorb bzw. Ordner „_Papierkorb“ auf dem NAS). Ohne Fenster, nur ein kurzer Hinweis. Wartende und laufende Filme bleiben samt Original unberührt.
- **Nur der Hauptfilm beim Hineinziehen von Ordnern:** Sample-, Trailer- und Extra-Dateien (auch Ordner wie Sample oder Extras und sehr kleine Beispiele) werden ignoriert. Einzelne Dateien nimmt das Programm immer.
- **Extern im Modus Manuell:** Das Format-Fenster erscheint dort nicht mehr, dein gewähltes Format gilt.
- **Zurück auf den Stand der Version 3.0.40:** Alles, was danach kam (Netz-Warten, neues Netzwerk-Fenster, Einrichtung der NAS-Ordner, Änderungen am Abgleich), ist wieder entfernt. Das Programm ist wie vor diesen Änderungen.
- **„Unterordner mitlesen“ bleibt aus:** Der Schalter im Abgleich steht jetzt von Anfang an auf aus, und der Modus Automatisch schaltet ihn nicht mehr von selbst ein. Wer ihn selbst einschaltet, behält die Einstellung.
- **Netz-Warten wieder abgeschaltet (wie vor der Umstellung):** Das Programm hält Filme bei Netzausfall nicht mehr an und wartet nicht mehr auf „Netz/NAS weg“. Es läuft wieder wie in der Version davor, ein Fehler wird wie früher als Fehler gemeldet. Das Umbenennen mit Wiederholung bleibt.
- **Fehler behoben: Extern-Filme blieben bei „Netz/NAS weg“ hängen, obwohl alles eingebunden war.** Das Programm hat den Ordner auf dem Extern mit falschen Rückstrichen (Windows-Schreibweise) gesucht und ihn deshalb nie gefunden. Jetzt wird er richtig geprüft. Steht doch einmal etwas im Weg, nennt die Statuszeile den genauen Grund, und das Netz-Protokoll enthält den ffmpeg-Text.
- **NAS-Ordner selbst hinzufügen:** Im Fenster „Netzwerk“ gibt es jetzt eine Ordner-Liste statt des Textfelds. Neuen Ordner eintragen, „Hinzufügen“ drücken, „Einbindung einrichten“ – fertig. Bei jedem Ordner steht, ob er auf dem Extern eingebunden ist.
- **Netzwerk liegt jetzt in den Einstellungen** als ein Punkt („Netzwerk“ → „Netzwerk-Einstellungen öffnen“). Im Extern-Fenster gibt es dafür keine zweite Stelle mehr.
- **NAS-Einbindung auf dem Extern zeigt jetzt live, was passiert:** „Schritt 3 von 5“ mit Balken und Meldungen. Das Fenster ist größer, scrollbar und in zwei klare Schritte (Extern-PC, NAS) geteilt. Der NAS-Benutzer ist nicht mehr mit „sshd“ vorbelegt.
- **Ordner werden wirklich eingebunden:** Vorher passierte nichts, wenn keine Ordner-Zuordnung eingetragen war. Jetzt wird die Zuordnung aus dem Fenster zuerst gespeichert, und ohne Eintrag werden FULL HD CINEMA und Serien verwendet.
- **Ein Fenster „Netzwerk“:** Alle Netzwerk-Einstellungen sind jetzt an einer Stelle, sauber in fünf Abschnitte sortiert (Verbindung zum Extern, NAS-Ordner, NAS-Überwachung, Kopieren aufs NAS, Verhalten bei Netzausfall). Neu darin: „Einbindung prüfen“ und „Einbindung einrichten“ für die NAS-Ordner auf dem Extern. Ohne Emojis, im gewohnten Design.
- **Fertiger Film bleibt nicht mehr als „.teil“ liegen:** Ist die fertige Datei beim Umbenennen kurz gesperrt (z. B. durch Emby oder einen NAS-Scan, „WinError 32“), versucht das Programm es bis zu 10 Minuten alle 5 Sekunden erneut.
- **Keine falsche „Grafikkarte“-Meldung mehr** bei Netz- oder Schreibfehlern. Solche Fehler gelten als Netzausfall (warten, neu versuchen).
- **Extern: fehlende NAS-Einbindung** wird beim Warten geprüft – der Film wartet, statt als Fehler in der Liste zu landen.
- **Netzausfall überstehen:** Die Verbindung zum Extern hält jetzt bis zu 10 Minuten Ausfall aus (vorher 1 Minute – dann ging der laufende Film verloren und begann bei 0 %). Beim Warten wird alle 15 Sekunden geprüft, ob das Netz wieder da ist (Intern und Extern). Neuer Notfall-Knopf **„Jetzt weiter versuchen“** im Fortschrittsfenster (nur sichtbar, solange ein Film aufs Netz wartet).
- **Extern zeigt überall Kabel (LAN) statt WLAN:** Im Fortschrittsfenster des Extern-Fensters stand noch „WLAN 85 %“ samt Tipp „Netzwerkkabel nutzen“. Jetzt erscheinen auch dort die LAN-Werte vom Extern selbst.
- **Schimmer am „AI“ oben links nur noch alle 10 Sekunden** (kurz, gleiche Optik) statt dauerhaft – spart Prozessor und Grafik im Leerlauf. Start- und Abschiedsbild unverändert.
- **Leerlauf-Last stark gesenkt (sieht genau gleich aus):** Der Player-Zeitgeber zeichnete die Oberfläche 60-mal pro Sekunde neu, auch wenn nichts lief. Jetzt nur noch beim Abspielen/Spulen (sonst 4-mal pro Sekunde). Der Fehlersuche-Messer läuft nur noch, wenn er geöffnet ist. Messung: Neuberechnungen der Seite im Leerlauf 600 → 0 pro 10 s.
- **Sparsamer im Hintergrund (nichts sieht anders aus):** Anzeigen, die sich nur auffrischen, pausieren, solange das Fenster minimiert oder verdeckt ist (weniger Prozessor/Akku). Die Monitor-Abfrage läuft alle 20 statt alle 5 Sekunden. Fertige Hintergrund-Aufgaben (große Dateilisten vom Einlesen) bleiben nicht mehr unbegrenzt im Speicher.
- **NAS einrichten ohne Tipparbeit:** Knopf „PowerShell öffnen & einrichten“ startet ein PowerShell-Fenster mit allem fertig (Benutzer und NAS-Adresse stehen schon drin) – nur das NAS-Passwort eintippen. Die Einrichtung bleibt dauerhaft, auch nach einem NAS-Neustart (Schlüssel wird auf dem Datenlaufwerk gesichert und beim Start wiederhergestellt).
- Format-Fenster (Extern): Option „Für heute merken“ entfernt – das Fenster kommt jetzt immer (vorher konnte man danach nicht mehr auswählen).
- Extern-Liste im Modus Automatisch zeigt die Qualität jetzt auch rechts oben („verkleinern · ~85 · Sehr gut“) – ohne vorher auf Manuell zu wechseln.
- Qualität in der Liste jetzt farbig mit Wort wie im Abgleich: „87 · Sehr gut → ~79 · Gut“.
- **Automatisch zeigt die Qualität:** in der Liste steht jetzt „Note 87 → ~79“ (Original → nachher). Die Qualität darf höchstens um ca. 8 Punkte fallen (nie unter 72, nie über 85 nötig) – so rutscht sie bei guten Filmen nicht stark ab.
- **Neu: „Meine Einstellungen“** (Statistik-Fenster): zeigt alle Einstellungen des Hauptfensters als Text und kopiert ihn – zum Weitergeben an Claude.
- **Automatisch spart jetzt maximal:** immer H.265, kleinste Datei, die noch Qualität 70 hält (Ziel 72 als Reserve). Auch Filme, die schon laufen (z. B. H.264), werden verkleinert, wenn es mindestens 15 % spart. **Das Format-Fenster kommt auch, wenn der Start vom Hauptfenster aus ausgelöst wird.**
- **Fehler behoben: „Umwandlung konnte nicht starten“** beim neuen Format „Automatisch“ (Grafikkarten-Suche kannte „Automatisch“ nicht).
- **Extern: „Zuletzt erledigt“ behält jetzt die letzten 5 fertigen Filme** (auch nach Neustart, vorher waren sie weg, weil Fertige automatisch aus der Liste genommen werden).
- **Extern: Format-Frage kommt jetzt wirklich vor jedem Start** (auch beim Auto-Nachschub und wenn vorher „wie gewohnt“ stand). Vorgewählt ist immer „Automatisch“. Die Zeile „Format“ in den Extern-Einstellungen ist weg.
- **Extern fragt vor dem Start nach dem Format:** Fenster mit Karten zum Blättern (Automatisch, Echo Show, Alle Geräte, Normal), 60 Sekunden Zeit. Sagst du nichts, startet Extern mit der vorgewählten Karte. „Für heute merken“ und „Nicht starten“ gibt es auch.
- **Neues Format „Automatisch“ (jetzt der Standard für Extern):** Die KI prüft jeden Film einzeln. Läuft er schon auf dem Echo Show, bleibt er wie er ist. Sonst wird nur das Nötige umgewandelt (Bild in 8 Bit, Codec, Ton). Die Qualität bleibt mindestens bei 70, und wenn die Datei dafür viel zu groß würde, wird übersprungen („lohnt sich nicht“).
- **Extern-Liste geht nicht mehr verloren:** Nach einem Neustart oder Neu-Laden kommen die unfertigen Filme von selbst zurück (fertige bleiben draußen). Dann kommt die 60-Sekunden-Frage und danach geht es weiter.
- **„Format“ steht jetzt neben „Umwandlung starten“** (nicht mehr in den Einstellungen) – du wählst es genau beim Starten.
- **Fehlende Filme: keine lange Meldung mehr.** Stattdessen zeigt der Knopf „Fehlende Filme“ einen grünen Zähler („582 wieder da“). Klick öffnet die Liste mit Datum, danach verschwindet der Zähler.
- **Neues Protokoll (Knopf „📋 Protokoll“ im Ordner-Abgleich):** Jeder erfolgreich umgewandelte Film (Datum, Uhrzeit, aus welcher Datei, Größe vorher/nachher, Dauer, Prozessor/Grafikkarte/Extern), jedes Löschen (mit **welchem Knopf** es ausgelöst wurde und wohin die Datei kam) und jedes Wiederherstellen. Mit Reitern, Suche und der Datei `Film-Protokoll.jsonl` im Ordner „protokolle“.
- **Fehlende Filme merkt selbst, wenn ein Film wieder da ist:** Meldung „wieder da“, im Reiter „Wieder da“ mit Datum, Uhrzeit, Dateiname und Größe (automatisch erkannt oder von dir abgehakt). Filme, die noch da sind, tauchen gar nicht erst in der Liste auf.
- **Fehlende Filme: Klick auf den Namen kopiert den Filmtitel** (ohne Jahr/Technik-Angaben), zum schnellen Suchen. „Liste kopieren“ gibt jetzt auch nur die Titel.
- **Fehlende Filme sucht nur noch in Ordner B** (Ordner A wird nur gebraucht, um zu sehen, ob ein Film dort noch liegt).
- **Fehlende Filme liest die Ordner jetzt vorher neu ein** (wie „Neu abgleichen“), damit die Liste wirklich stimmt.
- **Fehlende Filme: nur noch das Poster.** Je Film ein Eintrag (Name + Jahr), Logo/Fanart/Info/Untertitel zählen nicht mehr; ein Film gilt als da, wenn er in A oder B liegt.
- Schutz beim Löschen: „Markierte löschen“ löscht nur noch Filme, zu denen es eine umgewandelte Kopie gibt. Filme ohne Kopie werden nie mitgelöscht – das Programm zeigt sie in einer Warnung und fragt nur nach den sicheren.
- Fehlende Filme: neuer Knopf „🔎 Fehlende Filme“ im Abgleich. Das Programm sucht übrig gebliebene Bilder/Infos/Untertitel ohne Film und zeigt die fehlenden Filme mit Cover. Mit Haken markierst du „wieder da“; taucht ein Film wieder im Ordner auf, wird er von selbst abgehakt. Liste kopieren und Suche inklusive.
- Wiederherstellen: neuer Knopf „↩ Wiederherstellen“ im Abgleich. Er findet alles, was das Programm gelöscht hat (Ordner „_Papierkorb“ und Windows-Papierkorb) und holt es mit einem Klick an den alten Platz zurück.
- Sicherer Löschen: Auf dem NAS (Netzlaufwerk) gibt es keinen Windows-Papierkorb – dort wird nie mehr endgültig gelöscht, sondern in den Ordner „_Papierkorb“ verschoben.
- Ton: neue Auswahl „Kanäle“ (Stereo / Wie Original). Mit „Stereo (2 Kanäle)“ (Standard) wird 5.1-Ton gleich beim Umwandeln zu 2 Kanälen – ein Durchgang, kein zweiter Lauf. Gilt für Auto und Manuell.
- Netzausfall (Router/NAS weg): Umwandlung wird angehalten und wartet, bis die Verbindung wieder da ist, dann geht es weiter. Bricht FFmpeg trotzdem ab, startet der Film nach der Rückkehr des Netzes von selbst neu – ohne Fehler, ohne Grenze. Protokoll: Netz-Protokoll.txt.
- Fehler behoben: HDR-Filme brachen beim Umwandeln in normales Bild ab („no path between colorspaces“), wenn der Datei Farbangaben fehlten. Der Farbraum wird jetzt fest angegeben.
- Extern: Fortschrittsfenster zeigt jetzt das Kabel-Netz (LAN) des Extern-PCs statt WLAN; Knopf zum Wieder-Öffnen im KI-Monitor von Extern.
- Doppelt-/Fehler-/Unsicher-Fenster sind jetzt groß und mit der Ecke unten rechts selbst größer/kleiner ziehbar (Größe wird gemerkt).
- Design: Auswahl-Punkte in der Design-Farbe.
- Doppelte bereinigen: Im Fenster „Doppelt vorhanden“ ist je Film schon die größte Datei zum Behalten gewählt, alle anderen Kopien sind markiert. Ein Klick auf „Bereinigen“ + Bestätigen löscht sie (im geschützten Ordner landen sie im „_Papierkorb“, mit Rückgängig).
- Design: neue Knöpfe und Fenster (Doppelte, Fehler-Liste, Rückfrage) nutzen nur noch die Linien-Symbole des Programms.
- Format-Scan: Knopf „🔍 Doppelte“ prüft auch fertige Filme und zeigt, welche mehrfach vorhanden sind (mit 📂 zum Ordner, nichts wird gelöscht).
- Strenger: Filme, die es vielleicht schon gibt (gleicher Name, Länge passt nicht genau), kommen nie mehr einfach in die Liste – das Programm fragt. Ohne Antwort in 60 s werden sie übersprungen und als „keine Nutzer-Anweisung“ markiert.
- Vergleich nur noch über den Filmnamen: Technik wie 804p, HEVC, German, BluRay und die Gruppe zählen nicht mehr; ä/ae usw. gelten als gleich.
- Echo Show: Profil und Level werden jetzt geprüft. H.265 über Level 4.1 (bzw. H.264 über 4.2) oder ungewöhnliches Profil wird in 8 Bit Main/Level 4.1 umgewandelt statt 1:1 durchgereicht. Ältere Scan-Ergebnisse werden dafür einmal neu gelesen.
- Fehler-Protokoll: jeder Fehler wird automatisch in „Fehler-Protokoll.txt“ geschrieben (Knopf „📄 Protokoll“).
- Filme mit Fehler kann man aus der Liste nehmen; bei Extern-Auto passiert das von selbst. Sie zählen beim Auto-Nachschub nicht mit und werden nicht wieder geholt. Knopf „✕ Fehler N“ (Zähler-Karte + Warteschlange) zeigt sie mit „Nochmal“/„Entfernen“.
- Fehler in der Liste kann man anklicken: zeigt den Grund + „Nochmal versuchen“.
- Format-Scan erkennt schon umgewandelte Filme sicherer: eigene Ergebnisse (…-Butchies-Groove) werden nie erneut umgewandelt, das Programm merkt sich zu jedem Ergebnis die Quelle, Längen-Toleranz größer.
- Player: Der Abspiel-Knopf springt nicht mehr hin und her (auch Pause-Knopf und Statuszeile im Fortschrittsfenster).
- Stopp (Studio, Warteschlange, Extern): 1 Klick = der laufende Film wird noch fertig, danach startet nichts mehr · Doppelklick = sofort stoppen.
- Extern (Monitor 2): Name und Verbindung stehen jetzt oben in der Kopfleiste neben der Version – mehr Platz darunter.
- Die Version heißt jetzt 1.0 – auch alle späteren Updates heißen 1.0.
- Abschluss-Prüfung in zwei Durchgängen (Code und Sicherheit, dann alles durchgeklickt) – keine offenen Fehler.
- Helle Designs: Hintergrund weiß, Farbe nur bei Knöpfen und Akzenten.
- Sicherer: Updates nur von der eigenen GitHub-Seite; Extern-Name/Adresse werden geprüft; Protokoll zeigt Sonderzeichen gefahrlos.
- Neu: PDF-Anleitung (Kurz- und Komplett-Anleitung).

**Neu in 2.17.17**
- Format heißt jetzt „Normal“ und steht beim Start auf dem Haupt-PC immer auf „Normal“.

**Neu in 2.17.16**
- Extern-Liste blinkt nicht mehr alle 2 Sekunden – nur der Fortschrittsbalken bewegt sich.

**Neu in 2.17.15**
- Start-Animation zeigt sofort dein Design – vorher blitzte ca. 1 Sekunde das alte Standard-Design (Neon Lila) auf.

**Neu in 2.17.14**
- Extern Auto: Übersprungene Filme („schon umgewandelt“) und fertige Filme verschwinden von selbst aus der Liste und werden gemerkt – sie kommen beim Nachschub nicht wieder rein und stauen die Liste nicht mehr.

**Neu in 2.17.13**
- Auto-Nachschub wirkt jetzt richtig: In der Extern-Liste warten nie mehr als die eingestellte Anzahl Filme. Zu viele werden aus der Liste genommen (bleiben im Format-Scan) und kommen nach und nach wieder, sobald der Extern frei ist. Es werden auch nur so viele gestartet.

**Neu in 2.17.12**
- Extern-Fenster: Die Liste zeigt jetzt immer den echten Stand vom Extern („läuft 93 %“ statt „wartet“, oben „Gerade“ mit dem laufenden Film). Dadurch erkennt auch der Auto-Nachschub richtig, dass der Extern gerade arbeitet.

**Neu in 2.17.11**
- Format-Scan: „N → Intern/Extern“ nimmt ohne Markierung genau die ersten N offenen Filme in der Reihenfolge der Liste – nie mehr alle.
- Format-Scan-Leiste kompakt in einer Zeile (kürzere Texte: „Scannen“, „Echo Show“, „20 → Intern“).

**Neu in 2.17.10**
- Extern-Fenster: Auto/Manuell-Schalter oben hat jetzt dieselbe Höhe wie die anderen Knöpfe.

**Neu in 2.17.9**
- Extern-Fenster: Auto-Nachschub-Kasten unten hat jetzt dieselbe Größe wie die Knöpfe daneben.
- Aufgeräumt: Auf GitHub bleibt nur noch die neueste Version, alte Releases werden beim Bauen gelöscht (vom Nutzer gewünscht).

**Neu in 2.17.8**
- Extern-Fenster: Auto/Manuell ist gleich beim Start richtig markiert. Während der Extern arbeitet, ist der andere Modus gesperrt – wieder frei, sobald er fertig ist.
- Extern-Fenster: „Extern starten“, Pause, Stopp und Auto-Nachschub stehen jetzt unten in der Warteschlange (wie im Studio).

**Neu in 2.17.7**
- Extern-Fenster: Zähler (Filme, Gespart, Laufzeit) bleiben nach Neustart erhalten, neuer Knopf „Zurücksetzen“. Laufzeit zählt nur, solange der Extern wirklich umwandelt.

**Neu in 2.17.6**
- Extern-Fenster: Warteschlange wird nicht mehr alle paar Sekunden komplett neu gezeichnet (kein Flackern/Springen mehr), nur geänderte Zeilen werden aktualisiert.
- Extern-Fenster: eigener KI-Monitor rechts unter „Extern“ (Fortschritt, fps/Tempo, Bitrate, Restzeit, was gerade läuft).

**Neu in 2.17.5**
- Format-Scan: Ohne Markierung kommen nur noch so viele Filme in die Warteschlange, wie bei „Nächste [N]“ steht (Knopf heißt „Nächste N → Intern/Extern“) – nicht mehr alle.
- Format-Scan: Filme, die schon in neuer Fassung da sind, werden nie mehr eingereiht (auch nicht beim Markieren).

**Neu in 2.17.4**
- Extern hat jetzt ein eigenes Format (Auswahl direkt im Extern-Fenster) – unabhängig von Monitor 1.

**Neu in 2.17.3**
- Helle Designs jetzt alle zweifarbig wie Hell Blau: Weiß + eine Farbe (Lila-Weiß, Orange-Weiß, Grün-Weiß, Gold-Weiß, Grau-Weiß).

**Neu in 2.17.2**
- Blau steht in beiden Reihen vorne: Ozean bei den dunklen, Hell Blau (Original) bei den hellen.

**Neu in 2.17.1**
- Helle Designs stehen wieder in derselben Reihenfolge wie die dunklen (Hell Lila unter Neon Lila, Hell Blau unter Ozean …).

**Neu in 2.17.0**
- Design-Auswahl aufgeräumt: zwei Reihen „Dunkel“ und „Hell“ mit je 6 Designs.
- Neue helle Designs: Hell Sunset, Hell Smaragd, Hell Gold, Hell Grau. „Hell“ heißt jetzt „Hell Lila“.
- „Hell Blau“ ist das neue Original (Standard für neue Installationen).

**Neu in 2.16.7**
- Format-Scan: „Nächste [20] markieren“, „markierte → Intern“ und „markierte → Extern“ stehen jetzt oben neben „Format scannen“.
- Text „Nächste [20] für Extern markieren“ heißt jetzt nur noch „Nächste [20] markieren“.

**Neu in 2.16.6**
- Experimentelle Erweiterung: Häkchen stehen wieder sauber neben ihrem Text.

**Neu in 2.16.5**
- Fortschrittsfenster: Symbol zwischen „Grafikkarte ·“ und „wandelt um“ wird wieder angezeigt (war riesig und unsichtbar).
- Extern-Fenster: Knopf ⤢ (großer Fortschritt) im KI-Monitor erscheint jetzt auch, wenn Extern-Filme laufen.

**Neu in 2.16.4**
- Hinweis in der Liste bei HDR-/Dolby-Vision-Filmen: „HDR · wird komplett umgerechnet, dauert länger“.

**Neu in 2.16.3**
- Stapel über die SSD, „Intern wartet“ und Kopier-Bremse stecken jetzt unter „Experimentelle Erweiterung“ (Kasten Extern-Hardware) und sind standardmäßig AUS – der Extern arbeitet normal direkt mit dem NAS.

**Neu in 2.16.2**
- Zum Ausprobieren im Kasten „Extern-Hardware“: Stapel über die SSD an/aus, Intern wartet beim ersten Stapel an/aus, Kopier-Bremse 50/100/250/500/ohne.

**Neu in 2.16.1**
- Kopier-Bremse für den Extern (Holen und Zurückkopieren), Standard 100 Mbit/s – einstellbar im Kasten „Extern-Hardware“ (50 / 100 / 250 / 500 / ohne).

**Neu in 2.16.0**
- Kopfleiste in einer Zeile (Fenster-Knöpfe mit drin). Im Design-Fenster wählbar: A (Standard), B nur Symbole, C mit Menü, D mit Fortschrittsbalken, oder wie früher.
- Fenster „Extern holt Filme auf seine SSD“ / „Extern kopiert fertige Filme aufs NAS“ mit Balken, GB und MB/s.
- Beim ersten Stapel wartet Intern, bis der Extern seine Filme geholt hat (NAS ganz frei).
- Extern-Fenster: Netzwerk-Karte zeigt jetzt das Kabel (LAN) vom Extern + Grafik/Prozessor/Temperatur statt dem WLAN dieses PCs.

**Neu in 2.15.1**
- Extern arbeitet im Stapel: holt bis zu 10 Filme auf seine SSD, wandelt alle um (Ergebnis bleibt erst auf der SSD), kopiert dann alle fertigen Filme zurück aufs NAS, löscht seine Kopien und holt den nächsten Stapel. Während er umwandelt, wird das NAS gar nicht belastet.

**Neu in 2.15.0**
- Extern holt bis zu 10 wartende Filme vorab auf seine eigene SSD (immer einer nach dem anderen, mit niedriger Priorität) und wandelt dann von dort um – das NAS muss nicht mehr zwei Filme gleichzeitig liefern. Nach dem Umwandeln wird die Kopie gelöscht, 25 GB bleiben immer frei.

**Neu in 2.14.9**
- Extern richtet sich selbst ein: Fenster „Extern einrichten“ fragt nur nach Passwort vom Extern und NAS-Anmeldung (wird nicht gespeichert) – das Programm installiert Treiber, bindet das NAS fest ein und prüft alles.
- Extern darf nur noch in \\MYCLOUDEX2ULTRA\Public\FULL HD CINEMA (Zuordnung wird einmalig automatisch umgestellt, /mnt/cinema).

**Neu in 2.14.8**
- NAS-Anleitung kann gefahrlos wiederholt werden: alte fstab-Einträge werden vorher entfernt, „Device or resource busy“ kommt nicht mehr.

**Neu in 2.14.7**
- NAS-Prüfung am Extern: weckt die feste Einbindung erst auf und prüft bis zu 3-mal – kein falsches „nicht eingebunden“ mehr direkt nach einem Neustart.

**Neu in 2.14.6**
- Extern-Grafik-Fehler („No VA display“): Anleitungsfenster mit allen Befehlen und Anmeldungen – öffnet sich von selbst und per Knopf direkt am Fehler.

**Neu in 2.14.5**
- NAS-Anleitung: fstab-Zeile nutzt jetzt den Benutzernamen (uid=/gid=) statt $(id …) – vorher „parse error“, NAS war nicht dauerhaft eingebunden.

**Neu in 2.14.4**
- NAS-Anleitungsfenster: sagt jetzt genau, welches Programm (Windows-PowerShell, Schritt 0 verbindet per ssh mit dem Extern) und welche Anmeldung bei welchem Schritt nötig ist (Passwort vom Extern bzw. deine NAS-Anmeldung).

**Neu in 2.14.3**
- **Selbstcheck vor dem Start auf Extern:** Ist das NAS auf dem Extern nicht eingebunden, startet nichts und es öffnet sich ein Fenster mit genauer Anleitung und fertigen Befehlen zum Kopieren, die das NAS **dauerhaft** einbinden (bleibt nach jedem Neustart). Mit „Erneut prüfen“ siehst du sofort, ob es geklappt hat.

**Neu in 2.14.2**
- Fehler behoben: Ordner A und B werden wieder zuverlässig gemerkt und beim nächsten Start geladen. Jede Seite merkt sich ihren zuletzt erfolgreich eingelesenen Ordner einzeln.

**Neu in 2.14.1**
- **Extern nutzt die Vega-Grafik auch bei „wie gewohnt“:** Was du im Kasten „Extern-Hardware“ ankreuzt, wird benutzt. Nur Grafik → alle Filme über die Vega (VAAPI, deutlich schneller), nur Prozessor → x265, beides → die KI wählt pro Film. Die Bitrate kommt aus deinem Autopilot (Zielgröße).

**Neu in 2.14.0**
- **Extern wandelt jetzt auch bei Format „wie gewohnt“ um** (vorher nur mit Echo Show / Alle Geräte). Dabei nutzt Extern seine eigene Hardware: x265 auf dem Prozessor des Extern, Zielgröße/Qualität wie im Autopilot eingestellt, Mindest-Qualität wird beachtet. Die Meldung „Der Extern arbeitet nur mit einem Format“ gibt es nicht mehr.

**Neu in 2.13.7**
- Versions-Leiste im Extern-Fenster kurz: nur noch z. B. „Extern: butchies-ki · Radeon Vega · 16 Kerne“ statt des langen Gerätenamens.

**Neu in 2.13.6**
- **Unter Mindest-Qualität:** Filme, deren Note unter deiner eingestellten Mindest-Qualität liegt, zeigen schon in der Liste „wird übersprungen (unter 80)“ – sie werden automatisch nicht umgewandelt. Mit „trotzdem umwandeln“ kannst du einzelne Filme von Hand doch umwandeln lassen („rückgängig“ macht das wieder weg).

**Neu in 2.13.5**
- Fehler behoben: Beim Knopf „2 Monitore“ wurden immer mehr Bildschirm-Symbole angezeigt. Jetzt steht dort fest ein Symbol.

**Neu in 2.13.4**
- Versions-Leiste oben wird nicht mehr abgeschnitten; im Extern-Fenster zeigt sie die Extern-Hardware statt der von Intern.
- **Extern nutzt seine eigene Hardware:** In „Extern · Manuell“ sind die Hardware-Zeilen von Intern (Prozessor & Grafikkarten, Codec & Encoder, Auslastung) ausgeblendet. Stattdessen steht oben der Kasten „Extern-Hardware“ mit den Rechnern des Extern (Prozessor, Vega-Grafik/VAAPI) und dem Knopf „Hardware testen“, der den Extern neu prüft.

**Neu in 2.13.3**
- Fehler behoben: Extern-Filme lagen teils noch im Hauptfenster und tauchten deshalb nur in „Auto“ auf, nicht in „Manuell“. Jetzt gibt das Hauptfenster alle wartenden Extern-Filme automatisch an das Extern-Fenster ab – sie stehen dann in beiden Ansichten (Auto und Manuell) in derselben Liste.

**Neu in 2.13.2**
- **Professionelle Symbole:** Alle bunten Emoji-Symbole im Programm sind durch schlichte, einfarbige Linien-Symbole ersetzt (Ordner, Papierkorb, Einstellungen, Monitor, Film, Suche …). Sie nehmen die Schriftfarbe des Designs an.

**Neu in 2.13.1**
- Symbole aus den neuen Knöpfen entfernt (Auto/Manuell, Intern/Extern, Markieren) – schlichter Text.
- Fehler behoben: Filme, die du im Ordner-Abgleich/Format-Scan „→ Extern“ schickst, landen jetzt in der Extern-Liste auf Monitor 2 und bleiben in deinem gewählten Modus. Im Modus „✋ Manuell“ startet der Auto-Nachschub nie etwas von selbst.

**Neu in 2.13.0**
- **Ordner-Abgleich:** Alles zum Markieren steckt jetzt in „☑ Markieren ▾“ (Alle, Keine, Nächste [Zahl], KI-Originale). Rechts nur noch 🗑, „🖥 → Intern“, „🖧 → Extern“.
- **Platz-Bilanz und Format-Scan** stehen nebeneinander statt untereinander.
- **Kopfzeile:** „🖥 Intern 3/320 · 41 %“ und „🖧 Extern 2/20 · 12 %“ auf beiden Monitoren, Klick springt zur Liste.
- **Auto-Nachschub** als großer Schalter oben neben „Extern starten“.
- **Getrennte Fertig-Meldungen** für Intern und Extern (auch aufs Handy, wenn eingeschaltet).
- **Extern-Liste übersteht einen Neustart:** Nach dem Start fragt Extern „Weitermachen?“.
- **Format-Scan** prüft Ordner B jede Stunde selbst nach (nur neue Dateien werden gelesen).
- **Extern versucht es bei Fehlern ein zweites Mal** nach 60 Sekunden (z. B. wenn das NAS kurz weg war).
- **Neue Optionen in Einstellungen → Ansicht:** „Autopilot kompakt“ und „Ordner-Abgleich kompakt“ zum Ein- und Ausschalten.

**Neu in 2.12.2**
- Einstellungen → Updates: Der Knopf „Jetzt aktualisieren“ steht jetzt fest rechts neben „Nach Updates suchen“ und wandert nicht mehr.

**Neu in 2.12.1**
- **Auto-Nachschub für Extern** (Extern → 🤖 Auto, Haken setzen): Extern holt sich selbst je 5 (einstellbar) offene Filme aus dem Format-Scan (Ordner B), startet sie und holt danach die nächsten. Bereits eingereihte Filme nimmt er nie.
- **Einmalige Anleitung** nach der Installation/dem Update: erklärt Intern, Extern, Verteilen, Sperre und Auto-Nachschub.

**Neu in 2.12.0**
- **Mini-PC heißt jetzt „Extern“, Monitor 1 heißt „Intern“.**
- **Extern hat zwei Unterseiten:** „✋ Manuell“ ist eine Kopie des Studios (Autopilot, Dateien & Ordner, eigene Liste, KI-Analyse, KI-Monitor, Netzwerk) nur für den externen Rechner. „🤖 Auto“ ist die bisherige Übersicht.
- **Ordner-Abgleich und Format-Scan:** Knöpfe „🖥 → Intern“ und „🖧 → Extern“. Neu: „🖧 Nächste [Zahl] für Extern markieren“. Filme, die schon in einer Liste stehen, sind gesperrt und zeigen ein Schild (schon in Intern-/Extern-Liste); „Alle markieren“ überspringt sie, nichts landet doppelt.

- **Zwei getrennte Warteschlangen:** Das Studio (Monitor 1) zeigt nur noch die Filme für den Haupt-PC, die Mini-PC-Seite nur die Filme für die KI-Maschine.
- **Beide laufen unabhängig:** Du kannst im Studio starten, während der Mini-PC arbeitet, und umgekehrt – keiner wartet auf den anderen. Stopp und Pause im Studio betreffen nur den Haupt-PC, auf der Mini-PC-Seite nur den Mini-PC.
- Es wird nichts mehr automatisch umverteilt: Wo du einen Film hineinlegst, da bleibt er.

**Neu in 2.11.29**
- Format-Scan sucht nur noch in **Ordner B** (vorher A + B).

**Neu in 2.11.28**
- **Updater wieder wie vorher (komplettes Setup):** Das kleine Update aus 2.11.24 ist entfernt, weil das Programm danach nicht mehr lief. Jedes Update installiert wieder das vollständige Programm.

**Neu in 2.11.27**
- **Hineinlegen startet nicht mehr von selbst:** Format-Scan und Ordner-Abgleich legen Filme nur in die Warteschlange. Gestartet wird erst, wenn du auf Start drückst.
- **Neuer Knopf „🖧 → Mini-PC“** im Format-Scan und „🖧 Markierte in Mini-PC-Warteschlange“ im Ordner-Abgleich: Damit legst du Filme gezielt in die Warteschlange der KI-Maschine. Von Hand zugeordnete Filme schiebt die KI-Aufsicht nicht mehr um.

**Neu in 2.11.26**
- **Eine Warteliste, ein Auftrag:** Beim Klick auf „Alle … umwandeln“ werden zuerst alle Filme eingelesen (geht jetzt in Sekunden, weil der Format-Scan schon alles kennt), dann startet EIN Auftrag für Haupt-PC und Mini-PC zusammen. Vorher startete nur der erste Schwung, und die übrigen warteten auf „die laufende Liste“.

**Neu in 2.11.25**
- **Fehler behoben: Mini-PC und Haupt-PC arbeiten jetzt wirklich gleichzeitig.** Bei der Format-Umwandlung waren die Filme für Mini-PC und Grafikkarte als „erst nach allen anderen“ markiert und warteten, bis der Haupt-PC mit allem fertig war. Jetzt starten alle Arbeiter sofort.

**Neu in 2.11.24**
- **Kleines Update statt großem Setup:** Das Programm lädt nur noch sich selbst (ohne FFmpeg, ohne Installer), schließt sich, spielt das Update ein und startet von selbst neu. Das Setup wird nur noch bei der ersten Installation oder bei großen Umbauten gebraucht.
- Hinweis: Das *erste* Update auf diese Version läuft noch über das normale Setup, ab dann ist es klein.

**Neu in 2.11.23**
- **Update wie bei anderen Programmen:** Das Setup läuft jetzt völlig unsichtbar (kein Installationsfenster mehr), das Programm schließt sich kurz und startet von selbst wieder. Der Hinweis vorher dauert nur noch 10 Sekunden.

**Neu in 2.11.22**
- **Auch alte Scan-Ergebnisse werden übernommen:** Alles, was der Format-Scan schon kennt (auch von vor dem Update), wird beim Umwandeln direkt genommen – kein Film wird nochmal vom NAS gelesen.

**Neu in 2.11.21**
- **Keine doppelte Prüfung:** Was der Format-Scan im Ordner-Abgleich schon gelesen hat, wird beim Umwandeln übernommen – die Filme werden nicht noch einmal geprüft. Hinweis: Filme, die der Scan schon vor diesem Update kannte, werden einmal noch gelesen; danach nie wieder.

**Neu in 2.11.20**
- **Kein Prüflauf mehr bei vielen Filmen:** Der Defekt-Check (Probe-Dekodieren am Ende jeder Datei) entfällt, es wird nur noch kurz das Format gelesen – doppelt so viele gleichzeitig. Die Umwandlung startet praktisch sofort.

**Neu in 2.11.19**
- **Umwandlung startet sofort:** Bei vielen Filmen wartet das Programm nicht mehr, bis alle geprüft sind (das dauerte bei 1534 Filmen auf dem NAS ewig). Sobald der erste Film geprüft ist, geht es los; die restlichen kommen nach und nach dazu.

**Neu in 2.11.18**
- Fehler behoben: „Nichts zu tun – keine ausgewählte Datei offen“ beim Klick auf „Alle … offenen umwandeln“ im Ordner-Abgleich auf Monitor 2. Ursache: Der Abgleich hat versucht, im eigenen Fenster zu starten. Jetzt gehen die Filme mit einem Klick ans Studio, werden dort geprüft, verteilt (Haupt-PC/Mini-PC) und gestartet.
- Außerdem: Filme, die von einem abgebrochenen Lauf (z. B. Mini-PC) noch als „wartet auf Start/läuft“ hingen, werden beim Start wieder freigegeben. Falls wirklich nichts zu tun ist, steht jetzt der Grund dabei (schon fertig / defekt).

**Neu in 2.11.17**
- Mini-PC-Fenster zeichnet nur noch neu, was sich wirklich ändert – kein ständiges Flackern/Aktualisieren mehr.

**Neu in 2.11.16**
- **Alles automatisch, ein Klick:** Die Knöpfe „Wartende hierher holen“ und „Alle zurück zum Haupt-PC“ sind weg. Die KI-Aufsicht verteilt alle wartenden Filme von selbst (jeder 2. auf den anderen PC), holt sie zurück, wenn der Mini-PC ausfällt, und gleicht aus. Du musst nur noch die Umwandlung starten.

**Neu in 2.11.15**
- **KI-Aufsicht:** Eine KI wacht alle 5 Sekunden über die Verteilung. Fällt der Mini-PC aus, gehen seine wartenden Filme zurück zum Haupt-PC. Ist ein PC unausgeglichen, gleicht sie aus. Der Stand steht unter den Knöpfen im Mini-PC-Fenster.

**Neu in 2.11.14**
- **Verteilung: jeder 2. Film geht auf den anderen PC** (1. Haupt-PC, 2. Mini-PC, 3. Haupt-PC …) – automatisch beim Einlesen und mit dem Knopf „🤖 Abwechselnd verteilen“.

**Neu in 2.11.13**
- Knopf **„🤖 KI verteilen“** (statt „Wartende hierher holen“): Die KI verteilt alle wartenden Filme auf Haupt-PC und Mini-PC, nicht mehr alle auf den Mini-PC.

**Neu in 2.11.12**
- **KI-Zuordnung sofort:** Neue Filme verteilt die KI automatisch auf Haupt-PC und Mini-PC (je nach Länge und Geschwindigkeit der Rechner), nicht mehr alle auf den Mini-PC. Mit dem Knopf „Alle zurück zum Haupt-PC“ kannst du es jederzeit ändern.

**Neu in 2.11.11**
- **Nichts mehr automatisch auf den Mini-PC:** Eingelesene Filme werden nicht mehr von selbst dem Mini-PC zugeordnet. Sie gehen nur dorthin, wenn du es selbst auslöst („Wartende hierher holen“ oder die Wahl „dieser PC + Mini-PC“ beim Format-Scan).

**Neu in 2.11.10**
- NAS: Beim Mauszeiger auf „Wärme CPU“ siehst du alle Messpunkte des NAS mit Namen (so erkennst du, welcher Fühler den höchsten Wert liefert).

**Neu in 2.11.9**
- **Mini-PC-Seite im Aufbau vom Studio:** links die Einstellungen (Wer arbeitet mit, Format von Monitor 1, Ordner-Zuordnung, Zugang), in der Mitte die Warteschlange mit allen Infos, rechts kleine Info-Tafeln (Mini-PC, NAS, Netzwerk, Heute). Der Name des Mini-PCs steht oben statt der Nummer.
- **Umschalter oben** auf Monitor 2: „Ordner-Abgleich“ und „Mini-PC“ – jeder Knopf zeigt nur das, was drauf steht, der aktive ist hervorgehoben.
- **„Wer arbeitet mit?“ wie im Studio:** Haken für Prozessor und Grafikkarte plus „Verteilung“ (KI / so schnell wie möglich / beste Qualität). Beide Haken + KI = die KI wählt pro Film.
- NAS-Karte: Antwortzeit (jetzt, Durchschnitt, höchste) und Aussetzer.
- **NAS selbst anzeigen (einmal einrichten):** Prozessor-Auslastung, RAM, Wärme von Prozessor und Platten. Anleitung mit fertigem Befehl steht in der NAS-Karte (SSH am NAS einschalten, Schlüssel eintragen – dein Passwort sieht das Programm nie).
- **Mini-PC-Liste wie im Studio:** gleiche Zeilen mit Format, Größe vorher/nachher, Ersparnis in %, Arbeiter (Grafikkarte/Prozessor), Fortschritt und geschätzter Zeit.
- **🤖 Automatisch** (neuer Standard beim Mini-PC): Die KI wählt pro Film Grafikkarte oder Prozessor (wenig Bitrate → Prozessor, „nur Ton“ immer Prozessor). Die zwei Knöpfe bleiben zum Festlegen.

**Neu in 2.11.8**
- **Ausgabeordner leer lassen = neben dem Original:** Der umgewandelte Film landet im gleichen Ordner wie das Original, deine Ordnerstruktur auf dem NAS bleibt erhalten (auch beim Mini-PC). Das Original wird nie überschrieben.

**Neu in 2.11.7**
- Mini-PC-Fenster: **Netzwerk-Diagramm** (Lesen vom NAS blau, Schreiben ins NAS pink, Spitze, Gesamt heute) und **NAS-Karte** (erreichbar, Freigabe, Gesamt/Belegt/Frei mit Balken, Antwortzeit) – die Werte holt der Mini-PC selbst vom eingebundenen NAS.

**Neu in 2.11.6**
- **Alles automatisch:** Mini-PC (`butchies-ki`, Benutzer `butchies`) ist fest eingetragen und wird beim Start selbst verbunden. Die Ordner-Zuordnung liest die KI aus dem, was auf dem Mini-PC eingebunden ist. Name und IP des NAS werden gleich behandelt.
- **KI verteilt immer:** Sobald der Mini-PC verbunden ist, teilt die KI jede Umwandlung selbst auf beide PCs auf – ohne Haken, egal von wo gestartet.
- Das Mini-PC-Fenster zeigt jetzt die Filme, die ihm das Hauptfenster zugeteilt hat (Fortschritt live). Pause/Stopp/Start dort wirken auf diese Filme. In der Liste steht an Mini-PC-Filmen „🖧 Mini-PC“.
- Fehler behoben: Der Mini-PC-Schalter im Monitor-2-Fenster hat vorher nichts bewirkt.

**Neu in 2.11.5**
- Der NAS-Befehl nutzt die IP-Adresse des NAS statt des Windows-Namens (Linux kennt den Namen oft nicht – „No route to host“).
- Klarere Anleitung: Die Befehle für den Mini-PC (Schlüssel, NAS einbinden) zeigen jetzt vorher, wie man sich in der PowerShell mit dem Mini-PC verbindet (`ssh benutzer@name`), und warnen davor, sie auf dem NAS einzugeben.

**Neu in 2.11.4**
- **❔ Anleitung** im Mini-PC-Fenster: erklärt in einfachen Worten, was der Mini-PC macht, wie man ihn einrichtet und was die Anzeigen bedeuten.
- Die KI-Prüfung erkennt die NAS-Freigabe aus deinen geöffneten Ordnern (z. B. \\\\NAS\\Public), trägt die Zuordnung selbst ein und zeigt den Befehl zum Einbinden auf dem Mini-PC zum Kopieren.

**Neu in 2.11.3**
- **Mini-PC-Fenster auf Monitor 2:** Der Schalter „🖧 Mini-PC“ öffnet wie bei „2 Monitore“ ein eigenes Fenster auf dem anderen Bildschirm (mit Flug-Animation). Der Ordner-Abgleich bleibt auf Monitor 1.
- Im Mini-PC-Fenster: eigene Warteschlange (Dateien/Ordner hineinziehen), Gerade, Zuletzt erledigt, Auslastung mit Verlauf, Heute, KI-Studio frei/belegt.
- Alle Server-Einstellungen (Adresse, Benutzer, Schlüssel, KI-Prüfung, Format, Grafikkarte/Prozessor, Verteilung, Ordner-Zuordnung) stehen im eigenen Knopf **⚙ Einstellungen**.
- Läuft schon der Ordner-Abgleich auf Monitor 2 („2 Monitore“), schaltet der Mini-PC-Schalter dort zwischen Ordner-Abgleich und Mini-PC um – kein neues Fenster.
- **KI-Verteilung:** Im Format-Scan gibt es den Haken „🖧 Mini-PC mitnutzen – KI verteilt“. Die KI verteilt die Filme so, dass beide PCs ungefähr gleichzeitig fertig werden. Das Format kommt von Monitor 1, im Mini-PC-Fenster wird nichts doppelt eingestellt.
- Bei nur einem Bildschirm öffnet der Schalter die Mini-PC-Seite im Hauptfenster.

**Neu in 2.11.2**
- **Mini-PC-Fenster groß** mit allem drin: Gerade, Warteschlange, Zuletzt erledigt, Auslastung mit Verlauf, Heute, KI-Studio frei/belegt, Wer arbeitet mit.
- Die KI-Prüfung sucht die Film-Ordner auf dem Mini-PC selbst und schlägt die Zuordnung vor. Grafikkarte wird mit lesbarem Namen angezeigt.

**Neu in 2.11.1**
- Der Schalter **🖧 Mini-PC** ist immer sichtbar. Beim ersten Klick öffnet sich „Mini-PC verbinden“ (Adresse, Benutzer, Schlüssel, KI-Prüfung).

**Neu in 2.11.0**
- **🖧 Mini-PC:** Neuer Schalter neben „2 Monitore“ (erscheint, sobald ein Mini-PC eingetragen ist, grüner Punkt = verbunden). Der Linux-Mini-PC arbeitet per SSH mit und liest/schreibt direkt auf dem NAS – dein Haupt-PC im WLAN wird entlastet.
- Eigenes **Mini-PC-Fenster**: eigene Warteschlange, Fortschritt, Pause/Stopp, „Wer arbeitet mit?“ (nur Grafikkarte/Prozessor, die es dort wirklich gibt), Auslastung, Grafik-Temperatur (nur Anzeige) und Netz.
- **KI-Prüfung** beim Verbinden: Verbindung, Hardware, FFmpeg, Grafikkarte (VAAPI), NAS-Ordner – mit kopierbaren Befehlen, falls etwas fehlt. Es werden nie Passwörter abgefragt (Zugang per Schlüssel).
- **Verteilung** aus dem Ordner-Abgleich: jeder 2. Film geht an den Mini-PC (oder nur von Hand). Aktuell für die Format-Umwandlung (8 Bit, AAC Stereo).

**Neu in 2.10.5**
- Die Leiste unten für die laufende Umwandlung ist weg. Den Stand siehst du oben bei der **Warteschlange** (Prozent am Knopf; im Fenster Datei, Restzeit und „Fortschritt anzeigen“).
- Für Prüf- und Scan-Läufe (nicht in der Warteschlange) erscheint die Leiste unten weiterhin.

**Neu in 2.10.4**
- **Eigener Format-Scan** im Ordner-Abgleich: links altes Format, rechts neue Fassung, mit vollständigen Namen, Ordner, Codec, Bit, Auflösung und Ton.
- Reiter: Alle · Noch umzuwandeln · Alt + Neu vorhanden · Nur neues Format, dazu eine Suche.
- **Direkt dort:** abspielen, einzeln oder markiert umwandeln, löschen, „Alte mit neuer Fassung markieren“ (4K und HDR bleiben unmarkiert).
- Der normale Ordner-Abgleich ist wieder wie vorher (das Auswahlfeld „Format“ ist weg). Klare Meldung, wenn A und B derselbe Ordner sind.

**Neu in 2.10.3**
- **Echo Show richtig:** Der Ton wird **AAC Stereo (48 kHz)** – genau das Format, das auf dem Gerät läuft. 2.10.2 hat fälschlich AC3 erzeugt. 5.1-Ton wird auf Stereo gemischt.

**Neu in 2.10.2**
- **Echo Show: Ton ist jetzt AC3** (vorher AAC). „Alle Geräte“ bleibt bei AAC.
- **Kompakter:** Das Vorschau-Fenster und die Format-Karte sind weg. Links gibt es nur noch eine Zeile „🌍 Format“; die Liste zeigt je Film, was passiert und wie die neue Datei heißt. „▶ Umwandlung starten“ legt direkt los.
- **Deine Umbenenn-Regeln gelten auch beim Format** (Dateiname, Codec im Namen, Gruppen-Name). 2160p wird zu 1080p, 10bit zu 8bit.
- **Einzeln auswählen:** Häkchen vor jeder Datei. „Markierte verarbeiten“ wandelt nur die markierten um.
- **Ordner-Abgleich:** ein Auswahlfeld „📺 Format“: noch umzuwandeln · gleicher Film alt + neu · schon neues Format.
- **4K wird auf Full HD** umgewandelt, alles darunter behält seine Auflösung.

**Neu in 2.10.1**
- „Format für alle Geräte“ **verkleinert nicht mehr**: Die Auflösung bleibt, das Bild bekommt etwa dieselbe Datenmenge wie im Original. Umgewandelt wird nur in 8 Bit und AAC-Ton.
- Auswahl **„Echo Show: 1:1, nur 8 Bit + AAC“**. 4K bleibt 4K (am Echo Show vermutlich nicht abspielbar).
- **Neu im Ordner-Abgleich: „📺 Format-Vergleich“** – prüft Ordner A + B und zeigt getrennt: noch altes Format / neues Format. Er erkennt, wenn zu einem alten Film schon eine neue Fassung da ist.
- Vorschau-Fenster mit Knopf **„⬇ Im Hintergrund“**; der Fortschritt steht in einer **Leiste unten in der Mitte** (auch beim Umwandeln im Hintergrund).
- Liste und KI-Analyse zeigen bei eingeschaltetem Format, was wirklich passiert (keine Zielgröße, keine Verkleinerung).

**Neu in 2.10.0**
- KI-Autopilot: neue Option **„🌍 Format für alle Geräte“** – „Alle Geräte“ (H.264 · 8 Bit · AAC · MP4) oder „Neuere Geräte & Echo Show“ (H.265 · 8 Bit · AAC · MKV).
- **„🔍 Suchen + Vorschau“**: Die KI prüft alle Filme (auch Ordner) und zeigt zuerst eine Tabelle: passt schon, nur Ton, Bild neu, schon umgewandelt, nicht möglich. Erst danach wird umgewandelt.
- Originale bleiben erhalten. Neu berechnen ist nicht verlustfrei. HDR wird zu normalen Farben, 4K zu Full HD.

**Neu in 2.9.10**
- Ordner-Abgleich: Die %-Anzeige springt nicht mehr hin und her – ein Balken zählt nur noch vorwärts.
- Werden schon Dateien für den Konverter geprüft, startet ein zweiter Klick auf „Markierte verarbeiten“ keine zweite Prüfung mehr (die beiden haben sich vorher im Balken abgewechselt).

**Neu in 2.9.9**
- Fehler behoben: Filme wurden mit „🛑 Qualität 73 – nicht umgewandelt“ übersprungen, obwohl in der Liste „82 · Sehr gut“ stand. Ursache: Die Bitrate-Bremse rechnete für die Grafikkarte (AMD AMF) so, als wäre sie so sparsam wie der Prozessor (x265) – die Grafikkarte bekam dadurch rund ein Drittel zu wenig Bitrate. Jetzt bekommt jeder Encoder die Bitrate, die er für dieselbe Qualität braucht (Datei wird bei der Grafikkarte etwas größer).
- Die Auto-Zielgröße zielt mindestens auf deine Mindest-Qualität.
- Die Note in der Warteschlange ist jetzt die vom Arbeiter, der wirklich umwandelt (z. B. Radeon 760M) – übersprungene Filme zeigen, mit welchem Arbeiter es nicht gereicht hätte.
- Beim nächsten Start werden übersprungene Filme neu bewertet.

**Neu in 2.9.8**
- Ordner-Abgleich → **„⚙ Markierte verarbeiten“ startet die Umwandlung jetzt direkt** – mit Fortschrittsfenster. Vorher landeten die Dateien nur still in der Warteschlange.
- Beim Prüfen vieler Dateien (z. B. 342 Filme von der NAS) siehst du jetzt einen **Fortschrittsbalken** („Prüfe 40 von 342 …“); die Warteschlange füllt sich nach und nach. Abbrechen geht mit ⏹.
- Läuft schon eine Umwandlung, kommen die neuen Dateien automatisch danach dran.
- Einzelne Datei mit ⚙: Hinweis mit Knopf „▶ Jetzt umwandeln“.

**Neu in 2.9.7**
- Ordner-Abgleich: neuer Knopf **„☑ Alle markieren“** – markiert alle Einträge im gewählten Reiter (auch die noch nicht angezeigten): „Nur in A“ → Datei in A, „Nur in B“ → Datei in B, doppelte Filme → das große Original. Nochmal klicken hebt die Markierung im Reiter wieder auf.

**Neu in 2.9.6**
- Fenster „⚙ Einstellungen“ und „🎙️ Ton“: kein leerer Streifen mehr am rechten Rand – der Inhalt füllt das Fenster wieder ganz aus (auch bei Größe Mittel/Klein).

**Neu in 2.9.5 – Final**
- **Final-Installer:** Diese Setup-Datei ist die letzte, die du von Hand installieren musst. Alle weiteren Versionen kommen direkt von GitHub ins Programm.
- **Updates direkt einspielen:** Findet das Programm eine neue Version, zeigt es 20 Sekunden lang einen Hinweis („Nicht jetzt“ zum Verschieben), lädt sie dann selbst von GitHub, installiert sie still und startet neu. Einstellungen bleiben erhalten.
- Nie während einer Umwandlung: Das Update wartet, bis die Warteschlange fertig ist – und kommt nicht, wenn der PC danach herunterfährt (dann beim nächsten Start).
- Prüfung beim Start und danach alle 3 Stunden. Abschaltbar unter Einstellungen → 🔄 Updates („Updates direkt einspielen“).

**Neu in 2.9.4**
- „✨ KI: Originale zum Löschen vormerken“ und „🧹 Aufräumen“ merken das Original jetzt vor, wenn die Kopie **gute Qualität** hat – auch wenn beim Umwandeln eine Ton- oder Untertitelspur weggelassen wurde. Das steht nur noch als Info (ℹ) in der Status-Spalte.
- Gesperrt wird nur noch, wenn die Kopie **unter deiner Mindest-Qualität** liegt oder **eine andere Länge** hat (andere Fassung oder abgebrochene Datei). Die Meldung nennt jetzt den Grund.

**Neu in 2.9.3**
- Unter dem Programm-Namen steht wieder **Version + Grafikkarten + Monitor-Modus** (z. B. „Version 2.9.3 · Radeon 760M + Radeon RX 7600M XT · 🖥 1 Monitor“) statt nur „Vorschau“.
- Wieder da (waren seit 2.6.6 versehentlich verschwunden): **Rechtsklick-Menü im Ordner-Abgleich** (Umbenennen, Gruppen-Tag, Ähnliche Filme, Standbild als JPG, Abspielen, Konverter, Explorer, Aufräumen, Löschen), das **🧹 Aufräumen-Fenster** und die **Größe der Oberfläche** (Groß/Mittel/Klein).
- Aufräumen schlägt jetzt wie der KI-Knopf das **große Original** vor (nicht, wenn die Kopie schlechter ist oder Spuren fehlen); die Anzahl wird richtig angezeigt.

**Neu in 2.9.2**
- Ordner-Abgleich / Qualität: Wenn die NAS kurz nicht erreichbar ist („WinError 1231 – Die Netzwerkadresse ist nicht erreichbar“), versucht das Programm es jetzt selbst noch zweimal und danach automatisch jede Minute erneut, statt den Fehler dauerhaft stehen zu lassen. Angezeigt wird ein verständlicher Hinweis „📡 NAS gerade nicht erreichbar …“.
- Früher gemerkte Lese-Fehler werden beim Start verworfen und neu geprüft.

**Neu in 2.9.1**
- Ordner-Abgleich: Der Knopf heißt jetzt **„✨ KI: Originale zum Löschen vormerken“** und merkt das **große Original** vor (bei gleicher Größe das in Ordner A) – die kleinere umgewandelte Kopie bleibt. So wird Platz geschaffen.
- Sicherheit: Nicht vorgemerkt wird ein Original, wenn die Kopie unter deiner Mindest-Qualität liegt oder beim Umwandeln etwas verloren ging (Tonspur, Untertitel, Auflösung, Länge).

**Neu in 2.9.0**
- Neue Einstellung **„🛑 Mindest-Qualität“** (Qualität & Steuerung, Standard 80): Würde ein Film beim Umwandeln darunter landen, wird er **automatisch nicht umgewandelt** – das Original bleibt. Die KI nimmt vorher noch eine andere Grafikkarte/den Prozessor, wenn der die Note schafft.
- In der Warteschlange steht dann „🛑 Qualität 72 – nicht umgewandelt“, im Protokoll und als Hinweis.
- Ordner-Abgleich: neuer Reiter **„🛑 Unter Mindest-Qualität“** mit allen Originalen, die deshalb nicht umgewandelt wurden (rote Markierung am Dateinamen) und allen Paaren, bei denen die vorhandene Kopie schlechter ist als deine Mindest-Qualität („Original behalten“).

**Neu in 2.8.0**
- Ordner-Abgleich zeigt jetzt bei jedem doppelten Film, **wie viel Qualität die umgewandelte Kopie gegenüber dem Original noch hat** (Status-Spalte): Auflösung, Codec, Bitrate, Ton- und Untertitelspuren beider Dateien und wie viel kleiner die Kopie ist – automatisch nach dem Abgleich.
- Warnungen, wenn beim Umwandeln etwas verloren ging: kleinere Auflösung, HDR weg, Tonspur fehlt, DTS-HD/TrueHD nicht mehr drin, Ton heruntergemischt, Untertitel fehlen, Kopie kürzer/länger.
- Neuer Knopf **„🎯 Qualität messen (VMAF)“**: vergleicht 5 Stellen der Kopie mit dem Original (markierte Filme oder alle im Reiter). Ergebnisse werden gespeichert.
- Neuer Reiter **„🗑 Original kann weg“**: Kopie gemessen ≥ 93 (schwächste Stelle ≥ 85) und nichts verloren. „KI: Doppelte zum Löschen vormerken“ merkt dort das große Original vor, sonst wie bisher die kleinere Kopie.

**Neu in 2.7.2**
- „Nach dem Umwandeln: Herunterfahren / Energiesparen“ läuft jetzt ohne Windows-Fenster, das man erst bestätigen musste – nach 60 s Wartezeit geht der PC direkt aus bzw. in den Energiesparmodus.

**Neu in 2.7.1**
- Setup-Datei heißt wieder einfach `Butchies_Video_Converter-Setup.exe` (ohne Versionsnummer). Neue Versionen kommen ab jetzt über den eingebauten Updater.
- Enthält alles aus 2.7.0: Updates direkt im Programm (Fenster beim Start + Bereich „🔄 Updates“ in den Einstellungen).

**Neu in 2.7.0**
- Updates direkt im Programm: Beim Start prüft es auf GitHub, ob es eine neue Version gibt, und zeigt ein Fenster mit „Jetzt aktualisieren“ – lädt, installiert und startet von selbst neu. Einstellungen bleiben erhalten.
- In den Einstellungen gibt es den neuen Bereich „🔄 Updates“ (Version, „Nach Updates suchen“, automatische Prüfung an/aus).

**Neu in 2.6.6**
- Netzwerk-Überwachung als eigener Kasten (statt Text im Protokoll): Lesen/Schreiben NAS, gebrauchtes Tempo, WLAN/Kabel, Verlaufskurve und gelbe Warnung, wenn die NAS bremst – im KI-Monitor und im Fortschrittsfenster. Das Textprotokoll ist ausgeblendet.
- KI-Analyse klappt beim Klick auf einen wartenden Film wieder auf (nur beim gerade laufenden bleibt sie zu).

**Neu in 2.6.5**
- Kleines Fenster / Größe Klein: Im Ordner-Abgleich ragt nichts mehr aus den Ordner-Karten heraus – Kästen werden schmaler und Knöpfe brechen in die nächste Zeile um.

**Neu in 2.6.4**
- Lichtstreifen beim Monitor-Wechsel: Auf dem Ankunfts-Bildschirm kommt er höchstens ein Viertel weit herein und löst sich dann auf – er läuft nicht mehr mit dem Logo bis zur Mitte.

**Neu in 2.6.3**
- Lichtstreifen wieder dezent (heller, leicht durchsichtig), mit mehr Abstand zum Logo. Beim Umschalten auf 2 Fenster läuft kein Streifen mehr quer über den ganzen Bildschirm.

**Neu in 2.6.2**
- Start-/Beenden-Animation bei Größe Mittel/Klein: Lichtstreifen wieder genau mittig am Logo. Auch Rechtsklick-Menü und Kurzanleitung sitzen richtig.

**Neu in 2.6.1**
- Größe Mittel/Klein: Die Oberfläche nutzt jetzt die ganze Breite und Höhe, der Player wächst mit, und alle Fenster (Design, Warteschlange, Statistik, Details …) behalten ihre Größe – der gewonnene Platz zeigt mehr Inhalt.

**Neu in 2.6.0**
- Design-Fenster: Größe der Oberfläche wählbar – Groß (wie bisher), Mittel, Klein. Alles passt sich von selbst an.
- Ordner-Abgleich: Rechtsklick auf einen Film öffnet ein Menü – Umbenennen, Gruppen-Tag setzen, ähnliche Filme suchen, Standbild als JPG speichern, abspielen, in den Konverter, im Explorer zeigen, löschen.
- Neues Aufräumen-Fenster: findet doppelte Filme (die kleinere Kopie) und Untertitel/Bilder/Infos ohne passenden Film – angehakte löschen.

**Neu in 2.5.0**
- Netzwerk-Überwachung im Protokoll der Umwandlung: jede Minute, wie schnell von der NAS gelesen/geschrieben wird (+ WLAN-Stärke bzw. Kabel). Bremst die NAS die Umwandlung aus, kommt eine Warnung mit Tipp – und eine Meldung, sobald es wieder schnell ist.

**Neu in 2.4.1**
- Oben in der blauen Versions-Leiste steht jetzt, welcher Modus läuft: „1 Monitor“, „1 Fenster über 2 Monitore“ oder „2 Fenster“.

**Neu in 2.4.0**
- 2 Monitore an verschiedenen Grafikkarten (z. B. externe Grafik per USB-C): das Programm öffnet automatisch 2 eigene Fenster (eins je Monitor) statt einem großen – keine Hänger mehr. An derselben Grafik bleibt es wie bisher EIN Fenster über beide Monitore.
- Im 2-Fenster-Modus gibt es kein Verschieben von Extra-Fenstern und keinen Hintergrund-Modus (nur im 1-Fenster-Modus).

**Butchies Video Converter AI 1.1.4**: Videos mit KI-Hilfe in H.264 / H.265 umwandeln. Dazu gibt es einen Player für alle Codecs, einen Vorher/Nachher-Vergleich und einen Ordner-Abgleich.

**Installieren:** `Butchies_Video_Converter-Setup.exe` herunterladen und starten. Du brauchst dafür keine Administratorrechte.
Der Installer sucht das **Laufwerk mit dem meisten freien Speicher** und schlägt dort Programm- und Video-Ordner vor.
FFmpeg mit allen Codecs ist dabei (inklusive VMAF-Messung und HDR). WebView2 wird bei Bedarf automatisch eingerichtet.

- **KI-Autopilot:** Alles steht auf Auto. Auf „Manuell“ fahren die Einstellungen aus (Codec, Qualität, Auflösung, Inhalt, HDR, Ton/Untertitel/Kapitel, Ausgabe/Zeitplan)
- **Zielgröße von–bis:** Die KI wählt Bitrate und Auflösung selbst und begrenzt sinnlos hohe Bitraten
- **Echte Qualitätsmessung:** VMAF an 3 Probestücken, echtes Vorher/Nachher mit Schieberegler und Lupe
- **Erkennung:** HDR (behalten oder in SDR umrechnen), Filmkorn und Zeichentrick, defekte Dateien
- **Ton und Untertitel:** Deutsch und Englisch bleiben, Kommentarspuren fliegen raus, Kapitel werden übernommen
- **Player:** spielt alle Formate ab (live über FFmpeg), mit KI-Schärfe beim Anschauen
- **Ordner-Abgleich:** erkennt gleiche Filme am Namen, am Bild und an der Prüfsumme
  - Platz-Bilanz zeigt, wie viel du sparen kannst
  - Einheitlich umbenennen geht mit einem Klick
  - Bei geschützten Ordnern (NAS) wird nichts endgültig gelöscht, sondern nur in einen Ordner „_Papierkorb“ verschoben
- **Nachtmodus:** Start zu einer festen Uhrzeit, danach den PC herunterfahren oder in den Ruhezustand schicken, Nachricht aufs Handy (ntfy)
- 7 Designs, Start- und Abschieds-Animation wie im ffmpeg_encode Studio

**Neu in 1.1.0: zwei Grafikkarten und paralleles Umwandeln**
- Das Programm erkennt Prozessor-Grafik (z. B. Radeon 760M) und eigene Grafikkarte (z. B. Radeon RX 7000) getrennt
- FFmpeg wird bei Windows fest auf die **eigene Grafikkarte** eingestellt. Eine zweite FFmpeg-Kopie nutzt die Prozessor-Grafik
- **⚡ Prozessor & Grafikkarten** (Auto/Manuell): Die KI verteilt mehrere Videos gleichzeitig auf Prozessor (x265, beste Qualität), eigene Karte und Prozessor-Grafik. Dabei bleibt die Qualität mindestens „Gut“
- Im KI-Monitor siehst du, welcher Film gerade wo läuft, dazu die geschätzte Zeitersparnis

**Neu in 1.1.1**
- Ordner einlesen mit **Ladebalken in Prozent** und Anzahl gefundener Dateien, dazu deutlich schneller bei NAS- und Netzwerk-Ordnern
- Ladebalken auch beim Bild-Abgleich und bei den Prüfsummen
- Neuer Knopf oben rechts: Fenster **auf den anderen Bildschirm** schieben (erscheint bei 2 Monitoren)

**Neu in 1.1.2**
- Liegt ein Ordner im anderen (z. B. B = „FULL HD CINEMA\x265“ in A = „FULL HD CINEMA“), wird er beim äußeren Ordner **automatisch ausgelassen**. Es wird also keine Datei mehr mit sich selbst verglichen. Dazu kommt ein Hinweis
- Neuer Schalter in den Abgleich-Regeln: „Unterordner mitlesen“ (an/aus)

**Neu in 1.1.3**
- Das Programm **merkt sich jetzt alles** bis zum nächsten Start: Design, Start-Animation an/aus, Auto/Manuell-Schalter, eigene Einstellungen (Codec, Zielgröße, Zeitplan …) und eigene Vorlagen. Bisher ging das beim Neustart verloren

**Neu in 2.3.0**
- 🎮 2 Monitore an verschiedenen Grafikkarten: Die Oberfläche wird jetzt **fest auf der Prozessor-Grafik (Radeon 760M)** gezeichnet – mit Grafikkarten-Beschleunigung, also wieder **flüssige Start-/Beenden-Animation**, und die externe Grafikkarte springt dafür nicht mehr an. Sie bleibt fürs Umwandeln frei
- Im Design-Fenster wählbar: „Prozessor-Grafik – flüssig“ (Standard) oder „Ohne Grafikkarte – ganz sicher“ (die bisherige Lösung), falls es bei dir doch hakt

**Neu in 2.2.0: KI-Einrichtung**
- 🤖 Nach jeder neuen Installation/Version prüft die KI beim ersten Start einmal das System (Monitore und an welcher Grafikkarte sie hängen, Grafikkarten, Encoder, Arbeitsspeicher, Hardware-Test) und stellt alles passend ein – z. B. „ohne Grafikkarte zeichnen“ bei Monitoren an verschiedenen Karten und die schnellsten Arbeiter fürs Umwandeln. Danach zeigt sie kurz, was sie eingestellt hat
- Das Systemprotokoll dazu wird automatisch im Programmordner gespeichert

**Neu in 2.1.1**
- 🐞 2 Monitore: Nach dem automatischen Neustart wurde die Anzeige-Einstellung „ohne Grafikkarte zeichnen“ nicht übernommen (das neue Programm hatte die alten Schalter geerbt) – deshalb blieb nach einem Klick alles stehen. Jetzt wird sie bei jedem Start sicher gesetzt

**Neu in 2.1.0**
- ⚡ Ordner-Abgleich: Die sortierte Liste wird nur noch einmal pro Abgleich gebaut – Klicks auf „Alle / Nur in A / …“ reagieren bei großen Ordnern (15.000 Dateien) sofort statt mit ca. 1 s Hänger

**Neu in 2.0.9**
- 🩺 **Systemprüfung**: Statistik → „Protokoll erstellen“ (oder **Strg + Alt + S**) sammelt Windows, Prozessor, Arbeitsspeicher, Grafikkarten mit Treiber und Hz, Monitore und an welcher Karte sie hängen, WebView2, Encoder, Hardware-Test, gemessene Hänger und die letzten Meldungen in eine Textdatei auf dem **Desktop** – zum Schicken für die Fehlersuche

**Neu in 2.0.8**
- 🖥🖥 2 Monitore an **zwei verschiedenen Grafikkarten** (z. B. Laptop-Bildschirm an der Radeon 760M, Monitor an der RX 7600M XT): Windows musste jedes Bild des Fensters von einer Karte zur anderen kopieren – dadurch hing die eine Seite immer wieder ein paar Sekunden. Das Programm erkennt das jetzt selbst und zeichnet seine Oberfläche in diesem Fall ohne Grafikkarten-Beschleunigung (beim Einschalten von „2 Monitore“ startet es dafür einmal neu). Das Umwandeln nutzt weiterhin voll die Grafikkarten
- 🔧 Strg + Alt + D zeigt jetzt auch, welche Grafikkarte welchen Monitor ansteuert

**Neu in 2.0.7 (Fehlersuche)**
- 🔧 Strg + Alt + D misst jetzt auch die Hänger: „Bild-Lücken“ (Zeichnen hing) und „Lange Programm-Aufgaben“ – damit lässt sich sehen, ob das Programm selbst oder das Zeichnen auf dem Monitor hängt

**Neu in 2.0.6**
- 2 Monitore: Läuft das Studio auf dem **zweiten** Windows-Monitor, hat Windows/Chromium einen Teil des Fensters für „verdeckt“ gehalten und dort erst nach einem Fensterwechsel neu gezeichnet. Diese Sparfunktion ist jetzt für das Programm abgeschaltet – beide Seiten reagieren sofort, egal welcher Monitor der Hauptmonitor ist

**Neu in 2.0.5**
- ⚡ Ordner-Abgleich viel flüssiger: Die Vergleichsliste zeichnet nur noch die ersten 200 Einträge (Knopf „Weitere 200 anzeigen“) statt tausende auf einmal – vorher hat das bei großen NAS-Ordnern alles ausgebremst, besonders mit 2 Monitoren, wo die Liste immer sichtbar ist
- Studio und Monitor 2 werden getrennt gezeichnet – Änderungen auf der einen Seite bremsen die andere nicht mehr

**Neu in 2.0.4 (Test-Version 2 Monitore)**
- 2 Monitore: Nach dem Aufziehen über beide Bildschirme bekommt das Fenster einen kleinen „Ruck“, damit Anzeige und Mausklicks auf der zweiten Seite sofort richtig ankommen
- 🔧 Fehlersuche: **Strg + Alt + D** zeigt unten links technische Werte und zwei Test-Knöpfe (Studio / Monitor 2). Bitte ein Bildschirmfoto davon schicken, wenn rechts etwas nicht reagiert

**Neu in 2.0.3**
- 🗂️ Ordner-Abgleich: Die Ordner A/B werden sofort gemerkt (auch wenn das Einlesen noch läuft) – kein erneutes Auswählen der Festplatten mehr nach dem Neustart
- ⚡ Beim Start ist die Liste **sofort** da (gemerkte Liste vom letzten Mal), neue/gelöschte Dateien werden danach still im Hintergrund nachgelesen – das Fenster hängt nicht mehr beim Einlesen des NAS. „⟳ Neu abgleichen“ liest weiterhin alles frisch ein

**Neu in 2.0.2**
- 2 Monitore: Player und Vorher/Nachher sind jetzt **getrennt** – Vorher/Nachher ist eine eigene Karte im Studio (beim Start offen, klappt nach ca. 10 s ohne Maus zu, ▾/▴ jederzeit), der Player bleibt auf dem Monitor mit dem Ordner-Abgleich. Abspielen nimmt dem Studio nichts mehr weg

**Neu in 2.0.1**
- 🖼 Hintergrund-Modus: Das Programm bleibt unten in der **Taskleiste** sichtbar – ein Klick darauf (oder Alt+Tab) holt es wieder nach vorne. Strg + Alt + B geht weiterhin

**Neu in 2.0.0: Hintergrund-Modus + automatisches Zusammenklappen**
- 🖥 2 Monitore: Wechselst du mit **Alt+Tab, Windows-Taste** oder Klick in eine andere App (länger als 1,5 s), zieht sich das Programm auf den Hauptmonitor zurück – der zweite Monitor ist frei. Kommst du zurück, geht es wieder über beide Monitore
- 🖼 Neuer Knopf **„Hintergrund“** oben: Das ganze Programm legt sich als lebendiges Hintergrundbild hinter die Desktop-Symbole – Umwandeln, Fortschritt, Abgleich und Player laufen weiter, du arbeitest normal mit anderen Apps. Zurück nach vorne: **Strg + Alt + B** (geht auch andersherum: Strg + Alt + B schickt es in den Hintergrund)
- Alles ist automatisch eingerichtet – nichts extra installieren oder einstellen

**Neu in 1.9.4**
- 2 Monitore: Der Player ist von Anfang an nur auf dem Monitor mit dem Ordner-Abgleich (vorher stand er beim Start im Studio und sprang später rüber). Mit „1 Monitor“ kommt alles wieder zusammen ins Studio

**Neu in 1.9.3**
- 2 Monitore: Beim Start schob das Einpassen des Fensters es manchmal wieder auf einen Monitor zurück – die rechte Seite war dann nur noch ein „Standbild“ (kein Abschied, Klicks ohne Wirkung). Jetzt wartet die Zwei-Monitor-Ansicht, bis das Einpassen fertig ist
- Player: Zugeklappt sitzt er als „Player“-Leiste auf dem Monitor mit dem Ordner-Abgleich; Vorher/Nachher klappt im Studio auf

**Neu in 1.9.2**
- Beenden mit 2 Monitoren: „Bis bald!“ erscheint jetzt zuerst auf dem Monitor mit dem Ordner-Abgleich (vorher blieb das Programm dort stehen), dann wird er schwarz und der Abschied springt mit Flash auf den Hauptmonitor

**Neu in 1.9.1**
- Beenden mit 2 Monitoren: Der Abschied auf dem Hauptmonitor sitzt wieder richtig in der Mitte und liegt über allem (vorher halb über beide Bildschirme verteilt)
- Vorher/Nachher bleibt im Studio (auch mit 2 Monitoren) – nach dem Start ca. 10 s offen, dann klappt es von selbst zu. Erst beim Abspielen wandert der Player auf Monitor 2

**Neu in 1.9.0: Zwei Monitore als EIN Fenster**
- 🖥🖥 Die Zwei-Monitor-Ansicht (Knopf „2 Monitore“, weiterhin nur als Option) ist jetzt **ein einziges Fenster über beide Bildschirme** statt zwei Programme – deutlich weniger Last für den PC
- Hauptmonitor: Studio + Vorher/Nachher · anderer Monitor: Ordner-Abgleich + Player
- Alle Extra-Fenster (Warteschlange, Fortschritt, Statistik, Einstellungen …) haben kleine Monitor-Knöpfe 1 / 2 und springen **im Programm** auf den anderen Bildschirm – wird pro Fenster gemerkt
- ⇄ tauscht die Seiten, „1 Monitor“ schaltet zurück. Start- und Beenden-Animation laufen wie gewohnt über beide Monitore

**Neu in 1.8.3**
- Extra-Fenster werden nicht mehr als eigene Windows-Fenster auf den anderen Monitor geschoben (hat das System zu sehr belastet und den Inhalt nicht zuverlässig gezeigt). Die kleinen Monitor-Knöpfe in den Fenstern sind wieder weg

**Neu in 1.8.2**
- ◧ Vorher/Nachher klappt jetzt auch direkt nach dem Programmstart nach ca. 10 s ohne Maus von selbst zu

**Neu in 1.8.1**
- Start-Animation auf dem zweiten Monitor: wartet, bis das Fenster seine volle Größe hat, und der Lichtstreifen folgt dem Logo auch in der Höhe – sitzt jetzt mittig
- Kopfzeile kompakter in einer Reihe: Version + Grafikkarten klein unter dem Programmnamen, „Monitore tauschen“ entfernt (das kleine Monitor-Symbol reicht)
- Scrollleisten ausgeblendet (Scrollen geht weiter)

**Neu in 1.8.0**
- ▶ Player im Vollbild mit **allen Steuerelementen** im Bild (Zeitleiste, ±10 s, Einzelbild, Tempo, Lautstärke, Ton-Aufbereiter, KI-Schärfe, Standbild) – blenden sich nach 3 s ohne Maus aus. Oben: Titel, Statistik, ✕ zum Beenden. Doppelklick = Vollbild
- 📊 Statistik im Bild (Taste I oder 📊): Auflösung, Codec/HDR, Bildrate, Bitrate, Größe, Wiedergabe-Art, gezeigte/verlorene Bilder, Puffer, Position/Rest, Tempo, Lautstärke, KI-Schärfe, Uhrzeit – unter ⚙ (bzw. Rechtsklick auf 📊) frei auswählbar, wird gemerkt
- ⌨️ Tasten: Leertaste, ←/→ 5 s, ↑/↓ Lautstärke, M stumm, I Statistik, , / . Einzelbild, 0–9 springen, Pos1/Ende, F Vollbild – jetzt auch auf Monitor 2
- ◧ Vorher/Nachher klappt nach ca. 10 s ohne Maus von selbst zu und geht beim Ansehen wieder auf (▾/▴ geht weiterhin von Hand)
- 🔍 Lupe: Das Bild bleibt stehen und bewegt sich nicht mehr mit der Maus. Verschieben nur mit gedrückter **rechter Maustaste**
- 📦 Setup-Datei heißt jetzt mit Version, z. B. `Butchies_Video_Converter-Setup-1.8.0.exe`

**Neu in 1.7.9**
- 🖥 Extra-Fenster (Umwandeln-Fortschritt, Warteschlange, Details, Statistik, Einstellungen, Ton, Gruppen-Namen, Design) haben oben kleine Monitor-Knöpfe 1 / 2: ein Klick schiebt das Fenster auf den anderen Monitor, zurück auf den Hauptmonitor genauso
- Das Programm merkt sich, auf welchem Monitor jedes Fenster sein soll, und öffnet es beim nächsten Mal wieder dort

**Neu in 1.7.8**
- Start/Beenden: Der Lichtstreifen löst sich auf dem Monitor, den das Logo verlässt, wie ein Flash auf, sobald das Logo drüben ist – er bleibt nicht mehr stehen
- Ordner-Abgleich: Tabelle passt sich der Breite an – Ordner B ist nicht mehr abgeschnitten, lange Namen brechen um, keine Quer-Scrollleiste mehr. Auf Monitor 2 ist die Liste höher

**Neu in 1.7.7**
- Start/Beenden mit 2 Monitoren: Lichtstreifen genau auf Höhe der Logo-Mitte, bleibt immer hinter dem Logo (überholt es nie). Auf dem anderen Monitor nur ein kurzes Stück (max. ¼ Bildschirm), das schnell und weich ausblendet
- Vorher/Nachher-Testbild im Look der Start-Animation (Logo, Schriftzug, Farben des gewählten Designs)
- Die Ecken „VORHER“ / „NACHHER“ sind jetzt in jedem Design gut lesbar

**Neu in 1.7.6**
- Start-Animation: Lichtstreifen sitzt genau auf Höhe des Logos und schießt vom Logo-Rand zur Bildschirmkante – das Logo fliegt darüber, der Streifen ist nie im Logo zu sehen
- Release-Text zeigt nur noch, was in der jeweiligen Version neu ist

**Neu in 1.7.5**
- Lichtstreifen sitzt jetzt genau auf Höhe des Logos, hängt hinten am Logo (geht nicht mehr hinein) und ist auf dem anderen Bildschirm nur kurz zu sehen

**Neu in 1.7.4**
- Lichtstreifen beim Monitor-Wechsel ist jetzt auf **beiden** Monitoren zu sehen und bleibt stehen, bis das Logo angekommen ist
- 🎨 Design-Fenster: eigene Einstellung „Animation beim Monitor-Wechsel“ mit Vorschau – Richtung, Tempo, Flash, Lichtstreifen (aus/dünn/dick) und Farbe (Design-Farben/Weiß/Regenbogen). Wird gespeichert

**Neu in 1.7.3**
- Beenden mit 2 Monitoren: Flash wie beim Start – das Logo fliegt drüben mit Lichtstreifen und Flash raus und kommt im selben Moment auf dem Hauptmonitor mit Flash an. Erst danach geht Monitor 2 aus

**Neu in 1.7.2**
- 🏷️ Dateiname: Standard ist jetzt „Wie das Original“ – Codec wird angepasst, der Gruppen-Name durch „Butchies-Groove“ ersetzt, **auch wenn der Film schon H.265 ist**. Hat ein Film keinen Gruppen-Namen, wird „-Butchies-Groove“ angehängt. Unbekannte Gruppen werden jetzt auch erkannt
- 🗃️ Gruppen-Namen ersetzen: liest den Ordner nur **einmal** richtig ein und merkt sich alles in einer Datenbank. Danach geht es schnell, und es steht da, wie viele Dateien gemerkt sind und wie viele neu dazugekommen sind
- 🖥 Monitor 2: Player oben und zugeklappt – unten mehr Platz für die Liste. Klappt beim Abspielen von selbst auf

**Neu in 1.7.1**
- Beenden mit 2 Monitoren: Das Logo springt jetzt in die richtige Richtung zurück zum Hauptmonitor

**Neu in 1.7.0: Zwei-Monitor-Ansicht**
- 🖥🖥 Neuer Knopf oben rechts „2 Monitore“: Studio auf dem Hauptmonitor, **Ordner-Abgleich + normaler Player** auf dem anderen Bildschirm. Vorher/Nachher bleibt im Studio
- ⇄ „Monitore tauschen“ und „1 Monitor“ (zurück zu einem Fenster) in beiden Fenstern
- Wird beim Beenden gemerkt: beim nächsten Start geht es wieder genauso auf
- Start: Logo erscheint auf dem Hauptmonitor, springt mit Flash rüber – erst dann öffnet sich das zweite Fenster und die Schrift erscheint dort. Beenden genau umgekehrt
- Richtung der Animation einstellbar (Design-Fenster): automatisch, nach links oder nach rechts – passt sich jedem Design an
- ▶ Jede Datei im Ordner-Abgleich direkt abspielen

**Neu in 1.6.3 – Final (stabile Version)**
- 🧠 KI-Analyse: Film anklicken → klappt auf (wie immer). Während umgewandelt wird bleibt sie zu, nach dem Ende klappt sie wieder auf

**Neu in 1.6.2**
- 🌡️ PC-Auslastung: **Auto = immer 100 %** (volle Leistung). Nur auf „Manuell“ kann man herunterstellen – dein Wert wird gemerkt
- 📁 Ausgabe: Deine Einstellungen bleiben gespeichert, auch auf **Auto**. Neuer Knopf **↺ Auf Original zurücksetzen**, falls man aus Versehen etwas verstellt hat

**Neu in 1.6.1**
- ↩️ KI-Autopilot wieder mit allen Bereichen (Grafikkarten, Codec, Qualität, Auflösung, Ton & Untertitel, Ausgabe) – was du auf „Manuell“ stellst, wird gespeichert und heißt jetzt **⭐ Dein Standard**
- 🧹 „Ausgabe“ aufgeräumt: nur noch Ordner + Dateiname (+ Vorschau der Namen)
- ⚙ **Einstellungen** (Knopf oben im KI-Autopilot): PC & Strom (Auslastung, Nacht-Planer, Start, Danach, Ruhezustand/Monitore), Dateinamen (Codec im Namen, Gruppen-Name), Profi-Optionen Video (Inhalt erkennen, HDR), Benachrichtigung, Aussehen & Hilfe
- 🎙️ Ton aufbereiten bleibt eigenes Werkzeug (Knopf „🎙️ Ton“)

**Neu in 1.6.0**
- 🧹 **Aufgeräumt**: Im KI-Autopilot steht nur noch „Ausgabe & Zeitplan“ – alles andere macht die KI. Wer selbst etwas festlegen will: neuer Knopf **⚙ Einstellungen** (Vorlagen, Zielgröße, Grafikkarten, Auslastung, Codec, Qualität, Auflösung, Ton & Untertitel …). Was dort auf „Manuell“ steht, gilt dauerhaft
- 🎙️ **Ton aufbereiten ist ein eigenes Werkzeug** (Knopf „🎙️ Ton“ neben „Umwandlung starten“) – beim normalen Umwandeln wird der Ton nie mehr gemessen oder bearbeitet

**Neu in 1.5.9 – Fehlersuche Tempo & Ruhezustand**
- 🚀 **Grafikkarten wieder schnell**: Grafikkarten-Jobs werden nicht mehr im Auslastungs-Takt angehalten und laufen mit normaler Priorität; die Windows-Energiesparbremse („Effizienzmodus“) wird für FFmpeg abgeschaltet
- 🐢 Hintergrund-Prüfung „läuft ein anderer Player?“ startete bei Abwesenheit alle 15 s PowerShell und kostete Rechenzeit – jetzt höchstens alle 2 Minuten
- 🎙️ Lautstärke-Messung bei langen Filmen nur noch an 12 Stellen (liest ca. 1/10 der Datei statt den ganzen Film – wichtig beim NAS)
- 😴 **Ruhezustand wirklich verhindert**: zusätzlich echte Windows-Power-Requests (wirken auch beim „modernen Standby“). Bei PCs mit modernem Standby werden die Monitore nicht mehr ausgeschaltet – das hat dort den Ruhezustand ausgelöst
- 🗂️ Zwischendateien „….teil.mkv“ (vom Umwandeln) werden im Ordner-Abgleich nie mehr als Film gezeigt; liegengebliebene Reste (älter als 12 h) räumt das Programm selbst weg

**Neu in 1.5.8**
- 🎨 Neues Design **„Hell Blau“** – wie „Hell“, nur in Blau-Weiß (passend zu Installer und Symbol)

**Neu in 1.5.7**
- 🟦 Kamera-Symbol in Blau-Weiß (gleiche Form wie bisher, passend zum Kino-Installer) – Installer, Programm, Verknüpfung

**Neu in 1.5.6**
- 🎬 **Installer im Kino-Look (Blau-Weiß)**: Filmstreifen mit Filmklappe auf der Willkommens-Seite, blauer Kopfbereich mit Filmstreifen-Rand, Seiten als „Szenen“, „Film ab!“ und „Abspann“
- 🟨 Wieder das goldene Kamera-Symbol (Installer, Programm, Verknüpfung)
- Überall der volle Name „Butchies Video Converter **AI**“, alte Verknüpfungen werden ersetzt

**Neu in 1.5.5**
- ⚡ **„Jeder Film gleich laut“ etwa 10× schneller**: Die KI misst die Lautstärke vorher einmal kurz (ca. 1 Min. bei 2 h Film) und stellt dann nur noch fest lauter/leiser – das Umwandeln wird nicht mehr vom Ton ausgebremst, Ergebnis genau auf Fernseh-Lautstärke
- 🏷️ Anzeige „🎞️ wandelt um + 🎙️ Ton (macht der Prozessor)“, wenn beim Umwandeln auch der Ton bearbeitet wird
- ⏻ Hast du selbst Filme abgebrochen, fragt das Programm am Ende erst, bevor es den PC herunterfährt oder in den Ruhezustand schickt

**Neu in 1.5.4**
- 🐢➡️ Ist der Prozessor nicht ausgewählt, werden „nur Ton aufbereiten“-Aufgaben erst **nach** allen Umwandlungen gemacht – einzeln hintereinander, nicht mehr gleichzeitig. Der PC wird dadurch nicht mehr ausgebremst.

**Neu in 1.5.3**
- 🏷️ Neben Prozessor/Grafikkarte steht jetzt, was gerade passiert: „🎞️ wandelt um“ oder „🎙️ nur Ton aufbereiten (Bild wird kopiert)“

**Neu in 1.5.2**
- 💾 „Wer arbeitet mit?“ (Prozessor/Grafikkarten) wird jetzt gemerkt – nach dem Neustart ist genau das angehakt, was du gewählt hast

**Neu in 1.5.1**
- 🎨 **Neuer Installer im Butchies-Look** (Lila/Pink) mit neuem Programm-Symbol – gilt auch für Programm und Desktop-Verknüpfung
- 🟣 Das Programm startet beim ersten Mal im Design **Neon Lila**
- ❔ **Kurzanleitung beim ersten Start** (6 Schritte, jederzeit wieder über ❔ oben)

**Neu in 1.5.0**
- 🏷️ **Gruppen-Name → „Butchies-Groove“**: Der Name am Ende hinter dem Codec (z. B. „-WAYNE“, „-SiXTYNiNE“) wird beim Umwandeln automatisch ersetzt (oder behalten/entfernt – unter „Ausgabe & Zeitplan“). Über 100 bekannte Gruppen sind eingebaut, neue lernt das Programm selbst dazu. Darunter siehst du sofort, wie die Dateien heißen werden.
- 📝 **Das Programm merkt sich deine Filme**: Jeder umgewandelte Film wird mit Fingerabdruck gemerkt und bekommt einen unsichtbaren Vermerk in der Datei.
- ✏️ **Umbenennen im Ordner-Abgleich**: „Gruppen-Namen ersetzen (nur deine Filme)“ findet auf dem NAS deine schon umgewandelten Filme mit fremdem Gruppen-Namen und benennt nur diese um – Untertitel/NFO gleich mit, rückgängig möglich. Fremde Filme bleiben, außer du hakst sie an.
- ♻️ **Gleicher Codec erkannt**: Ist ein Film schon H.265 (bzw. H.264), steht „schon H.265“ dabei. Vor dem Start prüft die KI, ob sich erneutes Umwandeln lohnt (ab 20 % kleiner) – sonst nur Ton aufbereiten oder überspringen.

**Neu in 1.4.1**
- 🔤 Lange Dateinamen im KI-Monitor und in der KI-Analyse werden jetzt mit „…“ gekürzt statt umzubrechen (ganzer Name beim Drüberfahren mit der Maus)

**Neu in 1.4.0**
- 🎙️ **Ton-Aufbereiter**: Stimmen verständlicher (bei 5.1/7.1 wird der Center-Kanal mit den Dialogen lauter), jeder Film gleich laut (Fernseh-Standard EBU R128), Nachtmodus. Geht beim Umwandeln oder mit **„Nur Ton überarbeiten“** für schon fertige Filme (Bild bleibt 1:1). Im Player schaltet **🎙️** zwischen Original und aufbereitetem Ton um.
- 🎯 **Ziel-Qualität (VMAF)**: Du sagst, wie gut der Film aussehen soll (85/90/93/96). Die KI testet vorher an Probestücken und nimmt die kleinste Datei, die das Ziel schafft.
- 📊 **Statistik & KI** (neuer Knopf oben): gespart insgesamt, Ersparnis pro Monat, Hardware-Test (misst einmalig, wie schnell Prozessor und Grafikkarten wirklich sind) und was die KI dazugelernt hat (Tempo, Restzeit, Note).
- 🌙 **Nacht-Planer & Spielmodus** (unter PC-Auslastung): nur umwandeln, wenn der PC frei ist; Spiel im Vollbild pausiert die Grafikkarten-Jobs; nachts volle Leistung.
- 🖥️ **Monitore bleiben an**, solange ein anderer Player läuft (YouTube, Netflix, VLC …) oder ein Vollbild-Programm offen ist.
- 🛡 Einstellungen werden jetzt sicher gespeichert (konnten bei gleichzeitigem Speichern verloren gehen).

**Neu in 1.3.3**
- 💾 **Alles wird gemerkt**: Bildschirm (Monitor), Vollbild/maximiert, KI-Analyse auf/zu und Player-Modus sind beim nächsten Start genauso wie beim Beenden
- 📏 **Klügere Größen-Grenze**: Bei H.264 → H.265 rechnet die KI ein, dass H.265 sparsamer ist – vorher konnte die Datei bei „gleicher Bitrate wie die Quelle“ sogar größer werden
- ⚠️ **Hinweis „lohnt sich kaum“**, wenn eine Datei nicht mindestens 5 % kleiner würde
- 🛠 Fehler behoben: Start konnte hängen bleiben, wenn keine Arbeiter (Prozessor/Grafikkarte) ausgewählt waren; Fehler beim Start setzen jetzt alles sauber zurück

**Neu in 1.3.2**
- 📋 **Knopf „Warteschlange“ oben in der Kopfzeile** (mit Zähler bzw. Prozent beim Umwandeln): eigenes Fenster mit allen Dateien, Summe vorher → nachher, Ersparnis, geschätzter Dauer, Reihenfolge ↑↓ ändern, „Größte Ersparnis zuerst“, Details, Entfernen, Start/Pause/Stopp
- ⓘ **Details als eigenes Fenster**: Quelle, Ziel, Probe-Messung mit Probebildern (Klick → Vorher/Nachher), Ausgabe, Status, KI-Hinweise; mit ◀ ▶ (auch Pfeiltasten) zum nächsten Film blättern
- ▶ **Player nur bei Bedarf**: zugeklappt nur eine schmale Leiste – klappt von selbst auf beim Abspielen, Hineinziehen oder Vorher/Nachher, beim Umwandeln wieder zu (▴ klappt ihn von Hand zu). Mehr Platz für die Dateiliste
- 🧠 **KI-Autopilot einklappbar** (Klick auf die Überschrift): zeigt dann nur Zielgröße, Codec, Auslastung und ob alles auf Auto steht

**Neu in 1.3.1**
- 📌 **Status in der Taskleiste**: Ist das Programm minimiert, zeigt das Taskleisten-Symbol einen Fortschrittsbalken und beim Drüberfahren, was gerade passiert (z. B. „⏳ 42 % · Datei 2/5 · Film … · Rest 1:23:10“, „🗂️ Ordner B einlesen · 63 %“)
- 🔄 **Ordner-Abgleich findet neue Filme von selbst**: Die Ordner werden jede Minute geprüft. Neue Dateien erscheinen erst, wenn sie **fertig geschrieben** sind (Download/Kopie abgeschlossen, nicht mehr gesperrt) – bis dahin steht „⏳ wird gerade noch geschrieben“
- „⟳ Neu abgleichen“ liest beide Ordner jetzt wirklich neu ein

**Neu in 1.3.0**
- 🌡️ **PC-Auslastung begrenzen** (neue Leiste im KI-Autopilot): Auto = 90 %, bei Manuell 25 · 50 · 75 % und ab 80 % in 5er-Schritten bis 100 %. Alle Kerne werden genutzt, das Umwandeln macht nur kurze Pausen. Wirkt sofort, auch bei laufenden Umwandlungen
- 💤 **Kein Ruhezustand beim Umwandeln**: Monitore gehen nach 5 Minuten ohne Maus/Tastatur aus (einstellbar unter „Ausgabe & Zeitplan“). „Danach“ (z. B. Herunterfahren) kommt erst, wenn die ganze Liste fertig ist
- 🎯 **Zielgröße „Auto“**: Die KI wählt pro Film die beste Größe für eine Qualität zwischen 75 und 90
- 📋 **Warteschlange**: ab 3 Dateien auf- und zuklappbar; jede Datei hat „Details“ (Quelle, Ziel, Probe-Messung mit „Jetzt messen“, Ausgabename, Warnungen, Abspielen, Vorher/Nachher, Quelle zeigen)
- 🎨 Eingabefelder, Auswahllisten und Scrollbalken passen sich allen 7 Designs an (wurden beim Drüberfahren weiß)
- Den ffmpeg-Befehl in der KI-Analyse entfernt, „Codec-Check“ ist einklappbar

**Neu in 1.2.4**
- Programm hat jetzt ein eigenes Zuhause: github.com/Butchies/Butchies-butchies-video-converter
- Abfrage-Fenster (z. B. „Dateien löschen?“, Codec-Frage) haben einen festen Hintergrund und sind nicht mehr durchsichtig

**Neu in 1.2.3**
- Beim Umwandeln erscheint ein **großes Fortschritts-Fenster** wie im Encode Studio: große Prozentzahl, Balken 0–100 %, Warteschlange, Format, Verarbeitet, Tempo, Restzeit und Protokoll
- Knöpfe: Pause, „Im Hintergrund weiter“ (zurückholen mit ⤢ im KI-Monitor) und Abbrechen (Sicherheitsabfrage durch zweiten Klick). Am Ende: „Im Ordner zeigen“ und „Fertig“

**Neu in 1.2.2**
- **Jahreszeiten** beim Starten und Beenden (Blüten, Sonne, Herbstlaub, Schnee) – jeweils **2 Wochen ab dem Wechsel** (1. März, 1. Juni, 1. September, 1. Dezember), sonst die gewohnte Animation
- Abschaltbar unter „Design“: „🍂 Jahreszeit beim Starten und Beenden zeigen“

**Neu in 1.2.1**
- Jede Datei in der Liste hat jetzt ein **✕** zum einzelnen Herausnehmen (mit „Rückgängig“). Läuft sie gerade oder wartet, fragt das Programm vorher und bricht nur diese eine Umwandlung ab. Die Originaldatei bleibt immer erhalten

**Neu in 1.2.0**
- **Ordner-Infos in A und B:** Noch leer: zuletzt benutzte Ordner zum Anklicken und freier Speicher der Laufwerke (auch NAS). Eingelesen: Videos, Größe, Unterordner, freier Platz, Codecs und Auflösungen als Balken, Sparpotenzial (H.264 → H.265) mit Knopf „In Warteschlange“, auffällige Dateien (0 Byte, unfertige Downloads, sehr klein, „sample“) zum Anzeigen/Löschen, neueste und größte Datei
- Knopf **„⚙ Anzeige“**: per Häkchen wählen, was gezeigt wird – gilt für A und B und bleibt gespeichert
- **Abbrechen** beim Ordner-Einlesen, Inhalt prüfen und Tiefsuche
- Auf Auto vergleicht der Abgleich nur noch Namen + Filmdatenbank (schnell). Der Bild-Abgleich heißt jetzt **„Tiefsuche“** und ist nur bei Manuell wählbar
- Helles Design: Grün, Gelb, Rot und Blau sind dunkler und gut lesbar

**Neu in 1.1.7**
- Steht eine Leiste auf „Manuell“, klappt sie mit **nochmal „Manuell“ antippen** (oder Klick auf die Überschrift) zu und wieder auf – wie alles andere
- Das Programm merkt sich, welche Leisten auf Manuell stehen, welche zu- oder aufgeklappt sind und alle gewählten Werte – auch nach dem Neustart

**Neu in 1.1.6**
- Beim Klick auf „Umwandlung starten“ klappt die **KI-Analyse automatisch zu** (nur eine kurze Zeile mit Note, Auflösung und Größe bleibt). So ist der **KI-Monitor rechts komplett zu sehen, ohne Scrollen**
- Wieder aufklappen: einfach auf „KI-Analyse“ klicken oder (wenn nichts läuft) eine Datei in der Liste anklicken

**Neu in 1.1.5**
- Das Programm merkt sich beim Beenden **alles**: Design, Einstellungen, die Dateiliste (inkl. schon fertiger Dateien) und die Abgleich-Ordner A/B samt Schutz-Häkchen. Beim nächsten Start ist alles wieder da, der Abgleich läuft automatisch neu
- Dateien, die es inzwischen nicht mehr gibt, werden beim Start einfach weggelassen

**Neu in 1.1.4**
- Steht ein alter Codec im Dateinamen (x264, H.264, AVC …), **fragt die KI vor dem Start**, ob sie ihn passend ändern soll, z. B. `…BluRay.x264-DETAiLS` zu `…BluRay.x265-DETAiLS`. Wird das Bild verkleinert, passt sie auch die Auflösung an (1080p → 720p). Der restliche Name bleibt wie im Original
- „Antwort merken“ oder unter „Ausgabe & Zeitplan“: immer fragen, immer anpassen oder nie
