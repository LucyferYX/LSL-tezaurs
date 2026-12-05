"""
replace_gloss.py
Replaces all occurrences of a gloss token across all entries in lsl_dict.json.
Only touches gloss values — never changes keys or definitions.

Usage:
    python replace_gloss.py --old aizraujošs --new interesants
    python replace_gloss.py --old aizraujošs --new interesants --dry-run
"""

import json
import argparse
from pathlib import Path

DICT_PATH = "lsl_dict.json"

def replace_gloss(old: str, new: str, dry_run: bool = False):
    with open(DICT_PATH, encoding="utf-8-sig") as f:
        data = json.load(f)

    affected = []

    for key, entry in data.items():
        if key == "_meta":
            continue

        # Replace in top-level gloss
        if "gloss" in entry and old in entry["gloss"]:
            affected.append((key, "gloss", entry["gloss"].copy()))
            if not dry_run:
                entry["gloss"] = [new if token == old else token for token in entry["gloss"]]

        # Replace in senses glosses
        if "senses" in entry:
            for sense in entry["senses"]:
                if old in sense.get("gloss", []):
                    affected.append((key, f"senses[{sense.get('hint', '')}]", sense["gloss"].copy()))
                    if not dry_run:
                        sense["gloss"] = [new if token == old else token for token in sense["gloss"]]

    # Report
    if not affected:
        print(f"No entries found with gloss token '{old}'. Nothing changed.")
        return

    print(f"{'DRY RUN — ' if dry_run else ''}Found '{old}' in {len(affected)} gloss(es):\n")
    for key, location, old_gloss in affected:
        print(f"  [{key}] {location}: {old_gloss} → {[new if t == old else t for t in old_gloss]}")

    if dry_run:
        print(f"\nDry run complete. Run without --dry-run to apply changes.")
        return

    with open(DICT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)

    print(f"\nDone. {len(affected)} gloss(es) updated in {DICT_PATH}.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", required=True, help="Gloss token to replace")
    parser.add_argument("--new", required=True, help="Replacement gloss token")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    args = parser.parse_args()
    replace_gloss(args.old, args.new, args.dry_run)