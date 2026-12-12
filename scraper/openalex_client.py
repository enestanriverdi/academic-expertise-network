"""
OpenAlex istemcisi (1. Üye).

Kurum bazında akademisyenleri ve araştırma konularını (topics) çeker.
Bu proje, en fazla ilk 10.000 sonuç içinde kalan page tabanlı sayfalama kullanır.
İsteğe bağlı ortam değişkenleri: OPENALEX_API_KEY ve OPENALEX_MAILTO.
OpenAlex yazarlar için e-posta/telefon/fotoğraf döndürmez; yine de pipeline
ayrıca gizlilik filtresinden geçirir.
"""

from __future__ import annotations

import logging
import os
import re
import time
import unicodedata
from difflib import SequenceMatcher

import requests

log = logging.getLogger(__name__)

BASE_URL = "https://api.openalex.org"
CS_FIELD_NAME = "Computer Science"
AUTHOR_SELECT = "id,display_name,works_count,cited_by_count,topics,last_known_institutions"


class OpenAlexError(Exception):
    """OpenAlex isteği başarısız oldu."""


class OpenAlexHTTPError(OpenAlexError):
    """Tekrar denenmesi anlamlı olmayan kalıcı bir HTTP hatası."""


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.replace("İ", "I").replace("ı", "i"))
    return "".join(c for c in text if not unicodedata.combining(c)).casefold().strip()


