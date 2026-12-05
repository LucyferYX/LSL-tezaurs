# get_batch.py
import csv
import json
import os
import argparse
import re
import mmap

BATCH_SIZE = 20
EXTRA_WORDS_FORCE = False  # if True, include EXTRA_WORDS even if already in lsl_dict.json
EXTRA_WORDS = (
    "rīt, stacija, grādi, deguns, brilles, mēle, eiropa, apvienība, apvienojums, kopums, kopā, eksponāts, rekvizīts, nedzirdēt"
)  # comma-separated words to always include in next batch

# --- Local XML inflection lookup (replaces tezaurs.lv fetch) ---
_XML_PATH = r"Tēzaurs.lv 2026 (Summer Edition)\tezaurs_2026_3_wordforms_tei.xml"
_TOOLS_DIR = "tools"
_ENTRY_START = b"  <entry "
_ENTRY_END   = b"  </entry>"
_FORM_BLOCK_PAT = re.compile(rb"<form type=\"inflection\">(.*?)</form>", re.DOTALL)
_ORTH_IN_FORM   = re.compile(rb"<orth>([^<]+)</orth>")
_LEMMA_ORTH_PAT = re.compile(rb'<orth type="lemma">([^<]+)</orth>')
_GRAM_PAT       = re.compile(rb'<gram type="([^"]+)">([^<]+)</gram>')

# Lazily-built index: lemma (bytes) -> (entry_start, entry_end) byte offsets.
# Built once on first call to fetch_inflections_bulk(); all lookups reuse it.
_xml_mm: mmap.mmap | None = None
_xml_index: dict[bytes, tuple[int, int]] | None = None



_XML_INDEX_CACHE = os.path.join(_TOOLS_DIR, "xml_index_cache.json")


def _build_xml_index() -> None:
    global _xml_mm, _xml_index
    f = open(_XML_PATH, "rb")
    _xml_mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)

    # Load from cache if it exists and is newer than the XML file
    if os.path.exists(_XML_INDEX_CACHE):
        xml_mtime = os.path.getmtime(_XML_PATH)
        cache_mtime = os.path.getmtime(_XML_INDEX_CACHE)
        if cache_mtime >= xml_mtime:
            with open(_XML_INDEX_CACHE, encoding="utf-8") as cf:
                raw = json.load(cf)
            # Keys stored as strings; values as [start, end] lists
            _xml_index = {k.encode("utf-8"): (v[0], v[1]) for k, v in raw.items()}
            return

    print("Building XML index (one-time, ~60s) ...")
    _xml_index = {}
    pos = 0
    while True:
        start = _xml_mm.find(_ENTRY_START, pos)
        if start == -1:
            break
        end = _xml_mm.find(_ENTRY_END, start)
        if end == -1:
            break
        end += len(_ENTRY_END)
        _xml_mm.seek(start)
        block = _xml_mm.read(end - start)
        lm = _LEMMA_ORTH_PAT.search(block)
        if lm:
            _xml_index[lm.group(1)] = (start, end)
        pos = end

    # Persist to cache (keys as str, values as [start, end])
    cache_data = {k.decode("utf-8"): list(v) for k, v in _xml_index.items()}
    with open(_XML_INDEX_CACHE, "w", encoding="utf-8") as cf:
        json.dump(cache_data, cf, ensure_ascii=False)
    print(f"XML index cached: {len(_xml_index)} entries → {_XML_INDEX_CACHE}")


def _resolve_token_to_lemma(token: str, prefix_map: dict) -> str | None:
    """Try to find the XML lemma for a single lowercase token.

    Only accepts lowercase XML lemmas for lowercase tokens (avoids matching
    proper nouns like 'Varis' when the corpus token is 'vari').
    Returns the lemma string, or None if not found.
    """
    assert _xml_index is not None
    prefix_len = 4
    if len(token) < prefix_len:
        candidates = [lb for lb in _xml_index if lb.decode("utf-8").lower().startswith(token[:2])]
    else:
        candidates = prefix_map.get(token[:prefix_len], [])

    for lemma_bytes in candidates:
        lemma = lemma_bytes.decode("utf-8")
        # Skip proper nouns (title-case lemmas) when token is lowercase
        if lemma[0].isupper():
            continue
        start, end = _xml_index[lemma_bytes]
        if _xml_mm is not None:
            _xml_mm.seek(start)
            block = _xml_mm.read(end - start)
        for fb in _FORM_BLOCK_PAT.finditer(block):
            om = _ORTH_IN_FORM.search(fb.group(1))
            if om:
                form = om.group(1).decode("utf-8").strip().lower()
                if form == token:
                    return lemma
    return None


