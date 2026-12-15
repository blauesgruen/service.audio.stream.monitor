"""
Zentrale Nutzer-Meldungen ausserhalb des Logs.

Zwei Kanaele:
- diagnostic(): Zeile in der Aktivitaetsliste des Live-Diagnosefensters
  (Service registriert die Liste per register_activity_sink()).
- popup(): Kodi-Benachrichtigung, pro Schluessel gedrosselt. Abschaltbar ueber
  das Setting `show_notifications` (vom Service per configure() uebergeben).
  Konfigurationsfehler (force=True) ignorieren den Schalter, bleiben aber gedrosselt.

Fachliche Meldungen (MusicBrainz, ASM-QF, Datenbank, Update) sind hier als
Funktionen gebuendelt, damit Aufrufer keine Texte/Drosselung selbst verwalten.
"""
import os
import threading
import time

import xbmcgui

from api_client import classify_http_error
from constants import ADDON, ADDON_NAME
from logger import log_debug, log_warning

# Aufeinanderfolgende fehlgeschlagene MusicBrainz-Anfragen bis zum Popup
MB_FAILURE_POPUP_THRESHOLD = 5
# Mindestabstand gleicher Popups
DEFAULT_POPUP_INTERVAL_S = 3600.0
# Mindestabstand gleicher Diagnose-Zeilen fuer Konfigurationsfehler
CONFIG_DIAGNOSTIC_INTERVAL_S = 600.0
POPUP_DISPLAY_MS = 6000
VERSION_MARKER_FILENAME = 'last_version.txt'

# Lokalisierte Popup-Texte (strings.po)
STR_MB_UNAVAILABLE = 32061
STR_QF_MISSING = 32062
STR_DB_UNUSABLE = 32063
STR_UPDATED = 32064
# Lokalisierte Diagnose-Texte
STR_DIAG_MB_UNREACHABLE = 32065
STR_DIAG_MB_STREAK = 32066
STR_DIAG_MB_RECOVERED = 32067
STR_DIAG_AD_DETECTED = 32068
STR_REASON_TIMEOUT = 32069
STR_REASON_ERROR = 32070

_lock = threading.Lock()
_show_notifications = True
_activity_sink = None
_last_popup_ts = {}
_last_diagnostic = {}
_mb_failure_streak = 0
_mb_outage_reported = False
# Seit der letzten Markierung (Songstart/Retry) ist eine MB-Anfrage mit 503/429/Timeout gescheitert
_mb_server_failed_since_mark = False


def configure(show_notifications=True):
    """Vom Service beim Laden/Aendern der Einstellungen aufgerufen."""
    global _show_notifications
    _show_notifications = bool(show_notifications)


def register_activity_sink(callback):
    """Service registriert hier seine Diagnose-Aktivitaetsliste (callable(text))."""
    global _activity_sink
    _activity_sink = callback


def _text(string_id, *args):
    try:
        text = ADDON.getLocalizedString(int(string_id))
    except Exception:
        text = ''
    if text and args:
        try:
            return text % args
        except Exception:
            return text
    return text or ''


def _throttled(store, key, min_interval_s, value=None):
    """True, wenn `key` innerhalb von `min_interval_s` (mit gleichem `value`) schon gemeldet wurde."""
    now = time.time()
    with _lock:
        last = store.get(key)
        if last and (now - last[0]) < float(min_interval_s) and last[1] == value:
            return True
        store[key] = (now, value)
    return False


def diagnostic(text, dedupe_key=None, min_interval_s=0.0):
    """Zeile in die Diagnose-Aktivitaetsliste schreiben (optional gedrosselt)."""
    message = str(text or '').strip()
    if not message or _activity_sink is None:
        return
    if dedupe_key and _throttled(_last_diagnostic, dedupe_key, min_interval_s, message):
        return
    try:
        _activity_sink(f"{time.strftime('%H:%M:%S')}  {message}")
    except Exception as exc:
        log_debug(f"notifier: Diagnose-Zeile fehlgeschlagen: {exc}")


def diagnostic_localized(string_id, *args, dedupe_key=None, min_interval_s=0.0):
    """Wie diagnostic(), aber mit lokalisiertem Text aus strings.po."""
    diagnostic(_text(string_id, *args), dedupe_key=dedupe_key, min_interval_s=min_interval_s)


