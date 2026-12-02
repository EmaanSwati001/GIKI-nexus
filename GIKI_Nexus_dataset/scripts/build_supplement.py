"""
Build out/supplement.json from the cached giki.edu.pk pages and the 2025
Undergraduate Prospectus text, to fill gaps in the seed dataset.

Rules (same zero-invention policy as the rest of the dataset):
- Only text that appears in a source is used; every value records its source.
- Existing values are never overwritten. A course field is filled only when the
  source's course name matches the dataset's name for that code.
- Disagreements (different names for one code, different credit totals for one
  program) go to `conflicts` for review instead of being resolved silently.
- Prospectus descriptions are used only when the whole block sits on one page
  and ends at its own "Prerequisite(s)" line, because the PDF's two-column
  layout can splice neighbouring text into blocks that cross pages or columns.

Inputs:
    raw/supplement/index.json + pages/   (fetch_supplement.py)
    raw/supplement/prospectus_2025.txt   (fetch_supplement.py --prospectus)
    out/courses.json, out/programs.json, out/units.json
Usage:
    python3 GIKI_Nexus_dataset/scripts/build_supplement.py
"""

import html
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw" / "supplement"
OUT = ROOT / "out"
SITE = "https://giki.edu.pk"
PROSPECTUS_URL = f"{SITE}/wp-content/uploads/2026/01/Undergraduate-Prospectus-2025.pdf"

CODE_RE = r"[A-Z]{2,4}\s?\d{3}[A-Z]?"
# Only used to decide which codes belong to GIKI units; the unit itself is assigned
# (and labelled as prefix-mapped) by the backend pipeline's COURSE_PREFIX_TO_UNIT_MAP.
UNIT_PREFIXES = {
    "CYS": "fcse", "CSE": "fcse", "AI": "fcse", "CS": "fcse", "CE": "fcse", "DS": "fcse",
    "CY": "fcse", "SE": "fcse", "ME": "fme", "MT": "fbs", "ES": "fbs", "HM": "fbs",
    "PH": "fbs", "EE": "fee", "PE": "fee", "MM": "dmse", "CH": "dche", "CV": "dcve",
    "MS": "mgs", "EM": "mgs",
}


# ---------------------------------------------------------------------------
# Source loading
# ---------------------------------------------------------------------------

def load_pages() -> dict[str, list[str]]:
    """url -> content lines, with site-wide navigation/footer lines removed."""
    index = json.loads((RAW / "index.json").read_text())
    raw: dict[str, list[str]] = {}
    for url, meta in index.items():
        if meta.get("status") != 200 or not meta.get("file"):
            continue
        s = (RAW / "pages" / meta["file"]).read_text(errors="ignore")
        s = re.sub(r"<script.*?</script>|<style.*?</style>|<noscript.*?</noscript>", "", s, flags=re.S)
        s = re.sub(r"<(br|/p|/li|/h\d|/tr|/td|/th|/div|/a)[^>]*>", "\n", s)
        text = html.unescape(re.sub(r"<[^>]+>", " ", s))
        raw[url] = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n") if l.strip()]
    freq = Counter(l for lines in raw.values() for l in set(lines))
    boiler = {l for l, c in freq.items() if c > len(raw) * 0.3}
    return {u: [l for l in lines if l not in boiler] for u, lines in raw.items()}


def load_prospectus() -> list[tuple[int, str]]:
    """(page number, line) pairs from the extracted prospectus text."""
    path = RAW / "prospectus_2025.txt"
    if not path.exists():
        return []
    out, page = [], 0
    for line in path.read_text().split("\n"):
        m = re.match(r"<<<PAGE (\d+)>>>", line)
        if m:
            page = int(m.group(1))
        elif line.strip():
            out.append((page, line.rstrip()))
    return out


def load_seed(name: str, key: str) -> list[dict]:
    return json.loads((OUT / name).read_text())[key]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def norm_code(code: str) -> str:
    return re.sub(r"\s+", "", code.upper())


def norm_name(name: str) -> str:
    n = name.lower().replace("&", " and ")
    n = re.sub(r"\blab(oratory)?\b", "lab", n)
    n = re.sub(r"[^a-z0-9 ]+", " ", n)
    return " ".join(n.split())


def names_match(a: str, b: str) -> bool:
    na, nb = norm_name(a), norm_name(b)
    if not na or not nb:
        return False
    if na == nb or na.replace(" ", "") == nb.replace(" ", ""):
        return True
    ta, tb = set(na.split()), set(nb.split())
    if ("lab" in ta) != ("lab" in tb):
        return False
    return len(ta & tb) / len(ta | tb) >= 0.6


