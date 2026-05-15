#!/usr/bin/env python3
"""
fetch_uredni_deska.py – v2
--------------------------
Hospodárný stahovač úřední desky MÚ Bor s deduplicí a stahováním příloh.

Funkce:
- Stahuje pouze nové dokumenty (kontrola proti index.json)
- Stahuje přílohy (PDF apod.) do data/attachments/
- Default: 5 nejnovějších dokumentů (ne 50)

Použití:
    python fetch_uredni_deska.py [--max N] [--with-attachments] [--output-dir DIR]

Výchozí:
    --max 5 nejnovějších dokumentů
    --with-attachments True (stahovat přílohy automaticky)
    --output-dir data
"""

import argparse
import hashlib
import json
import logging
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print(
        "Chybí závislosti. Spusť: uv run --with requests --with beautifulsoup4 python",
        file=sys.stderr,
    )
    sys.exit(1)

# ---------------------------------------------------------------------------
# Konfigurace
# ---------------------------------------------------------------------------
BASE_URL = "https://www.mubor.cz/mestsky-urad/uredni-deska/"
RATE_LIMIT_SECONDS = 1.2
REQUEST_TIMEOUT = 15
MAX_DOCS_DEFAULT = 5  # ← Nový default: 5 nejnovějších, ne 50
ATTACHMENT_TYPES = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".txt", ".rtf"}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def get_session() -> requests.Session:
    """Vytvoří HTTP session."""
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (compatible; UredniDeskaScraper/2.0)"
    })
    return s


def safe_get(session: requests.Session, url: str) -> BeautifulSoup | None:
    """Stáhne URL a vrátí BeautifulSoup."""
    try:
        resp = session.get(url, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or "utf-8"
        return BeautifulSoup(resp.text, "html.parser")
    except requests.RequestException as exc:
        log.warning("Chyba při GET %s: %s", url, exc)
        return None


def download_file(session: requests.Session, url: str, dest_path: Path) -> bool:
    """Stáhne soubor a vrátí True při úspěchu."""
    try:
        resp = session.get(url, timeout=REQUEST_TIMEOUT, stream=True)
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        log.info("Stažen soubor: %s", dest_path.name)
        return True
    except requests.RequestException as exc:
        log.warning("Chyba při DL %s: %s", url, exc)
        return False


# ---------------------------------------------------------------------------
# Deduplicence – kontrola, zda je dokument nový
# ---------------------------------------------------------------------------

def load_seen_docs(output_dir: Path) -> set[str]:
    """Načte sadu ID již stažených dokumentů z indexu."""
    seen = set()
    json_files = sorted(output_dir.glob("uredni_deska_*.json"), reverse=True)
    if json_files:
        try:
            data = json.loads(json_files[0].read_text(encoding="utf-8"))
            seen = {doc["id"] for doc in data.get("dokumenty", [])}
            log.info("Načteno %d dříve stažených dokumentů z indexu", len(seen))
        except (json.JSONDecodeError, KeyError):
            pass
    return seen


def should_fetch_doc(doc_id: str, seen: set[str]) -> bool:
    """Vrátí True, pokud dokument ještě nebyl stažen."""
    return doc_id not in seen


# ---------------------------------------------------------------------------
# Parsování
# ---------------------------------------------------------------------------

def parse_czech_date(text: str) -> str:
    """Převede 'DD. M. YYYY' nebo 'DD. MM. YYYY' na 'YYYY-MM-DD'."""
    match = re.search(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})", text)
    if match:
        d, m, y = match.groups()
        return f"{y}-{int(m):02d}-{int(d):02d}"
    return ""


def slugify(text: str) -> str:
    """Vytvoří URL-bezpečný slug z textu."""
    text = text.lower()
    # Nahradit česká písmenka
    replacements = {
        "á": "a", "č": "c", "ď": "d", "é": "e", "ě": "e",
        "í": "i", "ň": "n", "ó": "o", "ř": "r", "š": "s",
        "ť": "t", "ú": "u", "ů": "u", "ý": "y", "ž": "z",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:80]


def parse_document_list(soup: BeautifulSoup) -> list[dict]:
    """Parsuje seznam dokumentů."""
    docs = []
    for link in soup.select("a[href*='uredni-deska']"):
        href = link.get("href", "")
        if href.endswith("/uredni-deska/") or href.endswith("/uredni-deska"):
            continue

        title = link.get_text(strip=True)
        if not title:
            continue

        id_match = re.search(r"-(\d+)\.html", href)
        doc_id = id_match.group(1) if id_match else ""
        if not doc_id:
            continue

        parent = link.parent
        parent_text = parent.get_text(" ", strip=True) if parent else ""

        datum_vyvesenı = ""
        datum_sejmuti = ""
        vyveseno_match = re.search(r"Vyv[eě]šeno[:\s]+([^\n,;]+)", parent_text)
        if vyveseno_match:
            datum_vyvesenı = parse_czech_date(vyveseno_match.group(1))
        sejmuti_match = re.search(r"[Dd]atum\s+sejmut[íi][:\s]+([^\n,;]+)", parent_text)
        if sejmuti_match:
            datum_sejmuti = parse_czech_date(sejmuti_match.group(1))

        full_url = urljoin(BASE_URL, href)
        slug = f"{slugify(title)}-{doc_id}"

        docs.append({
            "id": doc_id,
            "slug": slug,
            "nazev": title,
            "url": full_url,
            "datum_vyvesenı": datum_vyvesenı,
            "datum_sejmuti": datum_sejmuti,
            "soubor": f"data/documents/{slug}.md",
        })

    # Deduplikace dle URL
    seen_urls = set()
    unique = []
    for d in docs:
        if d["url"] not in seen_urls:
            seen_urls.add(d["url"])
            unique.append(d)

    return unique


