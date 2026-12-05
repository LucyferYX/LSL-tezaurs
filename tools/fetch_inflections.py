"""
fetch_inflections.py — fetch inflections for a list of words and merge into
extra_inflections.json, without loading form lists into the caller's context.

Usage:
    python fetch_inflections.py word1 word2 word3 ...

Runs local_inflections.py --json in a subprocess, parses the JSON output,
and merges results into extra_inflections.json. Words not found in the XML
are reported but do not cause failure — handle them manually if needed.

Person-word auto-split:
    Words matching common person-word suffixes (-ājs, -ējs, -tājs, -nieks,
    -inieks, -ītājs etc.) are automatically split into singular and plural
    keys so build_proposals.py can apply the cilvēks/cilvēki rule correctly.
    Example: organizētājs → extra_inflections["organizētājs"] = sg forms
                           extra_inflections["organizētāji"] = pl forms
    Add both keys to corrections.json with the appropriate glosses.
"""

import subprocess
import json
import sys
import os
import re


# Suffixes that mark singular person-word lemmas needing sg/pl split.
# Ordered longest-first so -inieks is matched before -nieks.
PERSON_SUFFIXES = [
    "inieks",   # rīdzinieks, pilsētnieks
    "nieks",    # sportnieks
    "ītājs",    # (rare)
    "inātājs",  # (rare)
    "ātājs",    # organizētājs subtype
    "ētājs",    # organizētājs
    "ājs",      # devējs, ņēmējs (catch-all for -ājs ending)
    "ējs",      # strādnieks subtype
]

# Plural suffixes for 1st-declension masc nouns (covers -ājs/-nieks/-ējs paradigms)
PL_ENDINGS = ("iem", "us", "os")  # dat.pl, acc.pl, loc.pl — unambiguous plural


def is_person_word(lemma: str) -> bool:
    for suf in PERSON_SUFFIXES:
        if lemma.endswith(suf):
            return True
    return False


def split_sg_pl(lemma: str, forms: list[str]) -> tuple[list[str], list[str], str]:
    """Split a person-word form list into (sg_forms, pl_forms, pl_lemma).

    Singular: forms that do NOT end in an unambiguous plural ending.
    Plural: forms that end in -iem, -us, -os, or whose stem ends in the
            nom.pl suffix (lemma stem + i, e.g. organizētāji).

    Returns (sg_forms, pl_forms, pl_lemma) where pl_lemma is the nom.pl form.
    """
    # Derive nom.pl: for -ājs strip -ājs add -āji; for -nieks strip -nieks add -nieki; etc.
    pl_lemma = None
    for suf, pl_suf in [
        ("inieks", "inieki"),
        ("nieks",  "nieki"),
        ("ītājs",  "ītāji"),
        ("inātājs","inātāji"),
        ("ātājs",  "ātāji"),
        ("ētājs",  "ētāji"),
        ("ājs",    "āji"),
        ("ējs",    "ēji"),
    ]:
        if lemma.endswith(suf):
            pl_lemma = lemma[:-len(suf)] + pl_suf
            break

    if pl_lemma is None:
        return forms, [], None

    sg_forms = []
    pl_forms = []
    for f in forms:
        if f.endswith(PL_ENDINGS) or f == pl_lemma:
            pl_forms.append(f)
        else:
            sg_forms.append(f)

    return sg_forms, pl_forms, pl_lemma


def fetch_and_merge(words: list[str]) -> list[str]:
    """Fetch inflections for words and merge into extra_inflections.json.

    Person-words are automatically split into sg/pl keys.
    Returns list of words NOT FOUND in the XML.
    """
    if not words:
        return []

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "local_inflections.py")
    result = subprocess.run(
        [sys.executable, script, "--json"] + words,
        capture_output=True,
        env=env,
    )

    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace")
        print(f"ERROR: local_inflections.py failed:\n{stderr}")
        sys.exit(1)

    output = result.stdout.decode("utf-8", errors="replace").strip()
    fetched = json.loads(output) if output else {}

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    extra_path = os.path.join(root, "extra_inflections.json")
    try:
        with open(extra_path, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}

    splits_reported = []

    for word, forms in fetched.items():
        if is_person_word(word):
            sg_forms, pl_forms, pl_lemma = split_sg_pl(word, forms)
            if pl_forms and pl_lemma:
                if word not in data:
                    data[word] = sg_forms
                if pl_lemma not in data:
                    data[pl_lemma] = pl_forms
                splits_reported.append((word, pl_lemma))
                continue
        # Non-person-word or split failed — store as-is
        if word not in data:
            data[word] = forms

    with open(extra_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    if splits_reported:
        print("Person-word splits (add BOTH keys to corrections.json):")
        for sg, pl in splits_reported:
            print(f"  {sg} (sg → cilvēks)  /  {pl} (pl → cilvēki)")

    not_found = [w for w in words if w not in fetched]
    return not_found


def main():
    if len(sys.argv) < 2:
        print("Usage: python fetch_inflections.py word1 [word2 ...]")
        sys.exit(1)

    words = sys.argv[1:]
    print(f"Fetching inflections for {len(words)} word(s)...")

    not_found = fetch_and_merge(words)

    found_count = len(words) - len(not_found)
    print(f"Written {found_count} entries to extra_inflections.json")
    if not_found:
        print(f"NOT FOUND in XML (derive manually): {not_found}")


if __name__ == "__main__":
    main()