def unit_for(code: str) -> str | None:
    for prefix in sorted(UNIT_PREFIXES, key=len, reverse=True):
        if re.match(rf"^{prefix}(?=\d)", code):
            return UNIT_PREFIXES[prefix]
    return None


def lpc(l: str, p: str, c: str) -> str:
    return f"{l}-{p}-{c}"


def as_lpc(nums) -> tuple[str, str, str] | None:
    """
    Interpret three numbers from a curriculum table as (lecture, lab, credits).
    Tables use either Lec-Lab-Cr or Cr-Lec-Lab order; GIKI credits are
    lecture hours + lab hours / 3, so only an order that adds up is accepted.
    """
    a, b, c = (int(x) for x in nums)
    if c == a + round(b / 3) and c > 0:
        return str(a), str(b), str(c)
    if a == b + round(c / 3) and a > 0:
        return str(b), str(c), str(a)
    return None


def clean_name(name: str) -> str:
    return re.sub(r"[\s*/+†#-]+$", "", name).strip()


ABBREVIATIONS = {"engg": "engineering", "ai": "artificial intelligence", "lab.": "lab", "mgmt": "management"}


def strongly_different(a: str, b: str) -> bool:
    """True only when two names clearly describe different courses."""
    def tokens(n):
        words = []
        for w in norm_name(n).split():
            w = ABBREVIATIONS.get(w, w)
            words += [x[:-1] if len(x) > 4 and x.endswith("s") else x for x in w.split()]
        return {w for w in words if w not in {"lab", "and", "of", "the", "in", "i", "ii", "iii", "to"}}
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb or ta <= tb or tb <= ta:
        return False
    return len(ta & tb) / len(ta | tb) < 0.34


def prospectus_source(page: int) -> str:
    return f"{PROSPECTUS_URL}#page={page}"


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------

def parse_prospectus_rows(lines):
    """Curriculum table rows: 'CS351 Artificial Intelligence 3 0 3 CS222 ...'."""
    row = re.compile(rf"^\s*({CODE_RE}(?:/{CODE_RE})*)\s+([A-Za-z][^0-9]{{2,90}}?)\s+(\d)\s+(\d)\s+(\d)(?:\s|$)")
    found = defaultdict(list)
    for page, line in lines:
        m = row.match(line)
        if m:
            nums = as_lpc((m.group(3), m.group(4), m.group(5)))
            if not nums:
                continue
            for code in m.group(1).split("/"):
                found[norm_code(code)].append({"name": clean_name(m.group(2)), "lpc": nums, "page": page})
    return found


def parse_prospectus_descriptions(lines):
    """Description blocks: 'AI464 Edge AI (3 0 3): text ... Prerequisite(s): ...'."""
    header = re.compile(
        rf"^\s*({CODE_RE}(?:\s*/\s*{CODE_RE})*)\s+(.{{3,120}}?)\s*\(\s*(\d)\s*[-–\s]\s*(\d)\s*[-–\s]\s*(\d)\s*\)\s*:?\s*(.*)$"
    )
    blocks, cur = [], None
    for page, line in lines:
        m = header.match(line)
        if m:
            cur = {
                "codes": [norm_code(c) for c in m.group(1).split("/")],
                "name": clean_name(m.group(2)),
                "lpc": as_lpc((m.group(3), m.group(4), m.group(5))),
                "text": [m.group(6).strip()],
                "page": page,
                "complete": False,
            }
            blocks.append(cur)
            continue
        if cur is None:
            continue
        if page != cur["page"]:
            cur = None  # block runs onto another page: not trusted
            continue
        if re.match(r"^\s*Pre-?requisite", line, re.I):
            cur["prerequisites_raw"] = line.split(":", 1)[-1].strip()
            cur["complete"] = True
            cur = None
            continue
        cur["text"].append(line.strip())
    for b in blocks:
        b["description"] = re.sub(r"\s+", " ", " ".join(b["text"])).strip()
    return blocks


def parse_web_inline_descriptions(pages):
    """'MS151 Introduction to Accounting (3-0-3): description' on department pages."""
    pat = re.compile(rf"^({CODE_RE})\s+(.{{3,120}}?)\s*(?:\((\d)\s*-\s*(\d)\s*-\s*(\d)\))?\s*:\s*(.{{60,}})$")
    found = {}
    for url, lines in pages.items():
        for line in lines:
            m = pat.match(line)
            if m:
                code = norm_code(m.group(1))
                found.setdefault(code, {
                    "name": m.group(2).strip(),
                    "lpc": (m.group(3), m.group(4), m.group(5)) if m.group(3) else None,
                    "description": m.group(6).strip(),
                    "source": url,
                })
    return found