def parse_detail(soup: BeautifulSoup, base_url: str) -> dict:
    """Parsuje detail stránky."""
    content_parts = []
    attachments = []

    content_div = (
        soup.select_one(".clanek-obsah")
        or soup.select_one(".content")
        or soup.select_one("article")
        or soup.select_one("main")
        or soup.find("div", class_=re.compile(r"(content|text|article)", re.I))
    )

    if content_div:
        for elem in content_div.find_all(["p", "li", "h2", "h3", "h4"]):
            text = elem.get_text(" ", strip=True)
            if text and len(text) > 10:
                content_parts.append(text)

        # Sbírání odkazů na přílohy
        for a in content_div.find_all("a", href=True):
            href = a["href"]
            label = a.get_text(strip=True)
            if any(href.lower().endswith(ext) for ext in ATTACHMENT_TYPES):
                attachments.append({
                    "nazev": label or href.split("/")[-1],
                    "url": urljoin(base_url, href),
                })

    return {
        "obsah": "\n\n".join(content_parts),
        "prilohy": attachments,
    }


# ---------------------------------------------------------------------------
# Stahování a analýza příloh
# ---------------------------------------------------------------------------

def download_attachments(
    session: requests.Session,
    attachments: list[dict],
    output_dir: Path,
    slug: str
) -> dict:
    """Stáhne přílohy a vrátí metadata."""
    att_dir = output_dir / "attachments"
    att_dir.mkdir(parents=True, exist_ok=True)

    att_metadata = []
    for att in attachments:
        url = att["url"]
        filename = att["nazev"]

        # Ošetri jméno souboru
        filename = re.sub(r"[^\w\-.]", "_", filename)
        if not filename:
            filename = hashlib.md5(url.encode()).hexdigest()[:8] + ".bin"

        # Přidej slug pro organizaci
        att_filename = f"{slug}_{filename}"[:200]
        att_path = att_dir / att_filename

        # Pokud soubor už existuje, přeskoč
        if att_path.exists():
            log.info("Příloha již existuje, přeskakovám: %s", att_filename)
            att_metadata.append({
                "nazev": filename,
                "soubor": f"data/attachments/{att_filename}",
                "url_original": url,
                "stazeno": True,
            })
            continue

        time.sleep(RATE_LIMIT_SECONDS)
        if download_file(session, url, att_path):
            att_metadata.append({
                "nazev": filename,
                "soubor": f"data/attachments/{att_filename}",
                "url_original": url,
                "stazeno": True,
                "velikost_bytes": att_path.stat().st_size,
            })
        else:
            att_metadata.append({
                "nazev": filename,
                "url_original": url,
                "stazeno": False,
            })

    return att_metadata


# ---------------------------------------------------------------------------
# Ukládání
# ---------------------------------------------------------------------------

def save_document_md(
    doc: dict,
    detail: dict,
    att_metadata: list[dict],
    output_dir: Path
) -> None:
    """Uloží dokument jako MD."""
    docs_dir = output_dir / "documents"
    docs_dir.mkdir(parents=True, exist_ok=True)

    filepath = docs_dir / f"{doc['slug']}.md"

    # Přílohy s informacemi o stažení
    prilohy_md = ""
    if att_metadata:
        prilohy_lines = []
        for att in att_metadata:
            soubor = att.get("soubor", "")
            if att.get("stazeno"):
                velikost = att.get("velikost_bytes", 0)
                velikost_mb = velikost / (1024 * 1024)
                prilohy_lines.append(
                    f"- [{att['nazev']}]({soubor}) ({velikost_mb:.2f} MB)"
                )
            else:
                prilohy_lines.append(
                    f"- {att['nazev']} (❌ chyba stahování – [odkaz]({att['url_original']}))"
                )
        if prilohy_lines:
            prilohy_md = "\n## Přílohy\n\n" + "\n".join(prilohy_lines)

    obsah = detail["obsah"].strip() or "_Obsah není dostupný._"

    content = f"""# {doc['nazev']}

| Pole | Hodnota |
|------|---------|
| ID | {doc['id']} |
| Vyvěšeno | {doc['datum_vyvesenı'] or 'neznámo'} |
| Sejmutí | {doc['datum_sejmuti'] or 'neznámo'} |
| URL | {doc['url']} |
| Staženo | {datetime.now().isoformat(timespec='seconds')} |

## Obsah

{obsah}
{prilohy_md}
"""
    filepath.write_text(content, encoding="utf-8")
    log.info("Uložen MD: %s", filepath)


