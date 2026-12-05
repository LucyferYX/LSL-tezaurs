"""
build_corpus_map.py — count how often each demo_vocab lemma appears in the corpus.

Produces corpus_freq.json: {lemma: count} for all lemmas in demo_vocab.csv.

Method: for each word form in every latvian_sentences_N.txt, check if it
matches a lemma in demo_vocab.csv directly (exact match on the form) OR
look it up in lemma_db.sqlite to find its lemma. Count corpus occurrences
per lemma. Frequency is approximate — good enough for priority ordering.

Run once (or re-run after adding new corpus files):
  python build_corpus_map.py
"""

import csv
import json
import os
import re
import sqlite3

TXT_DIR = os.path.join(os.path.dirname(__file__), "txt")
DEMO_VOCAB = "demo_vocab.csv"
LEMMA_DB   = "lemma_db.sqlite"
OUT_FILE   = "corpus_freq.json"

_WORD_RE = re.compile(r"[a-zA-ZāčēģīķļņŗšūžĀČĒĢĪĶĻŅŖŠŪŽ]+")


def load_lemma_vocab():
    """Return set of lemmas from demo_vocab.csv."""
    lemmas = set()
    with open(DEMO_VOCAB, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lemmas.add(row["word"].lower())
    return lemmas


def build_freq_map(lemma_vocab):
    """
    Scan all sentence files and count corpus occurrences per lemma.

    For each word form found in corpus:
      1. If the form itself is a known lemma → count it directly.
      2. Otherwise query lemma_db.sqlite for its lemma → if that lemma
         is in our vocab, count it.

    lemma_db has known errors, but they only affect ordering, not gloss quality.
    """
    freq = {lemma: 0 for lemma in lemma_vocab}

    # Load lemma_db into memory for fast lookup (form → lemma)
    form_to_lemma = {}
    if os.path.exists(LEMMA_DB):
        print("Loading lemma_db.sqlite into memory ...")
        con = sqlite3.connect(LEMMA_DB)
        cur = con.cursor()
        cur.execute("SELECT form, lemma FROM lemmas")
        for form, lemma in cur.fetchall():
            fl = form.lower()
            ll = lemma.lower()
            if ll in lemma_vocab:
                # Only store if the lemma is one we care about
                if fl not in form_to_lemma:
                    form_to_lemma[fl] = ll
        con.close()
        print(f"  {len(form_to_lemma):,} relevant form→lemma pairs loaded.")
    else:
        print("Warning: lemma_db.sqlite not found — using direct form matching only.")

    # Scan sentence files
    sentence_files = sorted(
        f for f in os.listdir(TXT_DIR) if re.match(r"latvian_sentences_\d+\.txt$", f)
    )
    print(f"Scanning {len(sentence_files)} sentence file(s) ...")

    total_tokens = 0
    for fname in sentence_files:
        path = os.path.join(TXT_DIR, fname)
        with open(path, encoding="utf-8") as f:
            for line in f:
                for word in _WORD_RE.findall(line):
                    wl = word.lower()
                    total_tokens += 1
                    if wl in lemma_vocab:
                        freq[wl] += 1
                    elif wl in form_to_lemma:
                        freq[form_to_lemma[wl]] += 1

    print(f"  {total_tokens:,} tokens scanned.")
    return freq


def main():
    print("Loading demo_vocab ...")
    lemma_vocab = load_lemma_vocab()
    print(f"  {len(lemma_vocab)} lemmas to track.")

    freq = build_freq_map(lemma_vocab)

    nonzero = sum(1 for v in freq.values() if v > 0)
    print(f"\n{nonzero} / {len(freq)} lemmas found in corpus.")
    print("Top 20 by frequency:")
    top = sorted(freq.items(), key=lambda x: -x[1])[:20]
    for lemma, count in top:
        print(f"  {lemma}: {count}")

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(freq, f, ensure_ascii=False, indent=2)
    print(f"\nWritten to {OUT_FILE}")


if __name__ == "__main__":
    main()