def parse_web_tables(pages):
    """
    Table rows flattened to lines, in either order:
      title / CODE / credits        (degree requirement tables)
      CODE / name / [L / Lab] / credits   (graduate course tables)
    """
    code_line = re.compile(rf"^({CODE_RE})$")
    is_num = re.compile(r"^\d{1,2}$")
    header_words = {"course titles", "course code", "credit hour", "course name", "code", "name",
                    "credit hours", "lecture hours", "lab hours", "pre-reqs", "co-reqs", "s.no.", "course title"}
    found = defaultdict(list)
    for url, lines in pages.items():
        for i, line in enumerate(lines):
            m = code_line.match(line)
            if not m:
                continue
            code = norm_code(m.group(1))
            prev = lines[i - 1] if i > 0 else ""
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            nums = []
            j = i + 1
            # Pattern A: title above, credit below
            if prev and not is_num.match(prev) and prev.lower() not in header_words and is_num.match(nxt) \
                    and not code_line.match(prev) and re.search(r"[a-z]", prev):
                found[code].append({"name": prev, "credit_hours": int(nxt), "source": url})
                continue
            # Pattern B: name below, numbers after it
            if nxt and re.search(r"[a-z]", nxt) and nxt.lower() not in header_words and not code_line.match(nxt):
                j = i + 2
                while j < len(lines) and is_num.match(lines[j]) and len(nums) < 3:
                    nums.append(lines[j]); j += 1
                entry = {"name": nxt, "source": url}
                if len(nums) == 3 and as_lpc(nums):
                    entry["lpc"] = as_lpc(nums); entry["credit_hours"] = int(entry["lpc"][2])
                elif len(nums) == 1:
                    entry["credit_hours"] = int(nums[0])
                found[code].append(entry)
    return found


def parse_web_dash_descriptions(pages):
    """
    Catalogue format used on the DChE course list:
        CH101 – Chemistry, Environment & Climate Change (2-0-2)
        <description paragraph>
    """
    head = re.compile(rf"^({CODE_RE}(?:\s*/\s*{CODE_RE})*)\s*[–—-]\s*(.{{3,120}}?)\s*\((\d)\s*-\s*(\d)\s*-\s*(\d)\)\s*$")
    found = {}
    for url, lines in pages.items():
        for i, line in enumerate(lines):
            m = head.match(line)
            if not m or i + 1 >= len(lines):
                continue
            desc = lines[i + 1]
            if head.match(desc) or len(desc) < 60:
                continue
            for code in re.split(r"\s*/\s*", m.group(1)):
                found.setdefault(norm_code(code), {
                    "name": clean_name(m.group(2)),
                    "lpc": as_lpc((m.group(3), m.group(4), m.group(5))),
                    "description": desc.strip(),
                    "source": url,
                })
    return found


def parse_course_pages(pages):
    """
    giki.edu.pk/course/<slug>/ pages: title, 'Hours: L P C', a description,
    'Pre-requisites: ...'. They carry no course code, so they're matched by name.
    """
    found = []
    for url, lines in pages.items():
        if "/course/" not in url or len(lines) < 4:
            continue
        title = lines[1] if len(lines) > 1 else ""
        try:
            h = next(i for i, l in enumerate(lines) if l.startswith("Hours:") and "XYZ" not in l)
        except StopIteration:
            continue
        body, prereq = [], []
        for l in lines[h + 1:]:
            if l.startswith("Pre-requisites:") or l.startswith("Pre-Requisites:"):
                prereq = [norm_code(c) for c in re.findall(CODE_RE, l.split(":", 1)[1])]
                break
            if l.startswith("Co-requisites:") or l.startswith("Hours:"):
                break
            body.append(l)
        desc = " ".join(body).strip()
        if title and len(desc) >= 60:
            found.append({"name": title, "description": desc, "prerequisites": prereq, "source": url})
    return found


def _norm_ws(text: str) -> str:
    text = re.sub(r"-\s*\n\s*", "-", text)          # keep hyphenated words joined across lines
    return " ".join(text.replace("’", "'").replace("“", '"').replace("”", '"').split())