def build_corpus_form_map(corpus_tokens: set[str]) -> dict[str, str]:
    """
    For each token in corpus_tokens, find its lemma in the XML.
    Returns {form: lemma} for matched tokens; unmatched tokens are omitted
    (caller falls back to using the token as-is).

    Strategy:
    1. Tokens that ARE lemmas resolve instantly via _xml_index key lookup.
    2. ne- tokens: strip prefix, resolve base, map back to ne+base_lemma
       (or the negated lemma if it exists as its own XML entry).
    3. Remaining inflected forms: prefix-heuristic scan, lowercase lemmas only
       (prevents matching proper nouns like Varis for lowercase tokens).
    """
    if _xml_index is None:
        _build_xml_index()

    assert _xml_index is not None

    result: dict[str, str] = {}
    remaining = set(corpus_tokens)

    # Pass 1: direct lemma match — exact lowercase lookup only
    for token in list(remaining):
        key = token.encode("utf-8")
        if key in _xml_index:
            result[token] = token
            remaining.discard(token)

    if not remaining:
        return result

    # Build prefix map (lowercase lemmas only to avoid proper-noun collisions)
    prefix_len = 4
    prefix_map: dict[str, list[bytes]] = {}
    for lemma_bytes in _xml_index:
        lemma_str = lemma_bytes.decode("utf-8")
        if lemma_str[0].isupper():
            continue  # skip proper nouns entirely
        lc = lemma_str.lower()
        if len(lc) >= prefix_len:
            p = lc[:prefix_len]
            prefix_map.setdefault(p, []).append(lemma_bytes)

    # Pass 2a: -šana/-šanās verbal noun inflected forms → resolve to nom sg lemma
    # These are not in the XML, so prefix-heuristic won't find them.
    # e.g. "palīdzēšanu" (acc sg) → "palīdzēšana" (nom sg lemma)
    _šana_token_re = re.compile(r"šan[uāisoām]+$")
    for token in list(remaining):
        if _šana_token_re.search(token):
            # Find the nom-sg form by stripping the case ending and adding "šana" or "šanās"
            # Try -šanās first (reflexive), then -šana
            for suffix, lemma_suffix in [
                ("šanās", "šanās"), ("šanai", "šanās"), ("šanos", "šanās"),
                ("šanas", "šana"), ("šanai", "šana"), ("šanu", "šana"),
                ("šanā", "šana"), ("šanām", "šana"),
            ]:
                if token.endswith(suffix):
                    candidate = token[:-len(suffix)] + lemma_suffix
                    result[token] = candidate
                    remaining.discard(token)
                    break

    # Pass 3: ne- tokens — strip prefix, find base lemma, reconstruct negated lemma
    for token in list(remaining):
        if not token.startswith("ne") or len(token) <= 3:
            continue
        base_token = token[2:]  # e.g. "nepiekrītu" -> "piekrītu"
        # Try base token as direct lemma first
        base_key = base_token.encode("utf-8")
        base_lemma = None
        if base_key in _xml_index:
            base_lemma = base_token
        else:
            base_lemma = _resolve_token_to_lemma(base_token, prefix_map)

        if base_lemma:
            # Check if the negated lemma exists as its own XML entry
            neg_lemma = "ne" + base_lemma
            if neg_lemma.encode("utf-8") in _xml_index:
                result[token] = neg_lemma
            else:
                result[token] = neg_lemma  # construct it regardless; fetch will fall back to [word]
            remaining.discard(token)

    # Pass 4: remaining inflected forms — prefix heuristic, lowercase only
    for token in list(remaining):
        lemma = _resolve_token_to_lemma(token, prefix_map)
        if lemma:
            result[token] = lemma
            remaining.discard(token)

    return result


def _is_core_form(gram_pairs: list) -> bool:
    gram = {k.decode(): v.decode() for k, v in gram_pairs}
    if gram.get("Noliegums") == "Jā":
        return False
    if gram.get("Pakāpe") in ("Salīdzināmā", "Vispārākā"):
        return False
    if gram.get("Vārdšķira") == "Divdabis":
        return False
    return True


def _extract_core_forms(block: bytes) -> list[str]:
    seen = set()
    result = []
    lm = _LEMMA_ORTH_PAT.search(block)
    if lm:
        t = lm.group(1).decode("utf-8")
        seen.add(t); result.append(t)
    for fb in _FORM_BLOCK_PAT.finditer(block):
        om = _ORTH_IN_FORM.search(fb.group(1))
        if not om:
            continue
        text = om.group(1).decode("utf-8").strip()
        if not text or text in seen:
            continue
        grams = _GRAM_PAT.findall(fb.group(1))
        if _is_core_form(grams):
            seen.add(text); result.append(text)
    return result


