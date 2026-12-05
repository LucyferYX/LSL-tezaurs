"""
local_inflections.py — fetch inflected forms for Latvian lemmas from the local
Tēzaurs wordforms XML, without hitting tezaurs.lv.

Returns the same ~20 core forms that the tezaurs.lv "Locīšana" web table shows,
not the full 500+ theoretical paradigm. Use this as a fallback when tezaurs.lv
times you out, not as a wholesale replacement for get_batch.py.

Usage:
    python local_inflections.py saule
    python local_inflections.py iet strādāt meitene

All lemmas are looked up in a single file scan (one mmap open, linear pass).

Source: Tēzaurs.lv 2026 (Summer Edition)/tezaurs_2026_3_wordforms_tei.xml
"""

import mmap
import os
import re
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XML_PATH = os.path.join(_ROOT, r"Tēzaurs.lv 2026 (Summer Edition)", "tezaurs_2026_3_wordforms_tei.xml")

ENTRY_START = b"  <entry "
ENTRY_END   = b"  </entry>"

# Match a single <form type="inflection">...</form> block
FORM_BLOCK_PAT = re.compile(rb"<form type=\"inflection\">(.*?)</form>", re.DOTALL)
ORTH_PAT       = re.compile(rb"<orth>([^<]+)</orth>")
GRAM_PAT       = re.compile(rb'<gram type="([^"]+)">([^<]+)</gram>')

# Categories that mark "derived" or "extended" forms we don't want.
# We keep only forms whose gram tags do NOT include any of these.
SKIP_GRAM_VALUES = {
    # participle comparatives and superlatives
    "Salīdzināmā pakāpe", "Vispārākā pakāpe",
    # verbal nouns (iešana etc.)
    "Divdabis",           # participles in general — keep only if core tense/case
    # negated forms (neiet, neeju ...) — handled separately as ne- words
    "Noliegums",
    # vis- superlatives are tagged under Vispārākā pakāpe (covered above)
}

# Core Divdabis sub-types we DO want to keep (present/past active participle
# nominative forms, useful for dictionary coverage):
# Actually for the batch workflow we only need the lemma + basic conjugation;
# all participle declensions are noise. Skip ALL Divdabis.

def is_core_form(gram_pairs: list[tuple[str, str]]) -> bool:
    """Return True if this inflection form is a core form (not extended/derived)."""
    gram = {k: v for k, v in gram_pairs}
    # Drop negated forms
    if gram.get("Noliegums") == "Jā":
        return False
    # Drop verbal nouns (Lietvārds sub-type inside a verb entry)
    # These show up with Vārdšķira=Lietvārds inside a verb's block
    vsk = gram.get("Vārdšķira", "")
    # Drop comparative/superlative
    pakape = gram.get("Pakāpe", "")
    if pakape in ("Salīdzināmā", "Vispārākā"):
        return False
    # Drop all participle (Divdabis) forms — they inflate count massively
    if vsk == "Divdabis":
        return False
    # Drop verbal nouns inside verb entries
    if vsk == "Lietvārds" and gram.get("Izteiksme") is None and gram.get("Laiks") is None:
        # It's a standalone noun form inside a verb entry = verbal noun
        # But we keep it if it's actually the lemma's own noun paradigm
        pass  # let through — could be a noun lemma
    return True


def extract_core_forms(block: bytes) -> list[str]:
    """Extract deduplicated core inflected forms from an <entry> block."""
    seen = set()
    result = []

    # Always include the lemma itself first
    lemma_match = re.search(rb'<orth type="lemma">([^<]+)</orth>', block)
    if lemma_match:
        lemma_text = lemma_match.group(1).decode("utf-8")
        seen.add(lemma_text)
        result.append(lemma_text)

    for form_block in FORM_BLOCK_PAT.finditer(block):
        fb = form_block.group(1)
        orth_match = ORTH_PAT.search(fb)
        if not orth_match:
            continue
        text = orth_match.group(1).decode("utf-8").strip()
        if not text or text in seen:
            continue

        gram_pairs = [(k.decode("utf-8"), v.decode("utf-8"))
                      for k, v in GRAM_PAT.findall(fb)]

        if is_core_form(gram_pairs):
            seen.add(text)
            result.append(text)

    return result


