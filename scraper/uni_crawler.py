"""
Bölüm web sayfası crawler'ı (1. Üye).

- Statik sayfalar: requests + BeautifulSoup
- Dinamik (JS ile yüklenen) sayfalar: Selenium (isteğe bağlı, lazy import)

Gizlilik: yalnızca ad / unvan / alan elemanları okunur. E-posta, telefon, <img> gibi
öğelere hiç dokunulmaz. Sayfa robots.txt tarafından yasaklıysa çekilmez.
"""

from __future__ import annotations

import logging
import re
import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from scraper.privacy import contains_pii, scrub_text
from scraper.universities_config import University

log = logging.getLogger(__name__)

USER_AGENT = "academic-expertise-network/1.0 (BTU course project)"
TITLE_RE = re.compile(
    r"^\s*(Prof\.?\s*Dr\.?|Doç\.?\s*Dr\.?|Dr\.?\s*Öğr\.?\s*Üyesi|Dr\.?\s*Öğretim\s*Üyesi|"
    r"Öğr\.?\s*Gör\.?\s*Dr\.?|Öğr\.?\s*Gör\.?|Arş\.?\s*Gör\.?\s*Dr\.?|Arş\.?\s*Gör\.?)\s*",
    re.IGNORECASE,
)


def split_title(full_name: str) -> tuple[str, str]:
    """'Prof. Dr. Ayşe Yılmaz' -> ('Prof. Dr.', 'Ayşe Yılmaz')"""
    full_name = re.sub(r"\s+", " ", full_name).strip()
    m = TITLE_RE.match(full_name)
    if not m:
        return "", full_name
    return re.sub(r"\s+", " ", m.group(1)).strip(), full_name[m.end():].strip()


def parse_people(html: str, selectors: dict[str, str]) -> list[dict]:
    """
    HTML içinden kişi kartlarını ayrıştırır.
    selectors: {"card": ..., "name": ..., "title": (opsiyonel), "fields": (opsiyonel)}
    Dönüş: [{"name", "title", "fields": [ham metin]}]
    """
    if not selectors.get("card") or not selectors.get("name"):
        return []
    soup = BeautifulSoup(html, "html.parser")
    people: list[dict] = []
    for card in soup.select(selectors["card"]):
        name_el = card.select_one(selectors["name"])
        if not name_el:
            continue
        raw_name = name_el.get_text(" ", strip=True)
        if contains_pii(raw_name):
            raw_name = scrub_text(raw_name)
        title, name = split_title(raw_name)
        if selectors.get("title"):
            t_el = card.select_one(selectors["title"])
            if t_el and not title:
                title = scrub_text(t_el.get_text(" ", strip=True))
        fields: list[str] = []
        if selectors.get("fields"):
            f_el = card.select_one(selectors["fields"])
            if f_el:
                fields = [f_el.get_text(" ", strip=True)]
        if name and len(name) >= 3:
            people.append({"name": name, "title": title, "fields": fields})
    return people


class DepartmentCrawler:
    def __init__(self, delay: float = 1.5, timeout: int = 20) -> None:
        self.delay = delay
        self.timeout = timeout
        self._robots: dict[str, RobotFileParser | None] = {}

    def allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots:
            rp = RobotFileParser()
            try:
                resp = requests.get(f"{origin}/robots.txt", timeout=self.timeout, headers={"User-Agent": USER_AGENT})
                rp.parse(resp.text.splitlines() if resp.ok else [])
                self._robots[origin] = rp
            except requests.RequestException:
                self._robots[origin] = None      # okunamadı -> kısıtlama yok varsay
        rp = self._robots[origin]
        return True if rp is None else rp.can_fetch(USER_AGENT, url)

    def fetch_static(self, url: str) -> str:
        resp = requests.get(url, timeout=self.timeout, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or resp.encoding
        return resp.text

    def fetch_dynamic(self, url: str, wait: float = 4.0) -> str:
        """Selenium ile JS çalıştırıp render edilmiş HTML'i döndürür."""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
        except ImportError as exc:                       # pragma: no cover
            raise RuntimeError("Selenium kurulu değil: pip install selenium") from exc
        opts = Options()
        opts.add_argument("--headless=new")
        opts.add_argument(f"--user-agent={USER_AGENT}")
        driver = webdriver.Chrome(options=opts)
        try:
            driver.get(url)
            time.sleep(wait)
            return driver.page_source
        finally:
            driver.quit()

    def crawl(self, uni: University) -> list[dict]:
        """Üniversitenin bölüm sayfasından kişi listesi çeker; hata olursa [] döner."""
        if not uni.dept_url or not uni.selectors:
            return []
        try:
            if not self.allowed(uni.dept_url):
                log.warning("%s: robots.txt izin vermiyor, atlandı.", uni.name)
                return []
            html = self.fetch_dynamic(uni.dept_url) if uni.dynamic else self.fetch_static(uni.dept_url)
            people = parse_people(html, uni.selectors)
            log.info("%s: web sayfasından %d kişi okundu.", uni.name, len(people))
            time.sleep(self.delay)
            return people
        except Exception as exc:                          # tek üniversite tüm akışı durdurmasın
            log.warning("%s: crawler hatası: %s", uni.name, exc)
            return []