def _derive_šana_forms(word: str) -> list[str] | None:
    """Derive regular declension forms for -šana / -šanās verbal nouns.

    -šana  → 4th declension feminine (palīdzēšana, zīmēšana, ...)
    -šanās → reflexive verbal noun, singular-only (atvainošanās, ...)
    Returns None if word doesn't match either pattern.
    """
    if word.endswith("šanās"):
        # Reflexive verbal nouns exist in singular only.
        # nom=gen=loc: -šanās, dat: -šanai, acc: -šanos
        stem = word[:-5]  # everything before "šanās"
        return list(dict.fromkeys([
            word,               # nom sg
            stem + "šanās",     # gen sg  (same form)
            stem + "šanai",     # dat sg
            stem + "šanos",     # acc sg
            stem + "šanās",     # loc sg  (same form)
        ]))
    if word.endswith("šana"):
        stem = word[:-4]  # everything before "šana"
        return list(dict.fromkeys([
            word,               # nom sg
            stem + "šanas",     # gen sg
            stem + "šanai",     # dat sg
            stem + "šanu",      # acc sg
            stem + "šanā",      # loc sg
            stem + "šanas",     # nom pl
            stem + "šanu",      # gen pl
            stem + "šanām",     # dat pl
            stem + "šanas",     # acc pl
            stem + "šanās",     # loc pl
        ]))
    return None


def fetch_inflections_bulk(words: list[str]) -> dict[str, list[str]]:
    """Look up inflected forms for many words in one pass using a shared index."""
    global _xml_mm, _xml_index
    if _xml_index is None:
        _build_xml_index()
    assert _xml_index is not None
    assert _xml_mm is not None
    results = {}
    for word in words:
        key = word.encode("utf-8")
        # Also try title-case for proper nouns (e.g. "Rīga" stored capitalised in XML)
        key_title = word.title().encode("utf-8")
        if key not in _xml_index and key_title in _xml_index:
            key = key_title
        if key not in _xml_index:
            # For ne- words not in the XML as their own entry, derive forms from base verb.
            # The XML stores negated forms under the base lemma tagged Noliegums=Jā, which
            # _is_core_form filters out. Instead: look up base, prepend "ne" to each form.
            if word.startswith("ne") and len(word) > 3:
                base = word[2:]
                base_key = base.encode("utf-8")
                if base_key in _xml_index:
                    start, end = _xml_index[base_key]
                    _xml_mm.seek(start)
                    block = _xml_mm.read(end - start)
                    base_forms = _extract_core_forms(block)
                    # Prepend "ne" to every base form; deduplicate while preserving order
                    seen: set[str] = set()
                    ne_forms: list[str] = []
                    for f in base_forms:
                        nf = "ne" + f
                        if nf not in seen:
                            seen.add(nf)
                            ne_forms.append(nf)
                    results[word] = ne_forms if ne_forms else [word.lower()]
                    continue
            # -šana / -šanās verbal nouns: not in XML, but follow regular paradigm
            derived = _derive_šana_forms(word)
            if derived:
                results[word] = derived
                continue
            results[word] = [word.lower()]
            continue
        start, end = _xml_index[key]
        _xml_mm.seek(start)
        block = _xml_mm.read(end - start)
        results[word] = _extract_core_forms(block)
    return results


def fetch_inflections(word: str) -> list[str]:
    """Look up inflected forms from the local Tēzaurs XML (offline, no network)."""
    return fetch_inflections_bulk([word])[word]

