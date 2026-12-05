# write_batch.py
# Usage: python write_batch.py proposals.json
# Merges proposals into lsl_dict.json with collision detection and sorted output.
#
# proposals.json format: a JSON object mapping string keys to entry objects,
# identical to the lsl_dict.json entry format, e.g.:
# {
#   "aiziet": {"gloss": ["iet"]},
#   "aizgāja": {"gloss": ["iet"]}
# }

import json
import sys
import argparse


def load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def validate_entry(key: str, entry: dict) -> list[str]:
    errors = []
    if "gloss" not in entry:
        errors.append(f"  [{key}] missing 'gloss' field")
    elif not isinstance(entry["gloss"], list):
        errors.append(f"  [{key}] 'gloss' must be a list, got {type(entry['gloss']).__name__}")
    if "senses" in entry:
        if not entry["senses"]:
            errors.append(f"  [{key}] 'senses' is present but empty")
        elif entry["senses"][0].get("gloss") != entry.get("gloss"):
            errors.append(f"  [{key}] senses[0]['gloss'] != top-level gloss")
    return errors


def merge(existing: dict, proposals: dict) -> tuple[dict, list[str], list[str]]:
    collisions = []
    skipped = []
    merged = dict(existing)

    for key, new_entry in proposals.items():
        key = key.lower()
        if key in merged:
            old_gloss = merged[key].get("gloss")
            new_gloss = new_entry.get("gloss")
            if old_gloss == new_gloss:
                # Identical — safe to skip silently
                skipped.append(f"  [{key}] duplicate with same gloss {old_gloss} — skipped")
            else:
                collisions.append(
                    f"  [{key}] COLLISION: existing={old_gloss}  proposed={new_gloss}"
                )
                # Do NOT overwrite — leave existing entry intact
        else:
            merged[key] = new_entry

    return merged, collisions, skipped


def main():
    parser = argparse.ArgumentParser(description="Merge proposals into lsl_dict.json")
    parser.add_argument("proposals", help="Path to proposals JSON file")
    parser.add_argument("--dict", default="lsl_dict.json", help="Path to lsl_dict.json")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate and report collisions without writing")
    parser.add_argument("--yes", "-y", action="store_true",
                        help="Auto-confirm collision prompt (write non-colliding entries)")
    args = parser.parse_args()

    existing = load_json(args.dict)
    proposals = load_json(args.proposals)

    print(f"Existing entries : {len(existing)}")
    print(f"Proposed entries : {len(proposals)}")

    # Validate all proposals first
    validation_errors = []
    for key, entry in proposals.items():
        validation_errors.extend(validate_entry(key, entry))

    if validation_errors:
        print(f"\n{len(validation_errors)} VALIDATION ERROR(S) — fix before writing:")
        for e in validation_errors:
            print(e)
        sys.exit(1)

    # Merge
    merged, collisions, skipped = merge(existing, proposals)

    new_count = len(merged) - len(existing)

    if collisions:
        print(f"\n{len(collisions)} COLLISION(S) — these were NOT written, resolve manually:")
        for c in collisions:
            print(c)

    if skipped:
        print(f"\n{len(skipped)} duplicate(s) skipped (same gloss, no change needed):")
        for s in skipped:
            print(s)

    print(f"\nNew entries added : {new_count}")
    print(f"Total after merge : {len(merged)}")

    if args.dry_run:
        print("\n[dry-run] No changes written.")
        return

    if collisions:
        if args.yes:
            print(f"\n{len(collisions)} collision(s) will be skipped (--yes). Writing rest.")
        else:
            answer = input(f"\n{len(collisions)} collision(s) will be skipped. Write the rest? [y/N] ").strip().lower()
            if answer != "y":
                print("Aborted.")
                sys.exit(0)

    save_json(args.dict, merged)
    print(f"Written to {args.dict} (sorted).")

    # Regenerate gloss_index.txt so Claude can reference it without reading lsl_dict.json
    tokens = set()
    for entry in merged.values():
        for token in entry.get("gloss", []):
            tokens.add(token)
        for sense in entry.get("senses", []):
            for token in sense.get("gloss", []):
                tokens.add(token)
    index_path = args.dict.replace("lsl_dict.json", "gloss_index.txt")
    with open(index_path, "w", encoding="utf-8") as f:
        for token in sorted(tokens):
            f.write(token + "\n")
    print(f"gloss_index.txt updated: {len(tokens)} unique gloss tokens")


if __name__ == "__main__":
    main()
