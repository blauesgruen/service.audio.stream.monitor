# AGENTS.md

## Mission und Scope
- Dieses Repo ist ein Kodi-Service-Addon (`addon.xml`, `<extension point="xbmc.service" library="service.py"/>`), kein CLI/Server-Projekt.
- Ziel ist stabile `RadioMonitor.*` Window-Properties fuer Skins/Addons bei HTTP/HTTPS-Audio-Streams.
- API-Now-Playing ist absichtlich auf whitelisted Quellen begrenzt (`plugin.audio.radiode`, `plugin.audio.radio_de_light`, `plugin.audio.tunein2017`; siehe `constants.py`).

## Architektur (zuerst lesen)
- `service.py`: Orchestrator (`RadioMonitor`, `PlayerMonitor`), Worker-Start/Stop, Fallback-Kette, Property-Setzen/Clearing.
- `metadata.py`: ICY-Parsing (`StreamTitle`), Separator-/"von"-Logik, Generic-Filter.
- `source_policy.py` + `station_profiles.py`: zustandsbasierte Quellenwahl + lernende Stationsprofile (EMA).
- `song_db.py`: SQLite fuer bestaetigte Songs, Generic-Keywords, `verified_station_sources` Shared-Contract.
- `musicbrainz.py`: MB-Matching/Anreicherung; nutzt harte Schwellen statt aggressiver Umbenennung.

## Kritische Laufzeit-Invarianten
- Property-Reihenfolge nicht brechen: Title > Album > `ArtistMBID` > `Artist` (AS-Trigger), Details in `TECHNISCHE_DOKUMENTATION.md`.
- Regel AS-Trigger: `RadioMonitor.Artist` + `ArtistMBID` + Legacy-`MBID` zeigen den letzten echten Song (oder sind leer). Schreiben nur ueber `set_artist_trigger(artist, mbid)`, Leeren ueber `_clear_artist_trigger(reason)`.
  1. Neuer Song MIT MBID -> erst MBID, dann Artist (nur bei Aenderung).
  2. Neuer Song OHNE MBID -> Artist + MBID leeren, wenn noch ein anderer Interpret steht (gleicher Interpret bleibt). Anzeige (`ArtistDisplay`, `Title`) laeuft unabhaengig weiter; Artist wird nie ohne MBID gesetzt.
  3. MB-Retry findet MBID -> wie 1.
  4. Werbung/Nicht-Song (Status-Erkennung, no-usable-metadata, QF-authoritative "kein Song", MusicPlayer ohne Artist, paar-atomarer asm-qf-Clear, Domain-Interpret wie `google.de - ...` oder Werbe-Jingle wie `Kurze Werbepause - ...` (Pre-MB-Grund `ad_text`), auch aus ASM-QF: `_is_ad_artist`) -> Trigger unveraendert, nur Anzeige leeren. Werbung startet keinen Retry und wird nicht als letzter echter Song gemerkt; danach greift Regel 6 (`_non_song_active`). Ein laufender MB-Retry fuer den letzten echten Song laeuft weiter.
  5. Song-Timeout und Songende-Detektor -> Trigger unveraendert, nur Anzeige leeren; der naechste Song entscheidet.
  6. Derselbe Song kommt nach Werbung/Timeout zurueck (Anzeige war leer, gleicher Quell-Schluessel `_real_song_key`: ICY-Text bzw. QF-/MP-Paar) -> kein neuer Song: gespeichertes Ergebnis (`_last_real_song`) wiederverwenden, kein `parse_stream_title`/MB-Lookup, kein Retry, kein neuer Trigger. API-Gewinner werden nicht gemerkt. `clear_properties()` verwirft den gemerkten Song.
  Stream-Wechsel/Stop (`clear_properties()`) loeschen alles. "Ist ein Song sichtbar?" immer ueber `ArtistDisplay` pruefen, nicht ueber `Artist`.
