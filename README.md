# Audio Stream Monitor

Dieses Service-Addon überwacht **alle HTTP/HTTPS Audio-Streams** und liest die Metadaten (Titel, Interpret, etc.) korrekt aus.

Das Monitoring funktioniert mit jedem Addon, das HTTP/HTTPS Audio-Streams abspielt.
**API-Now-Playing wird bewusst nur fuer folgende Quellen genutzt:** `plugin.audio.radiode`, `plugin.audio.radio_de_light`, `plugin.audio.tunein2017`.

Ergaenzung zum Scope:
- HTTP/HTTPS bleibt der primaere, vollstaendige Streampfad.
- Optional kann ASM auch PVR-Radio als Einstieg fuer ASM-QF zulassen. Dabei wird nur der Sendername aus Kodi uebernommen; ein QF-Hit laeuft danach durch denselben ASM-QF-/MusicBrainz-/Winner-Pfad wie bei normalen Streams.

## Features

- Optionaler PVR-Radio-Einstieg via ASM-QF
- Neues ASM-Setting `pvr_qf_enabled` (default an), sichtbar nur wenn ASM-QF installiert ist und der ASM-QF-Schalter aktiv ist
- PVR/RTSP-QF-Direktpfad ohne unpassenden ICY-HTTP-Request gegen den RTSP-Backendstream; der nachgelagerte QF-/MB-/Winner-Pfad bleibt identisch