class OpenAlexClient:
    def __init__(self, mailto: str | None = None, timeout: int = 30, max_retries: int = 4,
                 pause: float = 0.15, session: requests.Session | None = None) -> None:
        if timeout <= 0:
            raise ValueError("timeout pozitif olmalıdır.")
        if pause < 0:
            raise ValueError("pause negatif olamaz.")
        self.mailto = mailto or os.environ.get("OPENALEX_MAILTO")
        self.api_key = os.environ.get("OPENALEX_API_KEY")
        self.timeout = timeout
        self.max_retries = max(1, int(max_retries))
        self.pause = pause
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": "academic-expertise-network/1.0 (BTU course project)"})
        # API anahtarını URL parametresi yerine Authorization başlığında gönder.
        # Böylece HTTP debug loglarında anahtarın görünme riskini azaltırız.
        if self.api_key:
            self.session.headers.update({"Authorization": f"Bearer {self.api_key}"})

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
                    retry_after = resp.headers.get("Retry-After") if hasattr(resp, "headers") else None
                    try:
                        wait = min(60.0, max(1.0, float(retry_after))) if retry_after else float(2 ** attempt)
                    except (TypeError, ValueError):
                        wait = float(2 ** attempt)
                    raise OpenAlexError(f"Geçici HTTP hatası: {resp.status_code}; bekleme={wait}")
                # 4xx (429 hariç) genellikle kalıcı istek hatasıdır.
                if 400 <= resp.status_code < 500:
                    detail = getattr(resp, "text", "") or ""
                    raise OpenAlexHTTPError(
                        f"Kalıcı HTTP hatası: {resp.status_code} ({path}) {detail[:300]}".strip()
                    )
                resp.raise_for_status()
                time.sleep(self.pause)
                payload = resp.json()
                if not isinstance(payload, dict):
                    raise OpenAlexError(f"OpenAlex beklenmeyen yanıt biçimi döndürdü: {path}")
                return payload
            except OpenAlexHTTPError:
                raise
            except (requests.RequestException, OpenAlexError, ValueError) as exc:
                last_err = exc
                # Retry-After bilgisi hata metninde varsa _get'in üstünde ayrıca
                # ayrıştırmaya gerek kalmadan üstel geri çekilme uygulanır.
                wait = 2 ** attempt
                if isinstance(exc, OpenAlexError) and "bekleme=" in str(exc):
                    try:
                        wait = float(str(exc).rsplit("bekleme=", 1)[1])
                    except ValueError:
                        pass
                log.warning("OpenAlex isteği başarısız (%s). %.1fs sonra tekrar...", exc, wait)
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
        if exact:
            best = max(exact, key=lambda r: r.get("works_count", 0))
        else:
            # Arama sonuçlarından yalnızca adı güçlü biçimde eşleşen bir kurumu
            # kabul et. Sadece yayın sayısı yüksek diye başka bir kurum seçilmez.
            ranked = sorted(
                ((SequenceMatcher(None, target, _fold(r.get("display_name", ""))).ratio(), r)
                 for r in results if r.get("display_name") and r.get("id")),
                key=lambda item: item[0], reverse=True,
            )
            if not ranked or ranked[0][0] < 0.86:
                log.warning("Kurum adı güvenilir biçimde eşleşmedi: %s", name)
                return None
            best = ranked[0][1]
        if not best.get("id"):
            return None
        institution_id = best["id"].rsplit("/", 1)[-1]
        if not re.fullmatch(r"I\d+", institution_id):
            log.warning("OpenAlex kurum yanıtında geçersiz ID: %r", best.get("id"))
            return None
        return institution_id, best.get("display_name", name)

    # ---- yazar çekme ----
    def fetch_authors(self, institution_id: str, max_authors: int = 60, min_works: int = 5,
                      max_fields: int = 5, topic_level: str = "topic") -> list[dict]:
        """
        Kuruma bağlı, ağırlıklı olarak Computer Science konularında çalışan yazarları döndürür.
        Dönüş: [{"name": str, "fields": [ham alan adları], "works_count": int}, ...]
        topic_level: "topic" (ayrıntılı) | "subfield" (daha genel, graf için daha bağlantılı)
        """
        if max_authors <= 0 or max_fields <= 0:
            return []
        if min_works < 0:
            raise ValueError("min_works negatif olamaz.")
        if not re.fullmatch(r"I\d+", str(institution_id).strip()):
            raise ValueError("institution_id OpenAlex 'I' + sayı biçiminde olmalıdır.")
        if topic_level not in {"topic", "subfield"}:
            raise ValueError("topic_level 'topic' veya 'subfield' olmalıdır.")

        authors: list[dict] = []
        seen_author_ids: set[str] = set()
        page = 1
        # Projenin ihtiyaç duyduğu kayıt sayısı için page tabanlı sayfalama
        # yeterlidir. İstemci 100 sayfa / 10.000 sonuç sınırını aşmaz.
        while len(authors) < max_authors:
            data = self._get("/authors", {
                "filter": f"last_known_institutions.id:{institution_id},works_count:>{min_works}",
                "sort": "cited_by_count:desc", "per_page": 100, "page": page,
                "select": AUTHOR_SELECT,
            })
            results = data.get("results", [])
            if not isinstance(results, list) or not results:
                break
            for raw in results:
                if not isinstance(raw, dict):
                    continue
                parsed = self._parse_author(raw, max_fields, topic_level)
                if parsed:
                    author_id = parsed.get("openalex_id")
                    if author_id and author_id in seen_author_ids:
                        continue
                    if author_id:
                        seen_author_ids.add(author_id)
                    authors.append(parsed)
                    if len(authors) >= max_authors:
                        break
            # Son sayfa 100 kayıttan kısaysa bir sonraki sayfaya istek gönderme.
            if len(results) < 100:
                break
            page += 1
            # 100 kayıt/sayfa ile 100. sayfa, temel sayfalamanın 10.000 kayıt sınırıdır.
            if page > 100:
                log.warning("OpenAlex temel sayfalama sınırına ulaşıldı (10.000 kayıt): %s", institution_id)
                break
        return authors

    @staticmethod
    def _parse_author(raw: dict, max_fields: int, topic_level: str) -> dict | None:
        topics = raw.get("topics") or []
        if not isinstance(topics, list) or not topics:
            return None

        # Bazı yazarlarda yalnızca bir Computer Science konusu bulunabiliyor.
        # İlk beş konuyla sınırlamak veya en az iki konu şartı koymak, geçerli
        # araştırmacıları gereksiz yere veri setinden çıkarıyordu.
        cs_topics = []
        for topic in topics:
            if not isinstance(topic, dict):
                continue
            field = topic.get("field")
            if isinstance(field, dict) and field.get("display_name") == CS_FIELD_NAME:
                cs_topics.append(topic)
        if not cs_topics:
            return None
        fields: list[str] = []
        for t in cs_topics:
            label = (t.get("subfield") or {}).get("display_name") if topic_level == "subfield" else t.get("display_name")
            if label and label not in fields:
                fields.append(label)
            if len(fields) >= max_fields:
                break
        name = (raw.get("display_name") or "").strip()
        if not name or not fields:
            return None
        author_id = raw.get("id", "")

        if author_id:
            author_id = author_id.rsplit("/", 1)[-1]

        return {
            "openalex_id": author_id or None,
            "name": name,
            "fields": fields,
            "works_count": raw.get("works_count", 0),
        }
