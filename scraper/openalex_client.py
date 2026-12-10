"""
OpenAlex istemcisi (1. Üye).

Kurum bazında akademisyenleri ve araştırma konularını (topics) çeker.
API anahtarı gerekmez. Nazik havuz (polite pool) için ortam değişkeni:
    set OPENALEX_MAILTO=ogrenci@ornek.edu.tr
OpenAlex yazarlar için e-posta/telefon/fotoğraf döndürmez; yine de pipeline
ayrıca gizlilik filtresinden geçirir.
"""

from __future__ import annotations

import logging
import os
import time
import unicodedata

import requests

log = logging.getLogger(__name__)

BASE_URL = "https://api.openalex.org"
CS_FIELD_NAME = "Computer Science"
AUTHOR_SELECT = "id,display_name,works_count,cited_by_count,topics,last_known_institutions"


class OpenAlexError(Exception):
    """OpenAlex isteği tekrar denemelerine rağmen başarısız oldu."""


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.replace("İ", "I").replace("ı", "i"))
    return "".join(c for c in text if not unicodedata.combining(c)).casefold().strip()


class OpenAlexClient:
    def __init__(self, mailto: str | None = None, timeout: int = 30, max_retries: int = 4,
                 pause: float = 0.15, session: requests.Session | None = None) -> None:
        self.mailto = mailto or os.environ.get("OPENALEX_MAILTO")
        self.timeout = timeout
        self.max_retries = max_retries
        self.pause = pause
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": "academic-expertise-network/1.0 (BTU course project)"})

    # ---- düşük seviye ----
    def _get(self, path: str, params: dict) -> dict:
        params = dict(params)
        if self.mailto:
            params["mailto"] = self.mailto
        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                resp = self.session.get(f"{BASE_URL}{path}", params=params, timeout=self.timeout)
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise OpenAlexError(f"HTTP {resp.status_code}")
                resp.raise_for_status()
                time.sleep(self.pause)
                return resp.json()
            except (requests.RequestException, OpenAlexError, ValueError) as exc:
                last_err = exc
                wait = 2 ** attempt
                log.warning("OpenAlex isteği başarısız (%s). %ss sonra tekrar...", exc, wait)
                time.sleep(wait)
        raise OpenAlexError(f"{path} istenemedi: {last_err}")

    # ---- kurum çözümleme ----
    def resolve_institution(self, name: str, country_code: str = "TR") -> tuple[str, str] | None:
        """Kurum adını OpenAlex ID'sine çevirir. (id, display_name) ya da None."""
        data = self._get("/institutions", {
            "search": name, "filter": f"country_code:{country_code}",
            "per_page": 10, "select": "id,display_name,works_count",
        })
        results = data.get("results", [])
        if not results:
            return None
        target = _fold(name)
        exact = [r for r in results if _fold(r.get("display_name", "")) == target]
        best = max(exact or results, key=lambda r: r.get("works_count", 0))
        return best["id"].rsplit("/", 1)[-1], best.get("display_name", name)

    # ---- yazar çekme ----
    def fetch_authors(self, institution_id: str, max_authors: int = 60, min_works: int = 5,
                      max_fields: int = 5, topic_level: str = "topic") -> list[dict]:
        """
        Kuruma bağlı, ağırlıklı olarak Computer Science konularında çalışan yazarları döndürür.
        Dönüş: [{"name": str, "fields": [ham alan adları], "works_count": int}, ...]
        topic_level: "topic" (ayrıntılı) | "subfield" (daha genel, graf için daha bağlantılı)
        """
        authors: list[dict] = []
        cursor = "*"
        while cursor and len(authors) < max_authors:
            data = self._get("/authors", {
                "filter": f"last_known_institutions.id:{institution_id},works_count:>{min_works}",
                "sort": "cited_by_count:desc", "per_page": 100, "cursor": cursor, "select": AUTHOR_SELECT,
            })
            for raw in data.get("results", []):
                parsed = self._parse_author(raw, max_fields, topic_level)
                if parsed:
                    authors.append(parsed)
                    if len(authors) >= max_authors:
                        break
            cursor = data.get("meta", {}).get("next_cursor")
            if not data.get("results"):
                break
        return authors

    @staticmethod
    def _parse_author(raw: dict, max_fields: int, topic_level: str) -> dict | None:
        topics = raw.get("topics") or []
        if not topics:
            return None
        cs_count = sum(1 for t in topics[:5] if (t.get("field") or {}).get("display_name") == CS_FIELD_NAME)
        if cs_count < 2:       # Bilgisayar bilimiyle yeterince ilgili değil
            return None
        fields: list[str] = []
        for t in topics:
            if (t.get("field") or {}).get("display_name") != CS_FIELD_NAME:
                continue
            label = (t.get("subfield") or {}).get("display_name") if topic_level == "subfield" else t.get("display_name")
            if label and label not in fields:
                fields.append(label)
            if len(fields) >= max_fields:
                break
        name = (raw.get("display_name") or "").strip()
        if not name or not fields:
            return None
        return {"name": name, "fields": fields, "works_count": raw.get("works_count", 0)}
