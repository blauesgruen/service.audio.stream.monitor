"""
HTTP-Client für API-Anfragen mit Retry-Logik.

Unterstützt persistente Sessions, Exponential-Backoff und automatische Retries.
"""
import time
import random
import threading
import requests
from typing import Optional, Dict, Any
from logger import log_warning


def classify_http_error(exc):
    """
    Ordnet einen Request-Fehler ein.
    Rueckgabe: '503', '429', 'timeout' oder '' (sonstiger Fehler).
    '503'/'429'/'timeout' bedeuten: Server nicht erreichbar oder drosselt.
    """
    response = getattr(exc, 'response', None)
    status = getattr(response, 'status_code', None)
    if status in (503, 429):
        return str(status)
    if isinstance(exc, requests.Timeout):
        return 'timeout'
    return ''


class APIClient:
    """
    HTTP-Client mit automatischen Retries und Exponential-Backoff.

    Features:
    - Persistente TCP-Verbindungen (Session)
    - Exponential-Backoff mit Jitter bei Fehlern
    - Konfigurierbares Retry-Verhalten
    """

    def __init__(
        self,
        headers: Optional[Dict[str, str]] = None,
        retry_count: int = 3,
        min_interval_s: float = 0.0,
    ):
        """
        Args:
            headers: Standard-Headers für alle Requests
            retry_count: Anzahl der Versuche bei Fehlern (Standard: 3)
            min_interval_s: Mindestabstand zwischen zwei Requests dieses Clients
                (threadsicher, gilt auch fuer Retries; 0 = keine Drosselung)
        """
        self.session = requests.Session()
        if headers:
            self.session.headers.update(headers)
        self.retry_count = retry_count
        self.min_interval_s = max(0.0, float(min_interval_s or 0.0))
        self._rate_lock = threading.Lock()
        self._next_request_ts = 0.0

    def _wait_for_rate_limit(self):
        """Haelt den Mindestabstand zwischen Requests ein (alle Threads dieses Clients)."""
        if self.min_interval_s <= 0:
            return
        with self._rate_lock:
            now = time.monotonic()
            wait = self._next_request_ts - now
            start = now + max(0.0, wait)
            self._next_request_ts = start + self.min_interval_s
        if wait > 0:
            time.sleep(wait)

    def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: int = 5,
        **request_kwargs
    ) -> requests.Response:
        """
        Führt GET-Request mit automatischen Retries durch.

        Args:
            url: Ziel-URL
            params: Query-Parameter
            timeout: Timeout in Sekunden

        Returns:
            Response-Objekt

        Raises:
            Exception: Bei dauerhaftem Fehler nach allen Retries
        """
        last_exc = Exception("GET: kein Versuch")

        for attempt in range(self.retry_count):
            try:
                self._wait_for_rate_limit()
                response = self.session.get(url, params=params, timeout=timeout, **request_kwargs)
                response.raise_for_status()
                return response

            except Exception as e:
                last_exc = e

                if attempt < self.retry_count - 1:
                    # Exponential-Backoff mit Jitter
                    wait = 2 ** attempt + random.uniform(0, 1)
                    log_warning(f"API-GET Retry {attempt+1}/{self.retry_count} in {wait:.1f}s: {e}")
                    time.sleep(wait)

        raise last_exc

    def close(self):
        """Schließt die Session und gibt Ressourcen frei."""
        self.session.close()