def save_index_json(docs: list[dict], output_dir: Path) -> None:
    """Uloží JSON index (sloučí s existujícím)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")

    # Pokud index za dnešní den existuje, slouč
    today_index = output_dir / f"uredni_deska_{date_str}.json"
    existing_docs = []
    if today_index.exists():
        try:
            existing = json.loads(today_index.read_text(encoding="utf-8"))
            existing_docs = existing.get("dokumenty", [])
        except json.JSONDecodeError:
            pass

    # Merge: nové dokumenty + existující
    existing_ids = {doc["id"] for doc in existing_docs}
    merged = existing_docs.copy()
    for doc in docs:
        if doc["id"] not in existing_ids:
            merged.append(doc)

    data = {
        "stazeno": datetime.now().isoformat(timespec="seconds"),
        "zdroj": BASE_URL,
        "pocet": len(merged),
        "dokumenty": merged,
    }
    today_index.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("JSON index aktualizován: %s (%d dokumentů)", today_index, len(merged))


def save_index_md(docs: list[dict], output_dir: Path) -> None:
    """Aktualizuje index.md."""
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = "\n".join(
        f"| {d['nazev'][:60]} | {d['datum_vyvesenı']} | {d['datum_sejmuti']} | "
        f"[detail]({d['soubor']}) |"
        for d in sorted(docs, key=lambda x: x.get("datum_vyvesenı", ""), reverse=True)
    )
    content = f"""# Index úřední desky MÚ Bor

**Naposledy aktualizováno:** {datetime.now().strftime('%Y-%m-%d %H:%M')}

Zdroj: [{BASE_URL}]({BASE_URL})

## Dokumenty ({len(docs)})

| Název | Vyvěšeno | Sejmutí | Soubor |
|-------|----------|---------|--------|
{rows}
"""
    (output_dir / "index.md").write_text(content, encoding="utf-8")
    log.info("Index MD aktualizován")


# ---------------------------------------------------------------------------
# Hlavní logika
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Hospodárný stahovač úřední desky MÚ Bor s deduplicí"
    )
    parser.add_argument(
        "--max", type=int, default=MAX_DOCS_DEFAULT,
        help=f"Maximální počet nejnovějších dokumentů (výchozí: {MAX_DOCS_DEFAULT})"
    )
    parser.add_argument(
        "--with-attachments",
        action="store_true",
        help="Stahovat přílohy (výchozí: False, pouze na explicitní požadavek)"
    )
    parser.add_argument(
        "--output-dir", default="data",
        help="Výstupní složka (výchozí: data)"
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir).resolve()
    workspace = Path.cwd().resolve()
    try:
        output_dir.relative_to(workspace)
    except ValueError:
        log.error("Výstupní složka mimo workspace. Přerušuji.")
        sys.exit(1)

    # Příprava složek
    for subdir in ["documents", "attachments", "logs", "reports"]:
        (output_dir / subdir).mkdir(parents=True, exist_ok=True)

    session = get_session()

    # Načtení seznamu již stažených
    seen_docs = load_seen_docs(output_dir)

    log.info("Stahuji seznam dokumentů z %s", BASE_URL)
    soup = safe_get(session, BASE_URL)
    if soup is None:
        log.error("Nepodařilo se načíst hlavní stránku.")
        sys.exit(1)

    all_docs = parse_document_list(soup)
    log.info("Nalezeno %d dokumentů, kontroluji nové...", len(all_docs))

    # Filtr: pouze nové a top N nejnovějších
    new_docs = [d for d in all_docs if should_fetch_doc(d["id"], seen_docs)]
    new_docs = new_docs[:args.max]

    if not new_docs:
        log.info("Žádné nové dokumenty ke stažení.")
        return

    log.info("Ke stažení: %d nových dokumentů", len(new_docs))

    processed_docs = []
    for i, doc in enumerate(new_docs, start=1):
        log.info("[%d/%d] %s", i, len(new_docs), doc["nazev"][:70])
        time.sleep(RATE_LIMIT_SECONDS)

        detail_soup = safe_get(session, doc["url"])
        if detail_soup is None:
            detail = {"obsah": "_Stránka nebyla dostupná._", "prilohy": []}
            att_metadata = []
        else:
            detail = parse_detail(detail_soup, doc["url"])
            # Stáhni přílohy
            if args.with_attachments and detail["prilohy"]:
                att_metadata = download_attachments(
                    session, detail["prilohy"], output_dir, doc["slug"]
                )
            else:
                att_metadata = []

        save_document_md(doc, detail, att_metadata, output_dir)
        processed_docs.append(doc)

    save_index_json(processed_docs, output_dir)
    save_index_md(processed_docs, output_dir)
    log.info("Hotovo. Zpracováno %d nových dokumentů.", len(processed_docs))


if __name__ == "__main__":
    main()