def verified_split_descriptions(plines) -> dict[str, dict]:
    """
    Accept cached LLM joins of split prospectus blocks only when the text can be
    rebuilt from <= 3 exact spans of the two source pages (each >= 5 words) and
    starts with the block's known opening words. Returns code -> {description, source}.
    """
    cache_path = RAW / "llm_split_descriptions.json"
    if not cache_path.exists():
        return {}
    cache = json.loads(cache_path.read_text())
    by_page: dict[int, str] = defaultdict(str)
    for page, line in plines:
        by_page[page] += line + "\n"
    blocks = {"/".join(b["codes"]): b for b in parse_prospectus_descriptions(plines)}
    out: dict[str, dict] = {}
    for key, entry in cache.items():
        text, block = entry.get("text"), blocks.get(key)
        if not text or not block:
            continue
        source = _norm_ws(by_page[block["page"]] + "\n" + by_page[block["page"] + 1])
        words = _norm_ws(text).split()
        opening = _norm_ws(block["description"]).split()[:8]
        if len(words) < 15 or words[: len(opening)] != opening:
            continue
        spans, i = [], 0
        while i < len(words) and len(spans) <= 3:
            lo, hi = i + 1, len(words)
            best = i
            while lo <= hi:  # longest prefix of the remainder found verbatim in the source
                mid = (lo + hi) // 2
                if " ".join(words[i:mid]) in source:
                    best, lo = mid, mid + 1
                else:
                    hi = mid - 1
            if best - i < 5 and best < len(words):
                spans = []
                break
            spans.append((i, best))
            i = best
        if spans and i == len(words) and len(spans) <= 3:
            description = " ".join(words)
            for code in entry["codes"]:
                out[code] = {"description": description, "name": block["name"],
                             "source": prospectus_source(block["page"]), "spans": len(spans)}
    return out


def first_paragraphs(lines, count=2, min_len=140):
    """First long prose lines (not links, questions, or learning-outcome bullets)."""
    skip = re.compile(r"^(an?\s+)?ability\b|^(PEO|PLO|CLO)\s*\d|^graduates? (will|should)\b|^upon completion|\bPLOs?\b", re.I)
    paras = [l for l in lines if len(l) >= min_len and "http" not in l and not l.endswith("?") and not skip.search(l)]
    return " ".join(paras[:count]) or None


def find_dean(lines):
    for i, line in enumerate(lines):
        m = re.match(r"^Dean,?\s+(.+)$", line)
        if m and i > 0 and re.match(r"^(Prof\.|Dr\.?|Engr\.|Mr\.|Ms\.)", lines[i - 1]):
            return {"name": lines[i - 1], "title": line}
        m = re.search(r"^((?:Prof\.?|Dr\.?)\s[A-Z][A-Za-z.\s]+?)\s*\(Dean\s+([A-Z]+)\)", line)
        if m:
            return {"name": m.group(1).strip(), "title": f"Dean, {m.group(2)}"}
    return None


# ---------------------------------------------------------------------------
# Publications missed by the original profile parser
# ---------------------------------------------------------------------------

PUB_HEADING = re.compile(r"\bpublications?\b|\bjournal papers?\b|\bconference papers?\b|\bresearch papers?\b", re.I)
YEAR = re.compile(r"\b(19[6-9]\d|20[0-3]\d)\b")
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>,;]+[^\s\"<>,;.)\]])")
# A new heading: short, no year, not a citation
NEXT_HEADING = re.compile(
    r"^(courses?|teaching|projects?|patents?|awards?|honou?rs?|supervis|students?|professional|experience|"
    r"memberships?|grants?|funding|contact|education|qualifications?|research interests?|biography|skills|"
    r"administrative|services?|talks|invited|workshops?|editorial|reviewer)",
    re.I,
)


def looks_like_citation(line: str) -> bool:
    words = line.split()
    if len(words) < 8 or not YEAR.search(line):
        return False
    signals = ("“" in line or '"' in line, " et al" in line.lower(), bool(DOI.search(line)),
               bool(re.search(r"\b(journal|conference|proceedings|transactions|ieee|elsevier|springer|vol\.?|pp\.?|issn|isbn)\b", line, re.I)),
               line.count(",") >= 3)
    return sum(signals) >= 2


def pub_type(heading: str, citation: str) -> str:
    text = f"{heading} {citation}".lower()
    if "conference" in heading.lower() or "proceedings" in text:
        return "conference"
    if "patent" in text:
        return "patent"
    if "book" in heading.lower() or "isbn" in text:
        return "book_or_chapter"
    if "journal" in text or "transactions" in text:
        return "journal"
    return "unspecified"