- ✅ Universelle Unterstützung für alle HTTP/HTTPS Audio-Streams
- ✅ Automatische Erkennung von Radio- und Musik-Streams
- ✅ Auslesen von ICY-Metadaten (Icecast/Shoutcast)
- ✅ Intelligente Trennung von Artist und Title (mehrere Trennzeichen, 'von'-Format, last-separator-Variante)
- ✅ Defensiver Umgang mit numerischen ICY-Formaten: `digit-digit`-Strings wie `123 - 456` gelten als Nicht-Song; bei `MB score=0` mit numerischen Teilstrings wird API bevorzugt bzw. kein Song gesetzt
- ✅ Stationsname-Filterung: ICY-Strings, die nur den Sendernamen enthalten, werden nicht als Artist/Title übernommen
- ✅ MusicBrainz-Abgleich zur Kandidatenauswahl und Datenanreicherung (Album, AlbumDate, FirstRelease, MBID, Genre, Banddaten)
- ✅ MB-Bereinigung der Schreibweise: Artist/Title werden korrigiert wenn MB eindeutig denselben Song bestätigt (`MB_LABEL_CORRECTION_MIN_SIM=0.85`); bei komplett anderem MB-Treffer bleiben Originalwerte erhalten
- ✅ Konservative MB-Kandidatenauswahl über kombinierten Score (`MB_WINNER_MIN_SCORE=60`, `MB_WINNER_MIN_COMBINED=55.0`)
- ✅ Erweitertes Artist-Matching: CamelCase-Splitting ("DeBurgh" → "De Burgh"), Komma-Umkehr, Apostroph-Normalisierung und tokenbasierter Fallback
- ✅ Intelligente Album-Auswahl: nur Releases des gewählten Best-Recordings werden berücksichtigt; bevorzugt wird das erste passende Studioalbum (Special-/Exclusive-Editionen werden bei Gleichstand nachrangig behandelt)
- ✅ Klammern-Bereinigung im Titel vor MB-Suche: Metadaten-Tags wie "(Radio Edit)" oder "(Remastered 2011)" werden iterativ entfernt, inhaltliche Klammern wie "(Love theme)" bleiben erhalten
- ✅ radio.de- und TuneIn-Now-Playing API als priorisierte Metadaten-Quelle (vor ICY), jedoch nur fuer whitelisted Addons; TuneIn-Abfrage ueber `Describe.ashx` mit Partner-ID (korrekte `has_song`/Now-Playing-Antworten)
- ✅ Source-Policy nach Erstentscheidung: Songwechsel werden ueber eine zustandsbehaftete Quellen-Policy (`asm-qf`/`musicplayer`/`api`/`icy`) bewertet; Wechsel erfolgen nur bei belastbaren Signalen; ICY-Songwechsel werden sofort erkannt (kein Multi-Poll-Confirm, da ICY-Metadaten nur einmal pro Songwechsel ankommen)
- ✅ Aktiver ASM-QF-Lock ist strikt: bei `last_winner_source=asm-qf` beeinflusst ein reiner ICY-`StreamTitle`-Wechsel die Trigger-Entscheidung nicht
- ✅ Wenn MB-Scores aller Kandidaten = 0, bleibt bei aktivem Source-Lock die gelockte Quelle fuer Artist/Title massgeblich
- ✅ MusicPlayer als eigenstaendige Entscheidungsquelle ist per Feature-Flag vorhanden, aktuell aber standardmaessig deaktiviert (`MP_DECISION_ENABLED=false`); der MusicPlayer-Fallback ohne ICY/API laeuft nur wenn `_is_mp_decision_active()` greift (Flag oder verlaessliches Stationsprofil)
- ✅ Lernende Senderprofile pro Station (persistiert als JSON): Confidence, dominante Quellenfamilie, API-Lag und adaptive Policy-Gewichte
- ✅ SQLite-Datenbank: bestätigte Songs als LRU-Cache (bis 200 pro Sender), Tageszaehler und sender-spezifische Generic-Keywords (Jingles/Stationsinfos) zur Filterung nicht-songartiger ICY-Blöcke
- ✅ Gemeinsame Verified-Source-DB in `addon_data/service.audio.stream.monitor/song_data.db`: ASM und `service.audio.stream.monitor.qf` teilen verifizierte Senderquellen (`verified_station_sources`)
- ✅ Song-DB-Persistenz nur fuer MB-verifizierte Songs (MBID erforderlich)
- ✅ Recount-Schutz: gleicher Song pro Sender wird innerhalb von `10` Minuten nicht erneut gezaehlt (`SONG_RECOUNT_WINDOW_S`)
- ✅ Struktur-Flags aus Senderprofilen verbessern Quellbewertung: `icy_structural_generic`, `mp_absent`, `mp_noise`
- ✅ Startup-Bypass fuer API-only-Sender: initialer Song-Block wird aufgehoben, wenn API stabil liefert und ICY/MusicPlayer keine belastbaren Songs liefern
- ✅ `RadioMonitor.ApiNowPlaying` wird periodisch aktualisiert (auch ohne StreamTitle-Wechsel)
- ✅ API-Song-Properties werden erst nach stabilem Start (Kodi-Buffering vorbei) befuellt; Logo bleibt weiterhin sofort. `RadioMonitor.Station` kann bereits frueh aus `icy-name` gesetzt werden
- ✅ Station-ID direkt aus Logo-URL: kein Fehlmatching mehr bei abweichenden ICY-Namen (z.B. NRJ CLUBBIN → ENERGY Clubbin')
- ✅ Stationsname via radio.de Details-API wenn Station-ID aus Logo bekannt
- ✅ MusicPlayer-Fallback fuer Streams ohne ICY und ohne verfuegbare API-Basis (z.B. AzuraCast, Ampache): erkennt Titelwechsel bei Live-Streams, verarbeitet Metadaten via MusicBrainz (wenn `_is_mp_decision_active()` aktiv ist)
- ✅ Logo-Update bei Titelwechsel: AzuraCast-Streams liefern pro Song ein anderes Album-Cover
- ✅ Song-Timeout: Properties werden automatisch gelöscht wenn der Song abgelaufen ist (MB-Songlänge minus `SONG_TIMEOUT_EARLY_CLEAR_S`; wenn keine MB-Songlänge vorliegt: Fallback 4 min) – verhindert veraltete Metadaten bei Sendern ohne Titelwechsel-Signal
- ✅ Debug-Properties für Timeout-Validierung: MB-Songdauer und Live-Countdown als Window-Properties sichtbar
- ✅ Sofortiges Löschen der Labels bei Stop/Ende (Player-Callbacks)
- ✅ Streamwechsel wird abgefangen: Labels werden vor Neubefuellung zuerst geloescht
- ✅ Addon-Settings: Bullet-Punkt (an/aus + Farbe aus Skin-Farbpalette) und optionale Deaktivierung der DB/JSON-Persistenz
- ✅ Addon-Setting fuer ASM-QF Integration (default aus): bei Aktivierung wird `service.audio.stream.monitor.qf` bei Bedarf automatisch per `InstallAddon(...)` angefordert
- ✅ ASM↔ASM-QF Request/Response-Pfad: ASM sendet zyklisch den bereinigten Sendernamen (`RadioMonitor.QF.Request.Station`) und verarbeitet die Antwort (`RadioMonitor.QF.Response.*`) als Skin-Label `RadioMonitor.QF.Result`
- ✅ Source-Proof fuer API-Stationsnamen: radio.de/TuneIn-Namen werden nur autoritativ gesetzt, wenn der Addon-Start fuer dieselbe Quelle verifiziert ist (Plugin-Start, keine reine URL/Logo-Heuristik)
- ✅ Stabile QF-Request-Station pro Stream-Session: erste valide Station wird als Anchor gehalten; spaeterer Name-Drift wird fuer QF-Requests blockiert bis zum echten Streamwechsel
- ✅ Verbindlicher ASM↔ASM-QF Laufzeitvertrag: jede `RadioMonitor.QF.Request.Id` wird mit genau einer terminalen Response abgeschlossen (`hit`/`no_hit`/`resolve_error`/`error`/`timeout`/`superseded`/`cancelled`)
- ✅ Supersede ohne Response ist unzulaessig: auch ueberholte Requests muessen als `superseded` oder `cancelled` beantwortet werden, damit ASM nicht bis `QF_NO_RESPONSE_FALLBACK_S` im no-response-Wartefenster bleibt
- ✅ `RadioMonitor.Artist` (Artist-Slideshow-Trigger) wird nur gesetzt, wenn die MusicBrainz-ID bereits vorliegt; Anzeige-Properties (`ArtistDisplay`, `Title`, ...) werden unabhaengig davon sofort gesetzt. Ohne MBID bleibt das Artist-Slideshow-Bild beim letzten Interpreten
- ✅ ASM-QF-Einstellung nur sichtbar/aktiv, wenn das Addon `service.audio.stream.monitor.qf` verfuegbar ist
- ✅ QF-Rohdaten werden im QF-Pfad fuer Trigger/Songwechsel 1:1 genutzt (keine pre_mb-Sanitizer vor dem MB-Postcheck)
- ✅ QF-Paarwechsel im aktiven QF-Lock wird robust erkannt; als Trigger-Anker dient bei kurzen Poll-Races auch das zuletzt gelatchte frische Hit-Paar
- ✅ `RadioMonitor.SourceDetail` bleibt im QF-ICY-Pfad nachvollziehbar (`asm-qf_icy`, bei MB-Swap `asm-qf_icy_swapped`)
- ✅ QF-`no_hit` wird im autoritativen QF-Zustand kurz gepuffert (`QF_NO_HIT_HOLD_S=8s`), damit transiente Responses keine kurzen Label-Leerungen verursachen
- ✅ Metadata-Loop bewertet QF auch ohne neuen ICY-Block weiter (`last_winner_source=asm-qf`), damit spaet eintreffende QF-Hits im selben Stream sauber angewendet werden
- ✅ QF-Label-Fuehrung ist paar-atomar: im `asm-qf*`-Pfad werden `Artist`/`Title` nur gemeinsam gehalten; unvollstaendige Paare loeschen beide Felder
- ✅ Zentrales QF-Diagnose-Logging: `ASM-QF DIAG event=...` mit stabilen Feldern (`fresh_reason`, `gap_source`, `gap_s`, `hold_*`) zur Flapping-/Race-Analyse
- ✅ Bekannter Timing-Effekt im Diagnosemodus: bei langsam terminalen QF-Responses kann um `QF_NO_RESPONSE_FALLBACK_S` (~25s) kurz `stale_response` auftreten; siehe `ASM-QF DIAG event=non_fresh`
- ✅ QF-Degrade-Modus zentral fuer Ausfallfaelle: bei langem No-Response nach `QF_NO_RESPONSE_DEGRADE_S` (10 min) oder bei anhaltenden frischen externen `error`-Responses nach `QF_ERROR_FALLBACK_S` (30s) faellt ASM auf die Standard-Quellengruppe zurueck; der Degrade-Zustand wird pro Sender in `song_data.db` gemerkt, beim naechsten Start derselben Station sofort wieder angewandt und QF dann nur noch alle `QF_DEGRADE_PROBE_INTERVAL_S` (3 min) per Probe-Request geprueft. Bei frischer brauchbarer QF-Response wird der persistierte Degrade-Hinweis automatisch geloescht.
- ✅ ICY-Rohdaten-Fallback: bei MB-Score=0 und fehlendem API werden Artist/Title direkt aus dem ICY-Split übernommen (z.B. DJ-Sets, Radiosendungen)

## Verfügbare Window Properties

Das Service-Addon setzt folgende Properties, die in der Kodi-Skin verwendet werden können:

| Property                        | Beschreibung | Beispiel |
|---------------------------------|--------------|----------|
| `RadioMonitor.Playing`          | "true" wenn Radio läuft | true |
| `RadioMonitor.Station`          | Name des Radiosenders | "Bayern 3" |
| `RadioMonitor.Title`            | Aktueller Song-Titel | "Bohemian Rhapsody" |
| `RadioMonitor.ArtistDisplay`    | Aktueller Interpret – mit konfiguriertem Bullet-Präfix (für Skin-Anzeige) | "• Queen" |
| `RadioMonitor.ArtistMBID`       | MusicBrainz Artist-ID | "0383dadf-2a4e-4d10-a46a-e9e041da8eb3" |
| `RadioMonitor.MBID`             | veraltet, nur für Artist Slideshow: immer identisch mit `ArtistMBID` (gleiche Setz-/Leer-Regeln) | "0383dadf-2a4e-4d10-a46a-e9e041da8eb3" |
| `RadioMonitor.Album`            | Album (via MusicBrainz) | "A Night at the Opera" |
| `RadioMonitor.AlbumDate`        | Erscheinungsjahr des Albums | "1975" |
| `RadioMonitor.FirstRelease`     | Jahr der Erstveröffentlichung des Songs | "1975" |
| `RadioMonitor.StreamTitle`      | Vollständiger StreamTitle (roh) | "Queen - Bohemian Rhapsody" |
| `RadioMonitor.Source`           | Aktive Song-Quellenfamilie (`asm-qf`, `musicplayer`, `api`, `icy`) | "asm-qf" |
| `RadioMonitor.SourceDetail`     | Detailquelle des Winners (z. B. `asm-qf`, `asm-qf_icy`, `asm-qf_icy_swapped`, `icy_swapped`) | "asm-qf_icy_swapped" |
| `RadioMonitor.SourceSwapStatus` | DB-basierter Swap-Status der aktiven/staerksten Familie (`<family>:<swapped_wins>/<wins> (<share>)`) | "icy:12/40 (0.300)" |
| `RadioMonitor.Genre`            | Genre des Künstlers (via MusicBrainz) | "alternative rock" |
| `RadioMonitor.Logo`             | URL zum Senderlogo | "https://cdn.radio.de/images/broadcasts/..." |
| `RadioMonitor.BandFormed`       | Gründungsjahr (nur bei Bands) | "1995" |
| `RadioMonitor.BandMembers`      | Aktuelle Mitglieder (nur bei Bands) | "Chad Kroeger, Mike Kroeger, Ryan Peake, Daniel Adair" |
| `RadioMonitor.BandMembersFormer` | Ehemalige Mitglieder, längste Zugehörigkeit zuerst (nur bei Bands) | "John Deacon, Freddie Mercury, Barry Mitchell" |
| `RadioMonitor.BandMembersAtRelease` | Besetzung im Erscheinungsjahr des Titels (nur bei Bands und sicherem Jahr, sonst leer) | "Brian May, Roger Taylor, Freddie Mercury, John Deacon" |
| `RadioMonitor.BandMembersAtReleaseYear` | Jahr dieser Besetzung | "1975" |
| `RadioMonitor.MBDurationMs`     | Von MusicBrainz ermittelte Songdauer in Millisekunden | "175000" |
| `RadioMonitor.MBDurationS`      | Von MusicBrainz ermittelte Songdauer in Sekunden | "175" |
| `RadioMonitor.TimeoutTotal`     | Aktueller gesetzter Timeout in Sekunden | "160" |
| `RadioMonitor.TimeoutRemaining` | Verbleibende Zeit bis zum Label-Clear in Sekunden | "142" |
| `RadioMonitor.VerifiedSourceUrl` | URL der gematchten verifizierten Senderquelle (falls vorhanden) | "https://stream.example.net/live" |
| `RadioMonitor.VerifiedSourceBy` | Verifizierender Addon-Owner der Quelle | "service.audio.stream.monitor.qf" |
| `RadioMonitor.VerifiedSourceConfidence` | Confidence der verifizierten Quelle (0..1) | "0.950" |
| `RadioMonitor.QF.Enabled` | "true" wenn der ASM-QF-Settingschalter aktiviert ist, sonst "false" | "true" |
| `RadioMonitor.QF.Result` | Song-Ergebnis aus ASM-QF als "Artist - Title" (nur bei `status=hit`) | "Backstreet Boys - Quit Playing Games (With My Heart)" |
| `RadioMonitor.QF.Response.StationUsed` | 1:1-Spiegel aus `RadioMonitor.QF.Response.Meta.station_used` (leer/fehlend => Label-Clear) | "Antenne Bayern" |

Hinweis fuer Skin-Mapping:
- ASM spiegelt `RadioMonitor.QF.Response.StationUsed` direkt aus `RadioMonitor.QF.Response.Meta.station_used` (1:1; leer/fehlend = Label-Clear).
- Fallback fuer aeltere Integrationen bleibt moeglich ueber `RadioMonitor.QF.Response.Source` und/oder `RadioMonitor.QF.Response.Meta`.

Persistenz-Hinweis:
- Die zentrale SQLite `song_data.db` enthaelt neben Song-/Keyword-Daten auch senderbezogene Quellen-Statistik pro Einzelquelle (`api`/`icy`/`musicplayer`/`asm-qf`); fruehe Policy-Hints bleiben auf Quellengruppe 1 (`api`/`icy`/`musicplayer`) fokussiert.
- Fuer ASM-QF wird zusaetzlich ein senderbezogener Degrade-Status gespeichert: wenn QF fuer eine Station laenger ausfaellt, startet ASM bei der naechsten Session dieser Station direkt im Fallback auf die Standard-Quellengruppe und verwendet QF nur noch fuer Recovery-Probes.

## Verwendung in Skins

### Beispiel 1: Title anzeigen
```xml
<label>$INFO[Window(Home).Property(RadioMonitor.Title)]</label>
```

### Beispiel 2: Artist - Title
```xml
<label>$INFO[Window(Home).Property(RadioMonitor.Artist)] - $INFO[Window(Home).Property(RadioMonitor.Title)]</label>
```

### Beispiel 3: Nur wenn Radio läuft
```xml
<control type="label">
    <label>$INFO[Window(Home).Property(RadioMonitor.StreamTitle)]</label>
    <visible>String.IsEqual(Window(Home).Property(RadioMonitor.Playing),true)</visible>
</control>
```

### Beispiel 4: Sender-Name
```xml
<label>[B]$INFO[Window(Home).Property(RadioMonitor.Station)][/B]</label>
```

### Beispiel 5: MB-Dauer + Timer-Countdown (Debug)
```xml
<label>MB: $INFO[Window(Home).Property(RadioMonitor.MBDurationS)]s</label>
<label>Timer: $INFO[Window(Home).Property(RadioMonitor.TimeoutRemaining)] / $INFO[Window(Home).Property(RadioMonitor.TimeoutTotal)]s</label>
```

### Beispiel 6: Aktuelle API-Daten
```xml
<label>API: $INFO[Window(Home).Property(RadioMonitor.ApiNowPlaying)]</label>
```

### Beispiel 7: ASM-QF Song-Ergebnis
```xml
<control type="label">
    <visible>String.IsEqual(Window(Home).Property(RadioMonitor.QF.Enabled),true) + !String.IsEmpty(Window(Home).Property(RadioMonitor.QF.Result))</visible>
    <label>QF: $INFO[Window(Home).Property(RadioMonitor.QF.Result)]</label>
</control>
```

## Installation

### Empfohlene Methode: Kodinerds Repository

1. Füge die Kodinerds Repo-Quelle in Kodi hinzu: `https://repo.kodinerds.net`
2. Installiere das "Kodinerds Addon Repo" aus der ZIP-Datei.
3. Gehe zu "Aus Repository installieren" → "Kodinerds Addon Repo" → "Dienste".
4. Wähle "Audio Stream Monitor" und installiere es.

### Manuelle Installation

1. Kopiere den Ordner `service.audio.stream.monitor` in dein Kodi Addon-Verzeichnis:
   - Windows: `%APPDATA%\Kodi\addons\`
   - Linux: `~/.kodi/addons/`
   - Portable: `<Kodi-Ordner>\portable_data\addons\`

2. Starte Kodi neu. Das Service wird automatisch aktiviert und läuft im Hintergrund.

## Support

- Support-Thread (Kodinerds): https://www.kodinerds.net/thread/80816-release-audio-stream-monitor-service-addon/

## Technische Details

### ICY-Metadata
Das Addon sendet den Header `Icy-MetaData: 1` beim Stream-Abruf und parst die Metadaten kontinuierlich aus dem Stream.

Optionaler PVR-Radio-Modus:
- aktiv nur wenn `qf_enabled=true`, `pvr_qf_enabled=true` und `service.audio.stream.monitor.qf` installiert ist
- ASM setzt dann den Sendernamen aus Kodi-Feldern (`ListItem.*`, `MusicInfoTag`, `getPlayingItem()`) und sendet ihn an ASM-QF
- fuer den RTSP-Backendstream wird kein ICY-HTTP-Request ausgefuehrt; der QF-Hit wird trotzdem wie bei HTTP-Streams weiterverarbeitet

### Metadaten-Format
StreamTitle wird normalerweise im Format `Artist - Title` übertragen. Das Addon erkennt folgende Trennzeichen:
- ` - ` (Leerzeichen-Minus-Leerzeichen)
- ` – ` (EN-Dash)
- ` — ` (EM-Dash)
- ` | ` (Pipe)
- `: ` (Doppelpunkt)

Parsing-Regeln:
- Bei mehrfach vorkommendem ` - ` wird zunaechst die **last-separator-Variante** geprueft und ueber MB validiert.
- Numerische `digit-digit`-Formate (z. B. `240846 - 245425`) werden als **Nicht-Song** behandelt.
- Bei `MB score=0` und numerischen Teilstrings im ICY-Paar wird kein numerischer ICY-String als Song uebernommen.

### API-Whitelist und MB-Schwelle
- API-Now-Playing wird nur verwendet, wenn die Quelle aus einem whitelisted Addon stammt (`plugin.audio.radiode`, `plugin.audio.radio_de_light`, `plugin.audio.tunein2017`).
- Für alle anderen Quellen werden keine radio.de/TuneIn-API-Calls ausgeführt.
- Die Artist/Title-Entscheidung bleibt konservativ: MusicBrainz nutzt kombinierten Score (`MB score * artist similarity`) und akzeptiert Kandidaten erst oberhalb der Schwellen (`MB_WINNER_MIN_SCORE=60`, `MB_WINNER_MIN_COMBINED=55.0`).
- MB-Bereinigung der Schreibweise: Labels werden nur korrigiert, wenn MB denselben Song mit ausreichend hoher Aehnlichkeit bestaetigt (`MB_LABEL_CORRECTION_MIN_SIM=0.85`); bei abweichendem MB-Treffer bleiben Originalwerte erhalten.
- ASM-QF-Postcheck ist zweiphasig: pro QF-Kandidat erfolgt ein MB-`identify` fuer die Swap-Richtung und anschliessend ein MB-Recording-Score; im QF-Pfad bleibt die Korrektur auf die Paar-Richtung begrenzt (kein aggressives Umbenennen).
- Spezieller No-Song-Fall (MB-Score=0): bei aktivem Source-Lock bleibt die gelockte Quelle massgeblich; die Richtung `direkt`/`swapped` wird zentral pro Quellenfamilie aus der Historie priorisiert (`api`/`icy`/`musicplayer`/`asm-qf`). Wenn API gewechselt hat oder kein valider ICY-Kandidat vorhanden ist, wird API (ggf. `api_swapped`) uebernommen; existiert ein valides ICY-Paar und kein API, werden Artist/Title direkt aus dem ICY-Split uebernommen (bevorzugt `icy_swapped`, falls Historie/Format-Hint das nahelegt); sonst bleiben Artist/Title leer.
- Song-Historie-DB: Ein Song wird nur persistiert, wenn MB-Verifikation vorliegt (`MBID` gesetzt). Wiederholungen desselben Songs innerhalb von `10` Minuten pro Sender erhoehen den Zaehler nicht erneut.
- Shared-DB fuer verifizierte Senderquellen: Tabelle `verified_station_sources` in `song_data.db` (unter `~userdata/addon_data/service.audio.stream.monitor/`). ASM nutzt URL-Matches als Stations-Hint; ASM-QF kann in dieselbe Tabelle schreiben.

### ASM-QF Runtime-Contract (Request/Response)

- Jede von ASM gesetzte `RadioMonitor.QF.Request.Id` muss genau eine terminale Response mit derselben `RadioMonitor.QF.Response.Id` erhalten.
- Zulassige terminale Statuswerte: `hit`, `no_hit`, `resolve_error`, `error`, `timeout`, `superseded`, `cancelled`.
- Pflichtfelder pro Response: `Response.Id`, `Response.Status`, `Response.Ts`; bei `status=hit` zusaetzlich `Response.Artist`, `Response.Title`.
- `non_fresh` ist nicht automatisch ein Fehler; fuer Diagnose `ASM-QF DIAG event=non_fresh` mit `fresh_reason`, `gap_source`, `gap_s` verwenden.
- Bei langen QF-Entscheidungen kann um das no-response-Fenster (`QF_NO_RESPONSE_FALLBACK_S`) kurz `fresh_reason=stale_response` auftreten; das ist ein Timing-Signal fuer die QF-Kette und kein DB-Vertragsbruch.

### Source-Policy und Senderprofile
- Quellenwechsel werden ueber `SourcePolicy` mit Zustandsfenster (Validitaet, Generic-Rate, Churn, Agreement, Lead-Errors) bewertet.
- Pro Station lernt das Addon ein Profil (`station_profiles/*.json`) und uebergibt dieses als Policy-Profil an die Laufzeit.
- Bei ausreichend hoher Profil-Confidence werden `weights`, `switch_margin` und `single_confirm_polls` adaptiv gesetzt.
- DB-basierte Swap-Historie (`swapped_wins`) wird zentral pro Quellenfamilie ausgewertet (`api`/`icy`/`musicplayer`/`asm-qf`): fruehe Hints laufen ueber `prefer_swapped_early`, profilbasierte ueber `prefer_swapped`.
- Struktur-Flags werden aus EMA-Metriken abgeleitet:
  - `icy_structural_generic` bei hoher ICY-Generic-Rate (>= `0.90`)
  - `mp_absent` bei sehr niedriger MusicPlayer-Song-Rate (<= `0.05`)
  - `mp_noise` bei hoher MP-Zustandsfluktuation (Flip-Rate >= `0.30` bei niedriger MP-Zuverlaessigkeit <= `0.25`)
- Startup-Sonderfall API-only: Der initiale Generic-Programmblock wird aufgehoben, wenn API mindestens `3` stabile Polls dasselbe Song-Paar liefert und ICY/MP keine verwertbaren Song-Paare liefern.

### Modulstruktur

| Modul | Inhalt |
|-------|--------|
| `metadata.py` | Metadaten-Parsing & Normalisierung, ICY-Extraktion, Artist-Varianten, Generik-Filter |
| `service.py` | PlayerMonitor, RadioMonitor, Service-Steuerung, Property-Management |
| `musicbrainz.py` | Alle MusicBrainz-API-Funktionen, Album-Auswahl, Artist-Info |
| `radiode.py` | radio.de API: Titel-Parser und Now-Playing-Abfrage |
| `tunein.py` | TuneIn API: Station-ID-Erkennung, Titel-Parser und Now-Playing-Abfrage |
| `constants.py` | API-URLs, Property-Namen (_P), Timeouts, Regex |
| `source_policy.py` | Zustandsbasierte Quellenbewertung und Trigger-Entscheidung (`asm-qf`/`musicplayer`/`api`/`icy`) |
| `station_profiles.py` | Persistente Senderprofile (EMA-Lernen), Policy-Profilableitung und Rollenerkennung (`mp_noise`, `mp_absent`, `icy_structural_generic`) |
| `song_db.py` | SQLite-Datenbank: MB-verifizierte Songs (LRU + Tageszaehler + 10-Minuten-Recount-Schutz), sender-spezifische Generic-Keywords und gemeinsame Tabelle `verified_station_sources` |
| `skin_colors.py` | Liest Farbdefinitionen des aktiven Skins und aktualisiert das Farb-Dropdown in `resources/settings.xml` (in-place) |
| `logger.py` | Logging-Wrapper (log_debug/info/warning/error) |
| `cache.py` | Thread-safe MusicBrainz-Cache mit TTL |
| `api_client.py` | HTTP-Client mit Retry und Exponential-Backoff |

### Performance
- Überprüft alle 2 Sekunden, ob ein Stream läuft
- Metadaten-Parsing läuft in separatem Thread
- Minimaler CPU-/Speicher-Verbrauch

## Debugging

### Live-Diagnosefenster

Das Diagnosefenster zeigt den aktuellen Kodi-Laufzeitzustand: Wiedergabe, Sender,
erkannte Artist-/Titelwerte, aktive Quelle samt Detailquelle, ICY- und API-Werte,
ASM-QF-Status sowie Analyse-Winner und letztes Analyseereignis. Es liest die
`RadioMonitor.*`-Window-Properties live; leere Werte bedeuten, dass die jeweilige
Property aktuell nicht gesetzt ist.

Aufruf aus den Add-on-Einstellungen: **Audio Stream Monitor → Live-Diagnose öffnen**.
Alternativ als Kodi-Befehl:

```text
RunScript(special://home/addons/service.audio.stream.monitor/default.py,show_diagnostics)
```

Das Fenster belegt 80 % der Bildschirmbreite und -höhe.

Das Addon schreibt wichtige Ereignisse (z.B. Songwechsel) standardmäßig in die `kodi.log`. Für eine detaillierte Analyse, insbesondere bei Problemen mit der Titelerkennung, sollte das Debug-Logging in Kodi aktiviert werden.

1. **Log-Datei ansehen:** Die `kodi.log` befindet sich typischerweise unter:
   - Windows (normal): `%APPDATA%\Kodi\temp\kodi.log`
   - Windows (portable): `<Kodi-Ordner>\portable_data\temp\kodi.log`
   - Linux: `~/.kodi/temp/kodi.log`
2. **Suche nach:** `[Audio Stream Monitor]`
   - Fuer QF-Diagnose zusaetzlich nach `ASM-QF DIAG` filtern.
3. **Für detaillierte Logs:** Aktiviere "Debug-Logging" in Kodi unter `Einstellungen → System → Logging`.

## Kompatibilität

- Kodi 19 (Matrix) und höher
- Alle Plattformen (Windows, Linux, Android, etc.)
- Getestet mit: radio.de, radio.de light, TuneIn, Mother Earth Radio (AzuraCast), Intergalactic, I Love Music, Ampache

## Bekannte Limitierungen

- PVR-Radio ist kein allgemeiner zusaetzlicher Metadatenpfad: der Modus dient nur als Sendernamen-Einstieg fuer ASM-QF. Ohne brauchbaren ASM-QF-Hit bleiben nur die ueblichen Fallback-Daten sichtbar.
- `RadioMonitor.ArtistMBID` haengt auch im PVR-QF-Pfad ausschliesslich vom MusicBrainz-Match des QF-Ergebnisses ab. Nicht-songartige QF-Hits liefern daher bewusst keine MBID.

- Nicht alle Radio-Streams senden ICY-Metadaten; für diese Streams greift entweder die API (nur whitelisted Addons: radio.de/radio.de light/TuneIn) oder der MusicPlayer-Fallback
- Manche Sender senden nur Sender-/Promo-Text statt Interpret/Titel. In solchen Faellen bleiben Artist/Title leer; Station und StreamTitle bleiben fuer die Anzeige erhalten.
- Einige TuneIn-Sender aktivieren kein Now-Playing (`has_song=False`); fuer diese Sender liefert die TuneIn-API keinen Songtitel – das Addon faellt auf ICY-Metadaten oder MusicPlayer zurueck.
- Bei verschlüsselten Streams (HTTPS) können manche Server keine ICY-Metadaten liefern
- Künstler ohne Einträge in fanart.tv oder theaudiodb liefern keine Hintergrundbilder für Artist Slideshow

## Lizenz

MIT License - siehe LICENSE.txt

## Danksagung

Dieses Addon wurde ursprünglich für das "Radio.de light" Addon von Publish3r entwickelt und zu einem universellen Service für alle Audio-Streams erweitert.