def popup(key, string_id, *args, force=False, error=False, info=False,
          min_interval_s=DEFAULT_POPUP_INTERVAL_S):
    """
    Kodi-Benachrichtigung, pro `key` hoechstens alle `min_interval_s` Sekunden.
    force=True: ignoriert den Setting-Schalter (echte Konfigurationsfehler).
    Symbol: error=True -> Fehler, info=True -> Info (reine Hinweise), sonst Warnung.
    """
    if not force and not _show_notifications:
        return False
    text = _text(string_id, *args)
    if not text or _throttled(_last_popup_ts, key, min_interval_s):
        return False
    try:
        if error:
            icon = xbmcgui.NOTIFICATION_ERROR
        elif info:
            icon = xbmcgui.NOTIFICATION_INFO
        else:
            icon = xbmcgui.NOTIFICATION_WARNING
        xbmcgui.Dialog().notification(ADDON_NAME, text, icon, POPUP_DISPLAY_MS)
        return True
    except Exception as exc:
        log_warning(f"Benachrichtigung fehlgeschlagen ({key}): {exc}")
        return False


def _reason_text(exc):
    kind = classify_http_error(exc)
    if kind == 'timeout':
        return _text(STR_REASON_TIMEOUT)
    return kind or _text(STR_REASON_ERROR)


def advertisement_detected(artist):
    """Werbung statt Song erkannt (Interpret sieht wie Domain aus)."""
    diagnostic_localized(STR_DIAG_AD_DETECTED, artist, dedupe_key='ad', min_interval_s=60)


def musicbrainz_result(ok, exc=None):
    """
    Meldet das Ergebnis einer MusicBrainz-Suchanfrage.
    Diagnose-Zeile beim ersten Fehler einer Serie, Popup nach
    MB_FAILURE_POPUP_THRESHOLD Fehlern in Folge, Entwarnung nach einem Ausfall.
    """
    global _mb_failure_streak, _mb_outage_reported, _mb_server_failed_since_mark
    with _lock:
        if ok:
            recovered = _mb_outage_reported
            _mb_failure_streak = 0
            _mb_outage_reported = False
        else:
            _mb_failure_streak += 1
            if classify_http_error(exc):
                _mb_server_failed_since_mark = True
            streak = _mb_failure_streak
            reached = streak == MB_FAILURE_POPUP_THRESHOLD
            if reached:
                _mb_outage_reported = True
    if ok:
        if recovered:
            diagnostic_localized(STR_DIAG_MB_RECOVERED)
        return
    reason = _reason_text(exc)
    if streak == 1:
        diagnostic_localized(STR_DIAG_MB_UNREACHABLE, reason)
    if reached:
        diagnostic_localized(STR_DIAG_MB_STREAK, streak, reason)
        popup('musicbrainz_outage', STR_MB_UNAVAILABLE)


def musicbrainz_unavailable():
    """True, wenn die letzte MusicBrainz-Suchanfrage am Server gescheitert ist (503/429/Timeout/Fehler)."""
    with _lock:
        return _mb_failure_streak > 0


def musicbrainz_failure_mark_reset():
    """Markierung 'Server-Fehler seit Songstart' zuruecksetzen (neuer Song / vor einem Retry)."""
    global _mb_server_failed_since_mark
    with _lock:
        _mb_server_failed_since_mark = False


def musicbrainz_failed_since_mark():
    """True, wenn seit der Markierung eine MB-Anfrage am Server (503/429/Timeout) scheiterte.
    Spaetere erfolgreiche Anfragen (z. B. anderer Suchpfad) heben das nicht auf."""
    with _lock:
        return _mb_server_failed_since_mark


def qf_addon_missing():
    """ASM-QF ist aktiviert, aber nicht installiert (Installation wurde angefordert)."""
    diagnostic_localized(STR_QF_MISSING, dedupe_key='qf_missing', min_interval_s=CONFIG_DIAGNOSTIC_INTERVAL_S)
    popup('qf_missing', STR_QF_MISSING, force=True, error=True)


def database_unusable():
    """Songdatenbank laesst sich nicht oeffnen."""
    diagnostic_localized(STR_DB_UNUSABLE, dedupe_key='db_unusable', min_interval_s=CONFIG_DIAGNOSTIC_INTERVAL_S)
    popup('db_unusable', STR_DB_UNUSABLE, force=True, error=True)


def announce_update_once(profile_dir, version):
    """Einmaliger Hinweis beim ersten Start nach einem Update (nicht bei Neuinstallation)."""
    marker = os.path.join(profile_dir, VERSION_MARKER_FILENAME)
    try:
        with open(marker, 'r', encoding='utf-8') as handle:
            previous = handle.read().strip()
    except Exception:
        previous = ''
    if previous == str(version):
        return
    try:
        os.makedirs(profile_dir, exist_ok=True)
        with open(marker, 'w', encoding='utf-8') as handle:
            handle.write(str(version))
    except Exception as exc:
        log_debug(f"notifier: Versionsmarker nicht schreibbar: {exc}")
        return
    if previous:
        popup('updated', STR_UPDATED, version, info=True, min_interval_s=0)
