"""
corpus_search.py — search the LSL corpus for Latvian words or gloss tokens

Usage:
  python corpus_search.py word1 word2 ...

For each query term, searches both sentence files (latvian_sentences_N.txt)
and gloss files (lsl_glosses_N.txt). When a match is found in either file,
both the sentence line AND the gloss line are printed together for context.

Output format:
  [sentences_4.txt:220]  Latvian sentence text here
  [glosses_4.txt:220]    GLOSS TOKEN LIST HERE

Results are deduplicated by (file_number, line_number).
"""

import os
import re
import sys

TXT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "txt")


def find_pairs():
    """Return sorted list of (n, sentences_path, glosses_path) for all corpus file pairs."""
    pairs = []
    for fname in os.listdir(TXT_DIR):
        m = re.match(r"latvian_sentences_(\d+)\.txt$", fname)
        if m:
            n = int(m.group(1))
            sfile = os.path.join(TXT_DIR, f"latvian_sentences_{n}.txt")
            gfile = os.path.join(TXT_DIR, f"lsl_glosses_{n}.txt")
            if os.path.exists(gfile):
                pairs.append((n, sfile, gfile))
    return sorted(pairs)


def search(queries, word_boundary=True):
    """
    Search corpus for each query term (case-insensitive, whole-word by default).
    Returns list of dicts: {file_n, line_no, sentence, gloss, matched_in, query}
    """
    patterns = {}
    for q in queries:
        if word_boundary:
            pat = re.compile(r'\b' + re.escape(q) + r'\b', re.IGNORECASE)
        else:
            pat = re.compile(re.escape(q), re.IGNORECASE)
        patterns[q] = pat

    pairs = find_pairs()
    results = []
    seen = set()  # (query, file_n, line_no)

    for n, sfile, gfile in pairs:
        with open(sfile, encoding="utf-8") as sf:
            sentences = sf.readlines()
        with open(gfile, encoding="utf-8") as gf:
            glosses = gf.readlines()

        max_lines = max(len(sentences), len(glosses))

        for q, pat in patterns.items():
            # Search sentences
            for i, line in enumerate(sentences):
                if pat.search(line):
                    key = (q, n, i)
                    if key not in seen:
                        seen.add(key)
                        gloss_line = glosses[i].rstrip("\n") if i < len(glosses) else "(missing)"
                        results.append({
                            "query":      q,
                            "file_n":     n,
                            "line_no":    i + 1,
                            "sentence":   line.rstrip("\n"),
                            "gloss":      gloss_line,
                            "matched_in": "sentence",
                        })

            # Search glosses
            for i, line in enumerate(glosses):
                if pat.search(line):
                    key = (q, n, i)
                    if key not in seen:
                        seen.add(key)
                        sent_line = sentences[i].rstrip("\n") if i < len(sentences) else "(missing)"
                        results.append({
                            "query":      q,
                            "file_n":     n,
                            "line_no":    i + 1,
                            "sentence":   sent_line,
                            "gloss":      line.rstrip("\n"),
                            "matched_in": "gloss",
                        })

    results.sort(key=lambda r: (r["query"], r["file_n"], r["line_no"]))
    return results


MAX_EXAMPLES = 2


def main():
    args = sys.argv[1:]
    if not args:
        print("Usage: python corpus_search.py word1 word2 ...", file=sys.stderr)
        sys.exit(1)

    results = search(args)

    if not results:
        print("No matches found.")
        return

    current_query = None
    query_count = 0
    for r in results:
        if r["query"] != current_query:
            current_query = r["query"]
            query_count = 0
            print(f"\n=== '{current_query}' ===")

        if query_count >= MAX_EXAMPLES:
            continue

        sname = f"latvian_sentences_{r['file_n']}.txt"
        gname = f"lsl_glosses_{r['file_n']}.txt"
        ln = r["line_no"]
        marker = f"(matched in {r['matched_in']})"
        print(f"  [{sname}:{ln}]  {r['sentence']}")
        print(f"  [{gname}:{ln}]  {r['gloss']}  {marker}")
        print()
        query_count += 1


if __name__ == "__main__":
    main()