def recover_publications(faculty_ids_without_pubs: set[str]) -> list[dict]:
    """Citations listed under a publications heading on profile pages the original parser skipped."""
    raw_path = ROOT / "raw" / "giki_scrape_raw.json"
    if not raw_path.exists():
        return []
    raw = json.loads(raw_path.read_text())
    found: list[dict] = []
    for prof in raw.get("profiles", []):
        fid = prof.get("slug")
        if fid not in faculty_ids_without_pubs:
            continue
        lines = [l.strip() for l in (prof.get("body") or "").split("\n")]
        heading, collecting, seen = "", False, set()
        for line in lines:
            if not line:
                continue
            if len(line) < 90 and PUB_HEADING.search(line) and not YEAR.search(line):
                heading, collecting = line, True
                continue
            if not collecting:
                continue
            if len(line) < 60 and NEXT_HEADING.match(line):
                collecting = False
                continue
            # Drop list markers: "1.", "•", "[12]", "[Y1][J31]", "[C13 ]"
            text = re.sub(r"^\s*((\[[^\]]{1,8}\]\s*)+|\d+[.)]|[•●▪\-–*])\s*", "", line).strip()
            if looks_like_citation(text) and text.lower() not in seen:
                seen.add(text.lower())
                years = [int(y) for y in YEAR.findall(text)]
                doi = DOI.search(text)
                found.append({
                    "faculty_id": fid,
                    "citation": text,
                    "type": pub_type(heading, text),
                    "section_heading": heading,
                    "year": max(y for y in years if y <= 2027) if years else None,
                    "doi": doi.group(1) if doi else None,
                    "source": prof.get("url"),
                })
    return found


# ---------------------------------------------------------------------------
# Hand-checked page selections (each quote must appear on the cached page)
# ---------------------------------------------------------------------------

UNIT_SOURCES = {
    "fcse": [f"{SITE}/fcse/"],
    "fee": [f"{SITE}/fee/fee-undergraduate/", f"{SITE}/fee/"],
    "fme": [f"{SITE}/fme/"],
    "fbs": [f"{SITE}/fbs/", f"{SITE}/fbs/fes-undergraduate/"],
    "fmce": [f"{SITE}/fmce/dche/", f"{SITE}/fmce/"],
    "dmse": [f"{SITE}/fmce/dmse/dmse-undergraduate/"],
    "dche": [f"{SITE}/fmce/dche/dche-undergraduate/", f"{SITE}/fmce/dche/"],
    "dcve": [f"{SITE}/dce/", f"{SITE}/dce/undergraduate/"],
    "mgs": [f"{SITE}/mgs/"],
}

PROGRAM_PAGES = {  # existing undergraduate program id -> page with its own description
    "bs-computer-science": f"{SITE}/fcse/fcs-undergraduate/bs-cs/",
    "bs-artificial-intelligence": f"{SITE}/fcse/fcs-undergraduate/bs-ai/",
    "bs-computer-engineering": f"{SITE}/fcse/fcs-undergraduate/bs-ce/",
    "bs-data-science": f"{SITE}/fcse/fcs-undergraduate/bs-data-science/",
    "bs-management-sciences": f"{SITE}/mgs/mgs-undergraduate/",
    "bs-mechanical-engineering": f"{SITE}/fme/",
    "bs-chemical-engineering": f"{SITE}/fmce/dche/dche-undergraduate/",
    "bs-civil-engineering": f"{SITE}/dce/undergraduate/",
}

PROGRAM_TOTAL_PAGES = {  # program id -> pages stating its total credit requirement
    "bs-chemical-engineering": [f"{SITE}/fmce/dche/dche-undergraduate/", f"{SITE}/fmce/dche/dche-undergraduate/degree-requirement/"],
    "bs-mechanical-engineering": [f"{SITE}/fme/fme-undergraduate/", f"{SITE}/fme/fme-undergraduate/degree-requirements/"],
    "bs-materials-engineering": [f"{SITE}/fmce/dmse/dmse-undergraduate/", f"{SITE}/fmce/dmse/dmse-undergraduate/degree-requiremnt/"],
}

