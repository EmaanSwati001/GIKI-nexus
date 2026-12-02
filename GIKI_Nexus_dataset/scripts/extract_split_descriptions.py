"""
Recover prospectus course descriptions that run across a page or column break.

The 2025 prospectus is a two-column PDF; when a description continues in the
other column or on the next page, plain text extraction splits it. This script
asks the configured LLM (Gemini/Groq, via the backend client and .env) to join
the pieces of each split block *verbatim*, and caches the answers in
raw/supplement/llm_split_descriptions.json.

The LLM is only a helper: build_supplement.py accepts a cached answer only if
it can be rebuilt from at most three exact spans of the two source pages and
starts with the block's known opening text. Anything else is ignored, so no
LLM-written wording can enter the dataset.

Usage:
    python3 GIKI_Nexus_dataset/scripts/extract_split_descriptions.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))
sys.path.insert(0, str(ROOT / "scripts"))

import build_supplement as bs  # noqa: E402
from backend.app.services.llm_client import UnifiedLLMClient  # noqa: E402

CACHE = ROOT / "raw" / "supplement" / "llm_split_descriptions.json"

SYSTEM = (
    "You extract text from a university prospectus. Return the course description "
    "exactly as printed, word for word, joining its pieces in reading order. The "
    "description may continue in the other column or on the next page; skip page "
    "headers, page numbers and other courses' text. Stop before 'Prerequisite(s)'. "
    "Do not paraphrase, summarise, correct or add anything. Reply with only the text, "
    "or NONE if you cannot find the continuation."
)


def page_text(lines, page):
    return "\n".join(l for p, l in lines if p == page)


def main() -> int:
    lines = bs.load_prospectus()
    blocks = bs.parse_prospectus_descriptions(lines)
    courses = {c["code"]: c for c in bs.load_seed("courses.json", "courses")}
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    llm = UnifiedLLMClient()
    if not llm.status().get("active_provider"):
        print("No LLM key configured (GEMINI_API_KEY / GROQ_API_KEY); nothing to do.")
        return 1

    todo = []
    for b in blocks:
        if b["complete"]:
            continue
        codes = [c for c in b["codes"] if not (courses.get(c) or {}).get("description")]
        if codes:
            todo.append((b, codes))
    print(f"{len(todo)} split blocks to recover")

    for b, codes in todo:
        key = "/".join(b["codes"])
        if key in cache:
            continue
        source = page_text(lines, b["page"]) + "\n" + page_text(lines, b["page"] + 1)
        prompt = (
            f"Course: {key} {b['name']}\n"
            f"It begins: \"{b['description'][:200]}\"\n\n"
            f"PAGES:\n{source}"
        )
        res = llm.generate(SYSTEM, prompt, role="synthesis", temperature=0.0, max_tokens=700)
        text = (res.text.strip() if res else "")
        cache[key] = {
            "codes": b["codes"],
            "name": b["name"],
            "page": b["page"],
            "text": None if not text or text.upper().startswith("NONE") else text,
            "model": f"{res.provider}:{res.model}" if res else None,
        }
        print(f"  {key}: {'ok' if cache[key]['text'] else 'none'}")
        CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False))

    CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