def find_all_inflections(lemmas: list[str]) -> dict[str, list[str] | None]:
    """Return {lemma: [forms]} for all requested lemmas in one linear mmap scan.

    For ne- lemmas not found as their own XML entry (e.g. nesaprast), the base
    verb's forms are looked up and each form is prefixed with "ne".
    """
    # Separate ne- words that may need base-verb fallback
    ne_fallback: dict[str, str] = {}  # ne-lemma -> base lemma
    lookup_lemmas = list(lemmas)
    for lemma in lemmas:
        if lemma.startswith("ne") and len(lemma) > 3:
            ne_fallback[lemma] = lemma[2:]  # will try base if ne-lemma not found

    # Also look up all base verbs needed for fallback (add to scan set)
    base_needed = set(ne_fallback.values()) - set(lemmas)
    lookup_lemmas = list(set(lookup_lemmas) | base_needed)

    sorted_lemmas = sorted(lookup_lemmas, key=lambda w: w.lower())
    needles = {
        lemma: b'<orth type="lemma">' + lemma.encode("utf-8") + b"</orth>"
        for lemma in lookup_lemmas
    }
    raw_results: dict[str, list[str] | None] = {lemma: None for lemma in lookup_lemmas}

    with open(XML_PATH, "rb") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        cursor = 0

        for lemma in sorted_lemmas:
            needle = needles[lemma]
            pos = mm.find(needle, cursor)
            if pos == -1:
                continue

            start = mm.rfind(ENTRY_START, cursor, pos)
            if start == -1:
                continue

            end = mm.find(ENTRY_END, pos)
            if end == -1:
                continue
            end += len(ENTRY_END)

            mm.seek(start)
            block = mm.read(end - start)
            raw_results[lemma] = extract_core_forms(block)
            cursor = end

        mm.close()

    # Build final results: for originally-requested lemmas only
    results: dict[str, list[str] | None] = {lemma: None for lemma in lemmas}
    for lemma in lemmas:
        if raw_results.get(lemma) is not None:
            results[lemma] = raw_results[lemma]
        elif lemma in ne_fallback:
            base = ne_fallback[lemma]
            base_forms = raw_results.get(base)
            if base_forms:
                seen: set[str] = set()
                ne_forms: list[str] = []
                for f in base_forms:
                    nf = "ne" + f
                    if nf not in seen:
                        seen.add(nf)
                        ne_forms.append(nf)
                results[lemma] = ne_forms if ne_forms else None

    return results


def main():
    import json as _json

    args = sys.argv[1:]
    if not args:
        print("Usage: python local_inflections.py [--json] word1 [word2 ...]")
        sys.exit(1)

    json_mode = "--json" in args
    lemmas = [a for a in args if a != "--json"]

    if not lemmas:
        print("Usage: python local_inflections.py [--json] word1 [word2 ...]")
        sys.exit(1)

    if not json_mode:
        print(f"Looking up {len(lemmas)} lemma(s) in local XML...\n")

    results = find_all_inflections(lemmas)

    if json_mode:
        # Emit clean JSON: {word: [forms]} — NOT FOUND words are omitted
        out = {lemma: forms for lemma, forms in results.items() if forms is not None}
        print(_json.dumps(out, ensure_ascii=False))
    else:
        for lemma in lemmas:
            forms = results[lemma]
            if forms is None:
                print(f"{lemma}: NOT FOUND in local XML")
            else:
                print(f"{lemma} ({len(forms)} forms): {forms}")
            print()


if __name__ == "__main__":
    main()