- MusicBrainz: alle Requests laufen ueber `_mb_client` mit zentraler Drosselung (`MB_MIN_REQUEST_INTERVAL_S`, `APIClient._wait_for_rate_limit`). Ist seit Songstart eine MB-Anfrage an 503/429/Timeout gescheitert (`notifier.musicbrainz_failed_since_mark()`, Reset per `musicbrainz_failure_mark_reset()` beim Songwechsel in ICY/API/MusicPlayer und vor jedem Retry-Versuch; eine spaetere fehlerfreie Anfrage z. B. `icy_swapped` hebt das nicht auf) und fehlt die MBID, plant `_maybe_schedule_mb_retry` hoechstens einen Retry-Lauf pro Song (`MB_RETRY_DELAYS_S`); Abbruch bei Song-/Stream-Wechsel, Treffer nur oberhalb `MB_LABEL_CORRECTION_MIN_SIM`.
- MB-False-Positive-Schutz (Grundsatz: im Zweifel keine MBID): jeder MB-Kandidat aus jedem Suchpfad (Artist-Varianten inkl. `first-artist`, Titel-only-Fallback, MB-Retry) muss `musicbrainz._mb_accept_candidate()` bestehen: Titel-Aehnlichkeit >= `MB_LABEL_CORRECTION_MIN_SIM` (ohne Zusaetze wie `(Radio Edit)`/`- Acoustic`), JEDER Stream-Interpret im Artist-Credit (oder der ganze Name als ein Credit, z. B. `Simon & Garfunkel`), MBID = Credit des ersten Stream-Interpreten. Fallback ohne Artist-Filter liefert nur mit passendem Artist-Hinweis eine MBID. Verwerfungen: Log `MB-Kandidat verworfen: grund=...`. Keine lockereren Schwellen fuer Retry/Fallback.
- Gelernte Generic-Keywords kuerzer als `GENERIC_KEYWORD_MIN_LEN` werden weder gelernt (`record_string_candidates`) noch genutzt (`get_generic_strings`), sonst verwirft der Substring-Abgleich echte Songs mit kurzen Titeln.
- Pre-MB-Filter zentral ueber `pre_mb_policy.sanitize_pair_for_pre_mb_with_reason` / `RadioMonitor._pre_mb_check`; verworfene Paare werden mit Grund geloggt (`Pre-MB verworfen: ... grund=...`). Neue Filter dort mit eigenem Grund-Code ergaenzen.
- Bei Streamwechsel/Stop immer erst alte Labels loeschen (`_handle_stream_transition`, `clear_properties`).
- MB-Korrektur nur bei hoher Aehnlichkeit (`MB_LABEL_CORRECTION_MIN_SIM`), sonst Quellwerte behalten.
- Numerische ICY-Paare (z. B. `123 - 456`) als Nicht-Song behandeln (`NUMERIC_ID_PATTERN`).
- `self._persist_data` gate't DB/Profile-Schreibzugriffe (u. a. `song_data.db`, `station_profiles`); Analyse-Events (`analysis_events.jsonl`) sind davon nicht betroffen.
- API-Stationsnamen (radio.de/TuneIn) nur autoritativ setzen, wenn Source-Proof aus verifiziertem Plugin-Start vorliegt; URL/Logo-Heuristiken allein duerfen keinen Source-Proof erzeugen.
- ASM-QF `no_hit` ist im autoritativen QF-Zustand kurz gepuffert (`QF_NO_HIT_HOLD_S` in `service.py`): transientes `no_hit` darf Artist/Title nicht sofort leeren.
- Frische QF-Hits werden als Paar-Anker gelatcht (`_last_qf_fresh_hit_pair`), damit kurze Poll-Races keinen QF-Wechsel-Trigger verlieren.
- Bei `last_winner_source=asm-qf` muss die Quellenauswertung auch ohne neuen ICY-Block laufen (kein starres `meta_length>0`-Gate).
- Im `asm-qf*`-Pfad Artist/Title nur paar-atomar behandeln: bei unvollstaendigem Paar beide Felder (`Artist`/`ArtistDisplay`/`Title`) gemeinsam loeschen.
- QF-Rohpaar fuer Trigger/Songwechsel 1:1 fuehren (aus `QF.Response.Artist/Title`), nicht vorzeitig durch pre_mb-Sanitizer filtern.
- QF-Diagnose-Logs laufen zentral ueber `ASM-QF DIAG event=...` (key=value); neue QF-Logs nicht als freie Textlogs duplizieren.
- QF-Request/Response-Vertrag einhalten: jede `RadioMonitor.QF.Request.Id` braucht genau eine terminale `RadioMonitor.QF.Response.Id` (auch `superseded`/`cancelled`/`error`/`no_hit`). Kein stilles Verwerfen.
- `RadioMonitor.QF.Request.Station` innerhalb derselben Stream-Session stabil halten (Session-Anchor); Namensvarianten ohne echten Streamwechsel duerfen keinen QF-Request-Stationwechsel ausloesen.