# --- Original tezaurs.lv fetch (kept for reference, not used) ---
# import urllib.request, urllib.parse, time
# TEZAURS_URL = "https://tezaurs.lv/{}"
# _TABLE_RE = re.compile(r'class="inflections"[^>]*>(.*?)</table>', re.DOTALL|re.IGNORECASE)
# _INFLECTION_SPAN_RE = re.compile(r'<span class="inflection"[^>]*>(.*?)</span>', re.DOTALL|re.IGNORECASE)
# _TD_RE = re.compile(r'<td[^>]*>(.*?)</td>', re.DOTALL|re.IGNORECASE)
# _TAG_RE = re.compile(r'<[^>]+>')
# _LATVIAN_WORD_RE = re.compile(r'^[a-zA-ZāčēģīķļņŗšūžĀČĒĢĪĶĻŅŖŠŪŽ]{2,}$')
# def _fetch_online(word):
#     url = TEZAURS_URL.format(urllib.parse.quote(word))
#     try:
#         req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
#         with urllib.request.urlopen(req, timeout=10) as resp:
#             html = resp.read().decode("utf-8", errors="replace")
#     except Exception:
#         return []
#     forms = set()
#     for table in _TABLE_RE.findall(html):
#         for td in _TD_RE.findall(table):
#             clean = _TAG_RE.sub("", td)
#             for part in re.split(r'[,\s]+', clean):
#                 part = part.strip(".,;:()")
#                 if _LATVIAN_WORD_RE.match(part): forms.add(part.lower())
#     for span in _INFLECTION_SPAN_RE.findall(html):
#         clean = _TAG_RE.sub("", span)
#         for part in re.split(r'[,\s]+', clean):
#             part = part.strip(".,;:()")
#             if _LATVIAN_WORD_RE.match(part): forms.add(part.lower())
#     forms.add(word.lower()); forms.discard(""); return sorted(forms)


def dump_gloss_index(dict_path="lsl_dict.json", out_path="gloss_index.txt"):
    """Extract every unique gloss token from lsl_dict.json and write to gloss_index.txt."""
    with open(dict_path, encoding="utf-8-sig") as f:
        d = json.load(f)
    tokens = set()
    for entry in d.values():
        for token in entry.get("gloss", []):
            tokens.add(token)
        for sense in entry.get("senses", []):
            for token in sense.get("gloss", []):
                tokens.add(token)
    with open(out_path, "w", encoding="utf-8") as f:
        for token in sorted(tokens):
            f.write(token + "\n")
    print(f"gloss_index.txt written: {len(tokens)} unique gloss tokens")


