"""Bölüm kadro sayfası için CSS seçici bulma yardımcısı (1. Üye).

Bir kadro sayfasının HTML'inde tekrar eden "kişi kartı" bloklarını bulur; kart, ad,
unvan ve araştırma alanı seçicilerini önerir, önerileri ``parse_people`` ile doğrular
ve ``universities_config.py`` içine yapıştırılacak hazır ``University(...)`` satırını yazar.

Kullanım (proje kök dizininden):

    # Tarayıcıda sayfayı "Farklı kaydet -> Web Sayfası, Yalnızca HTML" ile kaydedin:
    python -m scraper.selector_finder --file kadro.html --uni "Bursa Teknik Üniversitesi"

    # veya doğrudan adresten (robots.txt kontrol edilir; JS ile yüklenen sayfalarda --dynamic):
    python -m scraper.selector_finder --url https://.../akademik-kadro --uni "Gazi Üniversitesi"

Öneriler sezgiseldir; çıktıdaki örnek kişileri GÖZLE doğrulayıp sonra config'e ekleyin
(``python -m scraper.pipeline --check-crawler`` ile de canlı denenebilir).
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict

from bs4 import BeautifulSoup, Tag

from scraper.uni_crawler import TITLE_RE, parse_people, split_title

MIN_CARDS = 5
FIELD_HINT_RE = re.compile(
    r"research|interest|expertise|area|topic|keyword|specializ|alan|ilgi|uzman|arastirma|araştırma",
    re.IGNORECASE,
)
NAME_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6", "a", "strong", "b", "span", "p", "div", "td")
_CAP_WORD_RE = re.compile(r"^[A-ZÇĞİÖŞÜ][\w'’.\-]*$")


def looks_like_name(text: str) -> bool:
    """Unvan ayrıldıktan sonra 2-5 sözcük, çoğu büyük harfle başlıyor, rakam/@ yok."""
    _, name = split_title(re.sub(r"\s+", " ", text or "").strip())
    if not name or len(name) > 60 or any(c.isdigit() for c in name) or "@" in name:
        return False
    words = name.split(" ")
    if not 2 <= len(words) <= 5:
        return False
    capitalized = sum(bool(_CAP_WORD_RE.match(w)) for w in words)
    return capitalized / len(words) >= 0.75


def _signature(tag: Tag) -> str:
    classes = [c for c in (tag.get("class") or []) if re.fullmatch(r"[A-Za-z_][\w-]*", c)]
    return tag.name + "".join(f".{c}" for c in classes[:2])


def _chain(tag: Tag, depth: int) -> list[str]:
    parts, node = [], tag
    for _ in range(depth + 1):
        if node is None or not isinstance(node, Tag) or node.name in {"[document]", "html"}:
            break
        parts.append(_signature(node))
        node = node.parent
    return list(reversed(parts))


def _card_selector(group: list[Tag]) -> str | None:
    """Gruptaki kartların tamamını (ve yalnızca onları) seçen en kısa seçiciyi arar."""
    target = {id(t) for t in group}
    root = group[0]
    while root.parent is not None:
        root = root.parent
    for depth in range(0, 5):
        chain = _chain(group[0], depth)
        selector = " > ".join(chain) if depth else chain[-1]
        try:
            matched = root.select(selector)
        except Exception:                               # geçersiz seçici üretildiyse sıradakini dene
            continue
        if {id(t) for t in matched} == target:
            return selector
    return None


def _relative_selector(card: Tag, element: Tag) -> str:
    return _signature(element)


def _best_sub_selector(cards: list[Tag], accept, tags=NAME_TAGS, exclude: set[str] | None = None):
    """Kartların çoğunda ilk eşleşmesi `accept` koşulunu sağlayan en iyi alt seçiciyi döndürür."""
    candidates: Counter[str] = Counter()
    for card in cards[:20]:
        for el in card.find_all(tags):
            if el.find(tags) and el.name in {"div", "td", "p"} and len(list(el.find_all(True))) > 3:
                continue                                  # büyük kapsayıcıları adaylık dışı bırak
            candidates[_relative_selector(card, el)] += 1
    best, best_score = None, 0.0
    for sel, _ in candidates.most_common(40):
        if exclude and sel in exclude:
            continue
        hits = 0
        for card in cards:
            try:
                el = card.select_one(sel)
            except Exception:
                el = None
            if el is not None and accept(el.get_text(" ", strip=True)):
                hits += 1
        score = hits / len(cards)
        heading_bonus = 0.02 if sel.startswith(("h1", "h2", "h3", "h4", "h5", "h6")) else 0.0
        if score + heading_bonus > best_score and score >= 0.5:
            best, best_score = sel, score + heading_bonus
    return best, min(best_score, 1.0)


def _field_selector(cards: list[Tag], exclude: set[str]):
    scored: Counter[str] = Counter()
    for card in cards:
        for el in card.find_all(True):
            hint = " ".join(el.get("class") or []) + " " + (el.get("id") or "")
            text = el.get_text(" ", strip=True)
            if FIELD_HINT_RE.search(hint) and text and len(text) < 300:
                scored[_signature(el)] += 1
    for sel, count in scored.most_common():
        if sel in exclude or count / len(cards) < 0.3:
            continue
        # En içteki, metni taşıyan öğeyi tercih et (sarmalayıcı değil).
        return sel, count / len(cards)
    return None, 0.0


def find_selectors(html: str, min_cards: int = MIN_CARDS) -> list[dict]:
    """Sayfadaki aday kart gruplarını puanlayıp en iyiden başlayarak döndürür."""
    soup = BeautifulSoup(html, "html.parser")
    for junk in soup(["script", "style", "noscript", "svg"]):
        junk.decompose()

    groups: dict[tuple[int, str], list[Tag]] = defaultdict(list)
    for parent in soup.find_all(True):
        for child in parent.find_all(True, recursive=False):
            if len(child.get_text(strip=True)) >= 10:
                groups[(id(parent), _signature(child))].append(child)

    results = []
    for (_, _sig), cards in groups.items():
        if len(cards) < min_cards or cards[0].name in {"br", "option", "tr"} and len(cards) < min_cards:
            continue
        card_sel = _card_selector(cards)
        if not card_sel:
            continue
        name_sel, name_cov = _best_sub_selector(cards, looks_like_name)
        if not name_sel:
            continue
        title_sel, title_cov = _best_sub_selector(
            cards, lambda t: bool(TITLE_RE.match(t or "")) and len(t) < 40,
            exclude={name_sel},
        )
        field_sel, field_cov = _field_selector(cards, exclude={name_sel, title_sel or ""})
        selectors = {"card": card_sel, "name": name_sel}
        if title_sel:
            selectors["title"] = title_sel
        if field_sel:
            selectors["fields"] = field_sel
        people = parse_people(str(soup), selectors)
        if len(people) < min_cards:
            continue
        results.append({
            "selectors": selectors,
            "cards": len(cards),
            "parsed": len(people),
            "coverage": {"name": round(name_cov, 2), "title": round(title_cov, 2), "fields": round(field_cov, 2)},
            "score": len(people) * (name_cov + 0.3 * title_cov + 0.3 * field_cov),
            "sample": people[:5],
        })
    results.sort(key=lambda r: -r["score"])
    return results


def config_snippet(uni_name: str, url: str | None, dynamic: bool, selectors: dict[str, str]) -> str:
    lines = [f'    University("{uni_name}", "<OpenAlex adı>",']
    lines.append(f'        dept_url="{url or "<kadro sayfası URL>"}",')
    if dynamic:
        lines.append("        dynamic=True,")
    lines.append("        selectors={")
    for key in ("card", "name", "title", "fields"):
        if key in selectors:
            lines.append(f'            "{key}": "{selectors[key]}",')
    lines.append("        },")
    lines.append("    ),")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kadro sayfası için CSS seçici önerir")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", help="Kaydedilmiş HTML dosyası")
    source.add_argument("--url", help="Kadro sayfası adresi (robots.txt denetlenir)")
    parser.add_argument("--dynamic", action="store_true", help="--url için Selenium kullan (JS ile yüklenen sayfa)")
    parser.add_argument("--uni", default="<Üniversite adı>", help="Config satırında görünecek ad")
    parser.add_argument("--min-cards", type=int, default=MIN_CARDS)
    parser.add_argument("--top", type=int, default=3, help="Gösterilecek aday sayısı")
    args = parser.parse_args(argv)

    if args.file:
        try:
            html = open(args.file, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            print(f"Dosya okunamadı: {exc}")
            return 2
        url = None
    else:
        from scraper.uni_crawler import DepartmentCrawler
        crawler = DepartmentCrawler()
        try:
            if not crawler.allowed(args.url):
                print("robots.txt bu adrese izin vermiyor veya okunamadı; çekilmedi.")
                return 2
            html = crawler.fetch_dynamic(args.url) if args.dynamic else crawler.fetch_static(args.url)
        except Exception as exc:
            print(f"Sayfa alınamadı: {exc}")
            return 2
        url = args.url

    found = find_selectors(html, args.min_cards)
    if not found:
        print("Tekrar eden kişi kartı bulunamadı. Sayfa JS ile yükleniyor olabilir (--dynamic) "
              "veya kartlar tablo/liste dışı. Elle CSV içe aktarma alternatifini kullanın.")
        return 1
    for rank, item in enumerate(found[: args.top], start=1):
        print(f"\n=== Aday {rank}: {item['parsed']} kişi (kart: {item['cards']}, kapsama: {item['coverage']}) ===")
        for person in item["sample"]:
            print(f"  - {person['title'] or '(unvan yok)'} | {person['name']} | {person['fields'][:3]}")
        print(config_snippet(args.uni, url, args.dynamic, item["selectors"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
