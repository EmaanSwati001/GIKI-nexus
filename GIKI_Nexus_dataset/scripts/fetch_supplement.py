"""
Fetch supplementary pages from giki.edu.pk to fill gaps in the seed dataset
(unit overviews, program pages, graduate programs, course descriptions).

Pages are cached verbatim under raw/supplement/pages/ with an index.json
(url -> file, status, fetched_at), so parsing (build_supplement.py) can be
re-run without hitting the site again.

Polite by default: honours robots.txt, one request per second, identifies
itself generically, and skips pages already cached unless --refresh is given.

Usage:
    python3 GIKI_Nexus_dataset/scripts/fetch_supplement.py               # fetch the page list
    python3 GIKI_Nexus_dataset/scripts/fetch_supplement.py --refresh     # re-download everything
    python3 GIKI_Nexus_dataset/scripts/fetch_supplement.py --prospectus  # PDF -> prospectus_2025.txt

The prospectus PDF (~25 MB) is kept out of git (raw/supplement/pdf/); its
extracted text and SHA-256 are committed so builds don't need the PDF.
"""

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path

import httpx

PROSPECTUS_URL = "https://giki.edu.pk/wp-content/uploads/2026/01/Undergraduate-Prospectus-2025.pdf"

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "raw" / "supplement" / "pdf"
PROSPECTUS_TXT = ROOT / "raw" / "supplement" / "prospectus_2025.txt"
CACHE = ROOT / "raw" / "supplement" / "pages"
INDEX = ROOT / "raw" / "supplement" / "index.json"
SITE = "https://giki.edu.pk"
USER_AGENT = "Mozilla/5.0 (compatible; giki-nexus-dataset-refresh)"
DELAY_SECONDS = 1.0

# Unit sections whose pages describe units, programs, degree requirements and courses
UNIT_PATHS = ("fcse", "fee", "fme", "fbs", "fmce", "mgs", "dce", "dcve", "civil")
EXTRA_PAGES = [
    f"{SITE}/2026/01/06/undergraduate-prospectus-2025/",
    f"{SITE}/admissions/",
    f"{SITE}/graduate-admissions/",
    # Civil Engineering pages aren't all in the sitemap
    f"{SITE}/dce/",
    f"{SITE}/dce/undergraduate/",
    f"{SITE}/dce/graduate/",
    f"{SITE}/dce/degree-requirements/",
    f"{SITE}/services-by-department-of-civil-engineering/",
]
# Section pages that never hold academic content
SKIP_PATTERNS = re.compile(r"gallery|news-letter|newsletter|alumni|meet-our-graduates|feedback|societ", re.I)


def sitemap_urls(client: httpx.Client) -> list[str]:
    index = client.get(f"{SITE}/sitemap_index.xml").text
    maps = re.findall(r"<loc>([^<]+)</loc>", index)
    urls: list[str] = []
    for m in maps:
        if not re.search(r"/(page|department|portfolio)-sitemap", m):
            continue  # posts, personnel and the (dead) course pages aren't needed
        urls += re.findall(r"<loc>([^<]+)</loc>", client.get(m).text)
        time.sleep(DELAY_SECONDS)
    return urls


def wanted(url: str) -> bool:
    path = url.replace(SITE, "")
    first = path.strip("/").split("/")[0] if path.strip("/") else ""
    return (first in UNIT_PATHS or "/department/" in path) and not SKIP_PATTERNS.search(path)


def cache_name(url: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", url.replace(SITE, "").lower()).strip("-") or "home"
    return f"{slug[:80]}-{hashlib.sha1(url.encode()).hexdigest()[:8]}.html"


def fetch_prospectus(client: httpx.Client) -> None:
    """Download the prospectus PDF (if missing) and extract its text page by page."""
    from pypdf import PdfReader  # only needed for this step

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    pdf = PDF_DIR / "Undergraduate-Prospectus-2025.pdf"
    if not pdf.exists():
        print(f"Downloading {PROSPECTUS_URL}")
        pdf.write_bytes(client.get(PROSPECTUS_URL).content)
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    reader = PdfReader(str(pdf))
    parts = [f"# Source: {PROSPECTUS_URL}\n# SHA-256: {digest}\n"]
    for i, page in enumerate(reader.pages):
        parts.append(f"<<<PAGE {i + 1}>>>\n{page.extract_text() or ''}")
    PROSPECTUS_TXT.write_text("\n".join(parts))
    print(f"Extracted {len(reader.pages)} pages to {PROSPECTUS_TXT}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-download pages already cached")
    ap.add_argument("--url", action="append", default=[], help="fetch only these URLs (repeatable)")
    ap.add_argument("--prospectus", action="store_true", help="download the prospectus PDF and extract its text")
    args = ap.parse_args()

    if args.prospectus:
        with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=300.0, follow_redirects=True) as client:
            fetch_prospectus(client)
        return 0

    CACHE.mkdir(parents=True, exist_ok=True)
    index = json.loads(INDEX.read_text()) if INDEX.exists() else {}

    robots = urllib.robotparser.RobotFileParser(f"{SITE}/robots.txt")
    robots.read()

    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30.0, follow_redirects=True) as client:
        if args.url:
            targets = args.url
        else:
            targets = sorted({u for u in sitemap_urls(client) if wanted(u)} | set(EXTRA_PAGES))
        print(f"{len(targets)} pages to check")

        for i, url in enumerate(targets, 1):
            if not robots.can_fetch(USER_AGENT, url):
                print(f"  skip (robots.txt): {url}")
                continue
            if url in index and index[url].get("status") == 200 and not args.refresh:
                continue
            try:
                resp = client.get(url)
            except httpx.HTTPError as exc:
                print(f"  error {type(exc).__name__}: {url}")
                index[url] = {"status": None, "error": type(exc).__name__}
                continue
            name = cache_name(url)
            if resp.status_code == 200:
                (CACHE / name).write_bytes(resp.content)
            index[url] = {
                "file": name if resp.status_code == 200 else None,
                "status": resp.status_code,
                "final_url": str(resp.url),
                "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            print(f"  [{i}/{len(targets)}] {resp.status_code} {url}")
            INDEX.write_text(json.dumps(index, indent=1, sort_keys=True))
            time.sleep(DELAY_SECONDS)

    INDEX.write_text(json.dumps(index, indent=1, sort_keys=True))
    ok = sum(1 for v in index.values() if v.get("status") == 200)
    print(f"Cached {ok} pages in {CACHE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