def get_batch(batch_size=BATCH_SIZE, skip_inflections=False, corpus_first=False, extra_words=EXTRA_WORDS, force_extra=EXTRA_WORDS_FORCE):
    # Load already-processed words
    with open("lsl_dict.json", encoding="utf-8-sig") as f:
        existing = set(json.load(f).keys()) - {"_meta"}

    # Load synsets — full info included in batch for Claude
    synsets = {}
    with open(os.path.join(_TOOLS_DIR, "lsl_synsets.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            members = [w.strip() for w in row["words"].split(" | ")]
            for word in members:
                synsets[word] = {
                    "synset_id":  row["synset_id"],
                    "members":    members,
                    "definition": row["definition"],
                    "lsl_gloss":  row.get("lsl_gloss", "").strip(),
                }

    # Build corpus token set if --corpus-first requested
    corpus_tokens: set[str] = set()
    if corpus_first:
        import glob
        _strip_chars = ".,!?;:\"'()[]{}0123456789-_/\\|@#$%^&*+=<>~`" + chr(0x201C) + chr(0x201D) + chr(0x201E) + chr(0x201F) + chr(0xAB) + chr(0xBB)
        _placeholder_re = re.compile(r'^\W*\[[A-Z0-9_]+\]\W*$')
        for path in glob.glob(os.path.join("txt", "latvian_sentences_*.txt")):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    for tok in line.split():
                        # Skip bracketed placeholders like [NAME], [NAME]., [NUM]
                        if _placeholder_re.match(tok):
                            continue
                        cleaned = tok.lower().strip(_strip_chars)
                        if cleaned:
                            corpus_tokens.add(cleaned)
        print(f"Corpus-first mode: {len(corpus_tokens)} unique tokens found in corpus.")

    # Build vocab lookup from lsl_vocab_priority.csv (full word list, used for metadata)
    vocab_lookup = {}
    with open(os.path.join(_TOOLS_DIR, "lsl_vocab_priority.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            vocab_lookup[row["word"]] = row

    def _make_entry(word):
        row = vocab_lookup.get(word, {})
        entry = {
            "word":       word,
            "pos":        row.get("pos", ""),
            "definition": row.get("definition", ""),
        }
        if word in synsets:
            s = synsets[word]
            entry["synset"] = {
                "synset_id":  s["synset_id"],
                "members":    s["members"],
                "definition": s["definition"],
                "lsl_gloss":  s["lsl_gloss"],
            }
        return entry

    if corpus_tokens:
        # Corpus-first mode: map each corpus token to its XML lemma, then
        # build candidates in corpus file order (stable across runs).
        import glob
        _CORPUS_FORM_CACHE = os.path.join(_TOOLS_DIR, "corpus_form_map_cache.json")
        form_map: dict[str, str] = {}
        if os.path.exists(_CORPUS_FORM_CACHE):
            with open(_CORPUS_FORM_CACHE, encoding="utf-8") as f:
                form_map = json.load(f)
            print(f"Loaded corpus form→lemma map from cache ({len(form_map)} entries).")
        else:
            print("Resolving corpus tokens to lemmas via XML (one-time) ...")
            form_map = build_corpus_form_map(corpus_tokens)
            with open(_CORPUS_FORM_CACHE, "w", encoding="utf-8") as f:
                json.dump(form_map, f, ensure_ascii=False)
            print(f"Cached corpus form→lemma map: {len(form_map)} entries.")
        _strip_chars = ".,!?;:\"'()[]{}0123456789-_/\\|@#$%^&*+=<>~`" + chr(0x201C) + chr(0x201D) + chr(0x201E) + chr(0x201F) + chr(0xAB) + chr(0xBB)
        seen_lemmas: set[str] = set()
        candidates = []
        for path in sorted(glob.glob(os.path.join("txt", "latvian_sentences_*.txt"))):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    for tok in line.split():
                        if _placeholder_re.match(tok):
                            continue
                        form = tok.lower().strip(_strip_chars)
                        if not form or len(form) < 2:
                            continue
                        lemma = form_map.get(form, form)
                        if lemma in existing or lemma in seen_lemmas:
                            continue
                        seen_lemmas.add(lemma)
                        candidates.append(_make_entry(lemma))
        print(f"Corpus-first mode: {len(candidates)} unprocessed corpus lemmas.")
    else:
        # Default mode: pull from demo_vocab.csv in CSV order
        # To switch to full vocab: replace "demo_vocab.csv" with "lsl_vocab_priority.csv".
        candidates = []
        with open(os.path.join(_TOOLS_DIR, "lsl_vocab_priority.csv"), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["word"] in existing:
                    continue
                candidates.append(_make_entry(row["word"]))

    batch = candidates[:batch_size]

    # Include extra words — appended after slice so they are always present
    if extra_words:
        for word in [w.strip() for w in extra_words.split(",")]:
            if not word:
                continue
            # Fetch inflections using original casing (handles proper nouns like Rīga),
            # but store the entry with the original word so fetch_inflections_bulk can find it.
            word_lc = word.lower()
            if (force_extra or word_lc not in existing) and not any(e["word"].lower() == word_lc for e in batch):
                # Pass original casing so fetch_inflections_bulk can find proper nouns in XML;
                # _make_entry stores word as-is but inflection lookup uses original casing.
                batch.append(_make_entry(word_lc))

    # Look up inflection forms for each word from local Tēzaurs XML
    single_form_words = []
    if not skip_inflections:
        words = [e["word"] for e in batch]
        print(f"Looking up inflections for {len(words)} words from local XML ...")
        all_forms = fetch_inflections_bulk(words)
        for entry in batch:
            forms = all_forms[entry["word"]]
            entry["inflections"] = forms
            if len(forms) <= 1:
                single_form_words.append(entry["word"])
        for entry in batch:
            flag = " ⚠ SINGLE FORM" if entry["word"] in single_form_words else ""
            print(f"  {entry['word']}: {len(entry['inflections'])} forms{flag}")

    # Write full batch (with inflections) for build_proposals.py
    with open("current_batch.json", "w", encoding="utf-8") as f:
        json.dump(batch, f, ensure_ascii=False, indent=2)

    # Write summary (no inflections) for Claude to read
    summary = []
    for entry in batch:
        s = {k: entry[k] for k in ("word", "pos", "definition") if k in entry}
        if "synset" in entry:
            s["synset"] = entry["synset"]
        if entry["word"] in single_form_words:
            s["inflections_warning"] = "Only 1 form found in XML — provide inflections manually"
        summary.append(s)
    with open("batch_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\nBatch of {len(batch)} words written.")
    if single_form_words:
        print(f"⚠ Words with only 1 XML form (provide inflections manually): {single_form_words}")
    if batch:
        print(f"First: {batch[0]['word']}  →  Last: {batch[-1]['word']}")
    else:
        print("No candidates remaining.")

    # Always regenerate gloss index so Claude has an up-to-date token list
    dump_gloss_index()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=BATCH_SIZE)
    parser.add_argument("--no-inflections", action="store_true",
                        help="Skip fetching inflections (faster, for testing)")
    parser.add_argument("--corpus-first", action="store_true",
                        help="Only include words that appear in txt/latvian_sentences_*.txt corpus (case-insensitive)")
    args = parser.parse_args()
    get_batch(args.size, skip_inflections=args.no_inflections, corpus_first=args.corpus_first)