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
    r"^\s*(?:"
    r"Prof(?:essor)?\.?\s*(?:Dr\.?\s*)?|"
    r"Assoc(?:iate)?\.?\s*Prof(?:essor)?\.?\s*(?:Dr\.?\s*)?|"
    r"(?:Asst|Assist(?:ant)?)\.?\s*Prof(?:essor)?\.?\s*(?:Dr\.?\s*)?|"
    r"Doç(?:ent)?\.?\s*Dr\.?\s*|"
    r"Yrd\.?\s*Doç\.?\s*Dr\.?\s*|"
    r"Dr\.?\s*Öğr\.?\s*Üyesi\s*|Dr\.?\s*Öğretim\s*Üyesi\s*|"
    r"Öğr\.?\s*Gör\.?\s*Dr\.?\s*|Öğr\.?\s*Gör\.?\s*|"
    r"Arş\.?\s*Gör\.?\s*Dr\.?\s*|Arş\.?\s*Gör\.?\s*|"
    r"Research\s+Assistant\s*|Lecturer\s*|"
    r"Dr\.?\s*"
    r")",
    re.IGNORECASE,
)


def split_title(full_name: str) -> tuple[str, str]:
    """'Prof. Dr. Ayşe Yılmaz' -> ('Prof. Dr.', 'Ayşe Yılmaz')"""
    full_name = re.sub(r"\s+", " ", full_name).strip()
    m = TITLE_RE.match(full_name)
    if not m:
        return "", full_name
    return re.sub(r"\s+", " ", m.group(0)).strip(), full_name[m.end():].strip()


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
            for f_el in card.select(selectors["fields"]):
                field_text = scrub_text(f_el.get_text(" ", strip=True))
                if field_text and not contains_pii(field_text):
                    fields.append(field_text)
        if name and len(name) >= 3:
            people.append({"name": name, "title": title, "fields": fields})
    return people


class DepartmentCrawler:
    def __init__(self, delay: float = 1.5, timeout: int = 20) -> None:
        self.delay = delay
        self.timeout = timeout
        self._robots: dict[str, RobotFileParser | bool] = {}

    def allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots:
            rp = RobotFileParser()
            try:
                resp = requests.get(f"{origin}/robots.txt", timeout=self.timeout, headers={"User-Agent": USER_AGENT})
                if resp.status_code >= 400 and resp.status_code != 404:
                    raise requests.RequestException(f"robots.txt HTTP {resp.status_code}")
                # 404, robots.txt dosyasının bulunmadığı anlamına gelir; izin
                # kuralları boş kabul edilir.
                rp.parse(resp.text.splitlines() if resp.status_code != 404 else [])
                self._robots[origin] = rp
            except requests.RequestException as exc:
                # robots.txt okunamıyorsa otomatik olarak izin var varsayma.
                # Ağ hatası geçiciyse güvenli tarafta kalıp taramayı durdur.
                log.warning("%s robots.txt okunamadı; tarama güvenlik nedeniyle atlandı: %s", origin, exc)
                self._robots[origin] = False
        rp = self._robots[origin]
        return bool(rp and rp.can_fetch(USER_AGENT, url))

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
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument(f"--user-agent={USER_AGENT}")
        # Profil yalnızca metin alanlarını okuyacağı için görselleri indirme.
        opts.add_experimental_option("prefs", {"profile.managed_default_content_settings.images": 2})
        driver = webdriver.Chrome(options=opts)
        try:
            driver.set_page_load_timeout(self.timeout)
            driver.get(url)
            time.sleep(wait)
            return driver.page_source
        finally:
            driver.quit()

    def crawl(self, uni: University) -> list[dict]:
        """Üniversitenin bölüm sayfasından kişi listesi çeker; hata olursa [] döner."""
        if not uni.dept_url or not uni.selectors:
            log.debug("%s: bölüm sayfası/seçici yapılandırması yok; web kaynağı atlandı.", uni.name)
            return []
        parsed = urlparse(uni.dept_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            log.warning("%s: geçersiz bölüm sayfası URL'si; atlandı.", uni.name)
            return []
        if not uni.selectors.get("card") or not uni.selectors.get("name"):
            log.warning("%s: card/name CSS seçicileri eksik; atlandı.", uni.name)
            return []
        try:
            if not self.allowed(uni.dept_url):
                log.warning("%s: robots.txt izin vermiyor, atlandı.", uni.name)
                return []
            html = self.fetch_dynamic(uni.dept_url) if uni.dynamic else self.fetch_static(uni.dept_url)
            people = parse_people(html, uni.selectors)
            log.info("%s: web sayfasından %d kişi okundu.", uni.name, len(people))
            parsed = urlparse(uni.dept_url)
            origin = f"{parsed.scheme}://{parsed.netloc}"
            robots = self._robots.get(origin)
            crawl_delay = robots.crawl_delay(USER_AGENT) if robots else None
            if crawl_delay is None and robots:
                crawl_delay = robots.crawl_delay("*")
            time.sleep(max(self.delay, float(crawl_delay or 0)))
            return people
        except Exception as exc:                          # tek üniversite tüm akışı durdurmasın
            log.warning("%s: crawler hatası: %s", uni.name, exc)
            return []