NEW_PROGRAMS = [
    {
        "id": "bs-materials-engineering", "name": "BS Materials Engineering", "unit": "dmse", "level": "BS",
        "source_url": f"{SITE}/fmce/dmse/dmse-undergraduate/",
        "evidence": "The Department offers 4 year BS program in Materials Engineering",
        "specializations": ["Specialization in Manufacturing", "Specialization in Nanotechnology"],
    },
    {
        "id": "bs-engineering-sciences", "name": "BS Engineering Sciences", "unit": "fbs", "level": "BS",
        "source_url": f"{SITE}/fbs/fes-undergraduate/",
        "evidence": "Bachelor of Science in Engineering Sciences is a unique multidisciplinary Engineering Program",
    },
    # Graduate programs
    *[
        {"id": f"{lvl.lower()}-{slug}", "name": f"{lvl} {name}", "unit": "fcse", "level": lvl,
         "source_url": f"{SITE}/fcse/fcs-graduate/",
         "evidence": "leading to both Master’s (MS) and Doctor of Philosophy (PhD) degrees in Computer Science and Computer Engineering"}
        for lvl in ("MS", "PhD") for slug, name in (("computer-science", "Computer Science"), ("computer-engineering", "Computer Engineering"))
    ],
    *[
        {"id": f"{lvl.lower()}-electrical-engineering", "name": f"{lvl} Electrical Engineering", "unit": "fee", "level": lvl,
         "source_url": f"{SITE}/fee/fee-graduate/",
         "evidence": "Graduate program can be pursued in FEE with specialization in one of the following three areas",
         "specializations": ["Microelectronics, MEMS and ASIC Design", "Power and Control System", "Communication and Digital Signal Processing"]}
        for lvl in ("MS", "PhD")
    ],
    *[
        {"id": f"{lvl.lower()}-mechanical-engineering", "name": f"{lvl} Mechanical Engineering", "unit": "fme", "level": lvl,
         "source_url": f"{SITE}/fme/fme-graduate/",
         "evidence": "Graduate program can be pursued in the Faculty of Mechanical Engineering (FME)",
         "specializations": ["Design and Manufacturing", "Thermo-Fluids", "Robotics & Intelligent Systems"]}
        for lvl in ("MS", "PhD")
    ],
    *[
        {"id": f"{lvl.lower()}-materials-engineering", "name": f"{lvl} Materials Engineering", "unit": "dmse", "level": lvl,
         "source_url": f"{SITE}/fmce/dmse/dmse-graduate/",
         "evidence": "Applicants for admission in MS and PhD program in Materials Engineering",
         "description": None}  # page intro is admissions guidance, not a program description
        for lvl in ("MS", "PhD")
    ],
    *[
        {"id": f"{lvl.lower()}-chemical-engineering", "name": f"{lvl} Chemical Engineering", "unit": "dche", "level": lvl,
         "source_url": f"{SITE}/fmce/dche/dche-graduate/degree-requirement/",
         "evidence": "MS Thesis" if lvl == "MS" else "PhD Dissertation"}
        for lvl in ("MS", "PhD")
    ],
    *[
        {"id": f"{lvl.lower()}-{slug}", "name": f"{lvl} {name}", "unit": "fbs", "level": lvl,
         "source_url": f"{SITE}/fbs/fes-graduate/",
         "evidence": "We offer MS and PhD degree programs in the following exciting fields",
         **({"specializations": ["Photonics", "Digital Systems", "Signal Processing"]} if slug == "engineering-sciences" else {})}
        for lvl in ("MS", "PhD")
        for slug, name in (("applied-mathematics", "Applied Mathematics"), ("applied-physics", "Applied Physics"),
                           ("engineering-sciences", "Engineering Sciences"))
    ],
    {
        "id": "ms-engineering-management", "name": "MS Engineering Management", "unit": "mgs", "level": "MS",
        "source_url": f"{SITE}/mgs/mgs-graduate/",
        "evidence": "The MS degree in Interfaculty Engineering Management Program",
    },
]


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def main() -> int:
    pages = load_pages()
    plines = load_prospectus()
    courses = load_seed("courses.json", "courses")
    programs = load_seed("programs.json", "programs")
    units = load_seed("units.json", "units")
    known = {c["code"]: c for c in courses}
    conflicts: list[dict] = []

    rows = parse_prospectus_rows(plines)
    blocks = parse_prospectus_descriptions(plines)
    inline = parse_web_inline_descriptions(pages)
    tables = parse_web_tables(pages)

    dash = parse_web_dash_descriptions(pages)
    split_joined = verified_split_descriptions(plines)
    course_pages = parse_course_pages(pages)

    def course_page_for(course: dict):
        """The course page whose title matches this course, disambiguated by prerequisites."""
        name = course.get("name") or ""
        candidates = [cp for cp in course_pages if names_match(cp["name"], name)]
        if len(candidates) > 1:
            prereqs = set(course.get("prerequisites") or [])
            candidates = [cp for cp in candidates if set(cp["prerequisites"]) == prereqs] or []
        if len(candidates) != 1:
            return None
        # The same page must not match another catalog course with this name and prerequisites
        twins = [c for c in courses if c is not course and names_match(c.get("name") or "", name)
                 and set(c.get("prerequisites") or []) == set(candidates[0]["prerequisites"])]
        return None if twins else candidates[0]

    desc_by_code = defaultdict(list)
    for b in blocks:
        for code in b["codes"]:
            desc_by_code[code].append(b)

    # --- Course gap filling -------------------------------------------------
    course_updates: dict[str, dict] = {}
    for c in courses:
        code, name = c["code"], c.get("name") or ""
        upd: dict = {}
        if not c.get("description"):
            w = inline.get(code) or dash.get(code)
            cp = None if (w and names_match(w["name"], name)) else course_page_for(c)
            if w and names_match(w["name"], name):
                upd["description"] = w["description"]; upd["description_source"] = w["source"]
            elif cp:
                upd["description"] = cp["description"]; upd["description_source"] = cp["source"]
            else:
                for b in desc_by_code.get(code, []):
                    if b["complete"] and len(b["description"]) >= 80 and names_match(b["name"], name):
                        upd["description"] = b["description"]
                        upd["description_source"] = prospectus_source(b["page"])
                        break
                else:
                    j = split_joined.get(code)
                    if j and names_match(j["name"], name):
                        upd["description"] = j["description"]; upd["description_source"] = j["source"]
        if not c.get("credits") and not c.get("credit_hours"):
            for r in rows.get(code, []):
                if names_match(r["name"], name):
                    upd["credits"] = lpc(*r["lpc"]); upd["credit_hours"] = int(r["lpc"][2])
                    upd["credits_source"] = prospectus_source(r["page"])
                    break
            else:
                for t in tables.get(code, []):
                    if t.get("credit_hours") is not None and names_match(t["name"], name):
                        if t.get("lpc"):
                            upd["credits"] = lpc(*t["lpc"])
                        upd["credit_hours"] = t["credit_hours"]; upd["credits_source"] = t["source"]
                        break
        if upd:
            course_updates[code] = upd

        # Same code, different course name in the prospectus tables
        other = {r["name"] for r in rows.get(code, []) if strongly_different(r["name"], name)}
        if name and other:
            conflicts.append({
                "type": "course_name_mismatch", "code": code, "dataset_name": name,
                "other_names": sorted(other)[:5],
                "sources": sorted({prospectus_source(r["page"]) for r in rows.get(code, [])
                                   if r["name"] in other})[:5],
            })

    # --- New courses --------------------------------------------------------
    new_courses: dict[str, dict] = {}
    for b in blocks:
        for code in b["codes"]:
            if code in known or code in new_courses or not unit_for(code):
                continue
            entry = {
                "code": code, "name": b["name"],
                **({"credits": lpc(*b["lpc"]), "credit_hours": int(b["lpc"][2])} if b["lpc"] else {}),
                "level": "graduate" if int(re.search(r"\d{3}", code).group()[0]) >= 5 else "undergraduate",
                "credits_source": prospectus_source(b["page"]), "data_source": "prospectus_2025",
            }
            if b["complete"] and len(b["description"]) >= 80:
                entry["description"] = b["description"]; entry["description_source"] = prospectus_source(b["page"])
                if b.get("prerequisites_raw"):
                    entry["prerequisites_raw"] = b["prerequisites_raw"]
            new_courses[code] = entry
    for code, entries in tables.items():
        if code in known or code in new_courses or not unit_for(code):
            continue
        level_digit = int(re.search(r"\d{3}", code).group()[0])
        if level_digit < 5:
            continue  # undergraduate table rows only fill gaps; unknown UG codes may be typos
        e = next((x for x in entries if x.get("credit_hours") is not None), entries[0])
        new = {"code": code, "name": clean_name(e["name"]), "level": "graduate",
               "credits_source": e["source"], "data_source": "giki_website"}
        if e.get("credit_hours") is not None:
            new["credit_hours"] = e["credit_hours"]
        if e.get("lpc"):
            new["credits"] = lpc(*e["lpc"])
        if code in inline:
            new["description"] = inline[code]["description"]; new["description_source"] = inline[code]["source"]
        new_courses[code] = new

    # Descriptions for added courses from the DChE catalogue or course pages
    for code, entry in new_courses.items():
        if entry.get("description"):
            continue
        j = split_joined.get(code)
        if j and names_match(j["name"], entry["name"]):
            entry["description"] = j["description"]; entry["description_source"] = j["source"]
            continue
        d = dash.get(code)
        if d and names_match(d["name"], entry["name"]):
            entry["description"] = d["description"]; entry["description_source"] = d["source"]
            continue
        matches = [cp for cp in course_pages if names_match(cp["name"], entry["name"])]
        same_name = [c for c in list(courses) + list(new_courses.values())
                     if c is not entry and names_match(c.get("name") or "", entry["name"])]
        if len(matches) == 1 and not same_name:
            entry["description"] = matches[0]["description"]; entry["description_source"] = matches[0]["source"]

    # --- Units --------------------------------------------------------------
    unit_updates: dict[str, dict] = {}
    for u in units:
        for url in UNIT_SOURCES.get(u["id"], []):
            lines = pages.get(url)
            if not lines:
                continue
            upd = unit_updates.setdefault(u["id"], {})
            if "description" not in upd:
                d = first_paragraphs(lines, count=1)
                if d:
                    upd["description"] = d; upd["description_source"] = url
            if "head" not in upd:
                dean = find_dean(lines)
                if dean:
                    upd["head"] = dean; upd["head_source"] = url
            if "website" not in upd:
                upd["website"] = url
        if u["id"] in unit_updates and not unit_updates[u["id"]]:
            del unit_updates[u["id"]]

    # --- Programs -----------------------------------------------------------
    program_updates: dict[str, dict] = {}
    for pid, url in PROGRAM_PAGES.items():
        lines = pages.get(url)
        if lines and any(p["id"] == pid for p in programs):
            d = first_paragraphs(lines, count=1, min_len=120)
            if d:
                program_updates.setdefault(pid, {}).update({"description": d, "description_source": url, "level": "BS"})
    for p in programs:
        program_updates.setdefault(p["id"], {}).setdefault("level", "BS")

    totals: dict[str, list] = {}
    for pid, urls in PROGRAM_TOTAL_PAGES.items():
        for url in urls:
            for line in pages.get(url, []):
                m = re.search(r"Total Requirements?\s*\((\d{3}) Credit Hours\)", line)
                if m:
                    totals.setdefault(pid, []).append({"credit_hours": int(m.group(1)), "source": url})
    for pid, vals in totals.items():
        distinct = sorted({v["credit_hours"] for v in vals})
        target = program_updates.setdefault(pid, {})
        if len(distinct) == 1:
            target["total_credit_hours"] = distinct[0]; target["total_credit_hours_source"] = vals[0]["source"]
        else:
            target["total_credit_hours_reported"] = vals
            conflicts.append({"type": "program_total_credit_mismatch", "program": pid, "values": vals})

    new_programs = []
    for np_ in NEW_PROGRAMS:
        lines = pages.get(np_["source_url"], [])
        if not any(np_["evidence"] in l for l in lines):
            print(f"  ! evidence not found, skipping {np_['id']}: {np_['evidence']!r}", file=sys.stderr)
            continue
        entry = {k: v for k, v in np_.items()}
        if "description" not in entry and np_["level"] == "BS":
            d = first_paragraphs(lines, count=1, min_len=120)
            if d:
                entry["description"] = d
        if np_["id"] in program_updates:
            entry.update({k: v for k, v in program_updates.pop(np_["id"]).items() if k not in entry})
        new_programs.append(entry)
    # Graduate program descriptions: the page's introduction, shared by MS and PhD
    for entry in new_programs:
        if entry["level"] != "BS" and "description" not in entry:  # explicit None = leave empty
            d = first_paragraphs(pages.get(entry["source_url"], []), count=1, min_len=160)
            if d:
                entry["description"] = d
        entry["description_source"] = entry["source_url"] if entry.get("description") else None

    seed_pubs = load_seed("publications.json", "publications")
    faculty_seed = load_seed("faculty.json", "faculty")
    with_pubs = {p["faculty_id"] for p in seed_pubs}
    new_publications = recover_publications({f["id"] for f in faculty_seed if f["id"] not in with_pubs})

    supplement = {
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sources": ["giki.edu.pk department and program pages", PROSPECTUS_URL],
            "policy": "Fills missing fields only; never overwrites. Conflicts are listed, not resolved.",
            "counts": {
                "course_updates": len(course_updates),
                "course_descriptions_added": sum("description" in v for v in course_updates.values()),
                "new_courses_with_description": sum(1 for c in new_courses.values() if c.get("description")),
                "course_credits_added": sum("credit_hours" in v for v in course_updates.values()),
                "new_courses": len(new_courses),
                "unit_updates": len(unit_updates),
                "program_updates": sum(1 for v in program_updates.values() if set(v) - {"level"}),
                "new_programs": len(new_programs),
                "new_publications": len(new_publications),
                "faculty_with_new_publications": len({p["faculty_id"] for p in new_publications}),
                "conflicts": len(conflicts),
            },
        },
        "course_updates": course_updates,
        "new_courses": sorted(new_courses.values(), key=lambda c: c["code"]),
        "unit_updates": unit_updates,
        "program_updates": program_updates,
        "new_programs": new_programs,
        "new_publications": new_publications,
        "conflicts": conflicts,
    }
    (OUT / "supplement.json").write_text(json.dumps(supplement, indent=1, ensure_ascii=False))
    print(json.dumps(supplement["meta"]["counts"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