## Datenfluss und Fallbacks (entscheidend)
- Primaer ICY (`metadata_worker`) -> MB-Winner + `SourcePolicy.decide_trigger(...)`.
- Wenn kein `icy-metaint`: API-Fallback nur fuer whitelisted Quellen (`api_metadata_worker`).
- Wenn weder ICY noch API-Basis: MusicPlayer-Fallback (`_musicplayer_metadata_fallback`).
- Optionaler externer QF-Pfad: Request/Response via Window-Properties `RadioMonitor.QF.*`; QF kann im Lock autoritativ sein.
- Supersede-Regel: wird ein laufender QF-Request intern ueberholt, muss die alte Request-ID explizit mit terminalem Status beantwortet werden, sonst bleibt ASM bis `QF_NO_RESPONSE_FALLBACK_S` im no-response-Wartefenster.
- Aktiver ASM-QF-Lock: reiner ICY-`StreamTitle`-Wechsel triggert keinen Quellenwechsel; QF-Paarwechsel darf im Lock auch ohne strikten `fresh`-Request-ID-Match erkannt werden.
- QF-Prefill fuer Skin-Kompatibilitaet: bei QF-`hit` werden nur `RadioMonitor.ArtistDisplay` und `Title` frueh gesetzt (`set_artist_trigger(artist, '')`). `RadioMonitor.Artist` (AS-Trigger) wird erst nach der MB-Aufloesung und nur mit MBID geschrieben, nachdem `ArtistMBID` + Legacy-`RadioMonitor.MBID` gesetzt sind. Ein Prefill mit neuem Interpreten leert den alten Trigger (Regel 2), beim gleichen Interpreten bleibt er stehen.
- ASM-QF wird nur genutzt, wenn das Addon `service.audio.stream.monitor.qf` installiert UND aktiviert ist (`_qf_addon_state()` == `enabled` per JSON-RPC `Addons.GetAddonDetails`; `_qf_enabled` = Setting UND aktiviert). Nicht installiert und deaktiviert werden gleich behandelt: QF aus, keine QF-Requests, ASM laeuft ueber ICY + MusicBrainz. Geprueft wird beim Settings-Laden, bei jedem neuen Stream und im QF-Tick. `InstallAddon` + Popup nur bei `missing`, nie bei `disabled`. Das Setting `qf_enabled` ist ohne aktiviertes QF-Addon ausgeblendet (`System.AddonIsEnabled`).
- Winner-Detailquelle sichtbar halten: bei QF-ICY-Pfad `SourceDetail=asm-qf_icy`, bei sicherem MB-Swap `asm-qf_icy_swapped`.
- Bei aktivem QF-no-hit-hold werden Trigger/Clears defensiv geparkt (`hold_park_trigger`, `hold_skip_no_usable_clear`), Song-Ende-Signale (Detektor/Timeout) bleiben davon unberuehrt.

## Integrationen und Vertraege
- TuneIn: nur `Describe.ashx` mit `partnerId=HyzqumNX` (`tunein.py`), `has_song=False` ist harter No-Song-Exit.
- radio.de: Slug/Details/Now-Playing ueber `radiode.py`; bei bekanntem Slug kein unsicherer Such-Fallback.
- Shared DB Vertrag mit ASM-QF: `docs/00_ueberblick/ASM_QF_SHARED_DB_CONTRACT.md` (`verified_station_sources`).
- Song-Historie UI-Action: `RunScript(.../default.py,show_song_history)` aus `resources/settings.xml`.

## Dev-Workflow (repo-spezifisch)
- Es gibt keine lokale Test-Suite/Build-Pipeline im Repo; Validierung erfolgt zur Laufzeit in Kodi.
- Haupt-Debugquelle ist `kodi.log`, filter auf `[Audio Stream Monitor]` (Marker in `TECHNISCHE_DOKUMENTATION.md`, Abschnitt Debugging-Playbook).
- Fuer QF-Timing/Freshness zusaetzlich auf `ASM-QF DIAG` filtern (`event=non_fresh`, `fresh_reason`, `gap_source`, `gap_s`, `event=hold_*`).
- Bei Timing-/Flapping-Problemen zuerst Konstanten in `constants.py` anpassen (`PLAYER_BUFFER_*`, `API_*_INTERVAL_S`, `SONG_TIMEOUT_*`, `SONG_END_*`).
- Nach Aenderungen an Settings/Properties immer prüfen: Skin-Kompatibilitaet (`Artist` vs `ArtistDisplay`) und stale-label Verhalten bei Stop/URL-Wechsel.

## Aenderungs-Checkliste fuer Agents
- Betroffene Quelle klar benennen (`asm-qf`/`musicplayer`/`api`/`icy`) und Triggergrund dokumentieren.
- Sicherstellen, dass `source_policy` + Stationsprofil-Hints zusammenpassen (keine isolated Logik in `service.py` duplizieren).
- Bei DB-Aenderungen Migration in `SongDatabase._migrate()` mitdenken.
- Keine neuen API-Calls fuer nicht-whitelisted Quellen einbauen.
- Bei neuen Properties: in `constants.py` (`PropertyNames`) aufnehmen und in `clear_properties()` konsequent loeschen.
- Nutzer-Meldungen ausserhalb des Logs nur ueber `notifier.py`: Diagnose-Zeilen per `notifier.diagnostic()`, Popups per `notifier.popup()` bzw. fachlicher Funktion (gedrosselt, Setting `show_notifications`; `force=True` nur fuer echte Konfigurationsfehler). Kein direktes `xbmcgui.Dialog().notification` im Service.

