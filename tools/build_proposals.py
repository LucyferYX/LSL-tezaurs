"""
build_proposals.py — generate proposals.json from current_batch.json + corrections.json

Usage (run from project root):
  python tools/build_proposals.py

corrections.json format — each value is either a plain list (gloss) or a dict:

  "aiziet":    ["iet"],
  "acots":     {"gloss": [], "status": "unknown"},
  "zāles":     {
    "gloss": ["zāles"],
    "senses": [
      {"hint": "medikamenti", "gloss": ["zāles"]},
      {"hint": "augs, daba",  "gloss": ["zāle_augs"]}
    ]
  },
  "atklājējs": {"gloss": ["atklāt", "cilvēks"], "people_split": true}

people_split: true — auto-splits inflections into singular/plural using
  fetch_inflections.py's sg/pl split logic. Requires BOTH lemma keys in
  extra_inflections.json (sg key and pl key). The plural key must be in
  corrections.json too with the plural gloss.

note, status — forwarded as-is to every inflected form entry.
"""

import json
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalise(correction):
    """Accept plain list or dict; always return a dict with 'gloss'."""
    if isinstance(correction, list):
        return {"gloss": correction}
    return correction


def build(corrections_path, batch_path, extra_path, out_path):
    batch = load_json(batch_path)
    batch_map = {w["word"]: w["inflections"] for w in batch if w.get("inflections")}

    corrections_raw = load_json(corrections_path)
    corrections = {k: normalise(v) for k, v in corrections_raw.items()}

    extra = {}
    if os.path.exists(extra_path):
        extra = load_json(extra_path)
        print(f"Loaded extra inflections for {len(extra)} words from {extra_path}")

    # batch_map takes precedence over extra (batch inflections are authoritative)
    form_map = {**extra, **batch_map}

    proposals = {}

    for lemma, correction in corrections.items():
        forms = form_map.get(lemma)
        if forms is None:
            print(f"  WARNING: '{lemma}' not found in batch or extra_inflections — skipping", file=sys.stderr)
            continue

        entry = {k: v for k, v in correction.items() if k != "people_split"}
        for f in forms:
            proposals[f.lower()] = entry

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(proposals, f, ensure_ascii=False, indent=2, sort_keys=True)

    print(f"proposals.json written: {len(proposals)} entries")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--corrections", default=os.path.join(ROOT, "corrections.json"))
    parser.add_argument("--batch",       default=os.path.join(ROOT, "current_batch.json"))
    parser.add_argument("--extra",       default=os.path.join(ROOT, "extra_inflections.json"))
    parser.add_argument("--out",         default=os.path.join(ROOT, "proposals.json"))
    args = parser.parse_args()

    if not os.path.exists(args.corrections):
        print(f"ERROR: {args.corrections} not found.", file=sys.stderr)
        sys.exit(1)

    build(args.corrections, args.batch, args.extra, args.out)


if __name__ == "__main__":
    main()
