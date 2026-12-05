# LSL Dictionary Population — Claude Code Context

## What this is

This project builds a Latvian Sign Language (LSL) translation tool.
The core runtime component is `lsl_dict.json` — a dictionary mapping Latvian words to LSL sign glosses. This file is what the Gradio app uses at runtime. Everything else is source material used to build and populate it.

The goal: populate `lsl_dict.json` with correct lemma → gloss mappings, working in reviewed batches to ensure quality.

---

## File layout

```
LSL-tezaurs/                          ← project root
  lsl_dict.json                   ← the dictionary being built (OUTPUT)
  gloss_index.txt                 ← one gloss token per line (auto-generated)
  get_batch.py                    ← fetches next batch, writes batch_summary.json + current_batch.json
  write_batch.py                  ← merges proposals.json → lsl_dict.json
  batch_summary.json              ← Claude reads this (word/pos/definition/synset only, no inflections)
  current_batch.json              ← full batch with inflections (for build_proposals.py only)
  corrections.json                ← Claude writes approved glosses here
  extra_inflections.json          ← synset sibling inflections (written by fetch_inflections.py)
  proposals.json                  ← expanded form→gloss map (written by build_proposals.py)
  txt/                            ← corpus sentence + gloss files
  tools/                          ← support scripts and source data (see below)
  Tēzaurs.lv 2026 (Summer Edition)/  ← original Tēzaurs XML data
```

### tools/ folder (scripts)
- `build_proposals.py` — expands corrections.json + inflections → proposals.json
- `corpus_search.py` — searches corpus for words/glosses
- `fetch_inflections.py` — fetches inflections for synset siblings → extra_inflections.json
- `local_inflections.py` — low-level XML inflection lookup (called by fetch_inflections.py)
- `replace_gloss.py` — utility to bulk-rename a gloss token across the dict

### tools/ folder (source data, read-only)
- `lsl_vocab_priority.csv` — 17,245 lemmas with POS + definitions; primary word list
- `lsl_synsets.csv` — 3,994 synonym groups (pre-loaded into batch_summary.json; do not read directly)
- `lsl_antonyms.csv` — 114 antonym pairs; useful for ne- words
- `lsl_phrase_table.csv` — multi-word expressions (not relevant for this task)
- `generating_inflections.md` — inflection derivation reference (last resort only)

### One-off notebooks in `tools/` (provenance only — not part of the workflow, do not run them)
- `new_code.ipynb` generated the four CSVs above once, from `tezaurs_2026_3_lmf.xml` (Tēzaurs Summer 2026 WordNet/LMF file; `tei.xml` was only inspected, not used). Scripts read only `lsl_vocab_priority.csv` (`get_batch.py`, `extract_words.py`, `filter_words.py`) and `lsl_synsets.csv` (`get_batch.py`). `lsl_antonyms.csv` and `lsl_phrase_table.csv` are reference only. Its paths are relative to the repo root and it writes the CSVs to the working directory, so run it from the repo root and move the output into `tools/`.
- `build_lemma_db.ipynb` built `lemma_db.sqlite` (form → lemma, not authoritative) from `tezaurs_2025_3_wordforms_tei.xml` (the 2025 edition, not 2026). Only `build_corpus_map.py` reads the database, and its output `corpus_form_map_cache.json` is committed. Its paths are relative to the working directory (input zip and output database).
- `WordNet_vadlīnijas.pdf` — Latvian WordNet guidelines, reference only (git-ignored).

---

## Corpus

`txt/` contains verified Latvian → LSL gloss pairs. Sentence files `latvian_sentences_N.txt` correspond line-for-line to gloss files `lsl_glosses_N.txt`. Use this as ground truth for gloss mapping.

**Do NOT spawn agents to search the corpus.** Use `corpus_search.py` instead:
```powershell
$env:PYTHONIOENCODING="utf-8"; python tools/corpus_search.py word1 word2 ...
```

**Encoding note (Windows):** All Python scripts must be run with `$env:PYTHONIOENCODING="utf-8"` prefix in PowerShell or they crash on Latvian characters. Apply to every script call.

---

## Output file

**`lsl_dict.json`** — the dictionary. Never read it directly (too large).
- **`gloss_index.txt`** — read this to check whether a gloss token already exists. Auto-regenerated after every write.
- **`write_batch.py`** handles collision detection at write time.

---

## JSON structure of lsl_dict.json

```json
{
  "saule": {"gloss": ["saule"]},
  "gleznošana": {"gloss": ["gleznot"]},
  "gleznotājs": {"gloss": ["gleznot", "cilvēks"]},
  "gleznotāji": {"gloss": ["gleznot", "cilvēki"]},
  "labdien": {"gloss": ["labs", "diena"]},
  "negribēt": {"gloss": ["negribēt"]},
  "neglīts": {"gloss": ["neglīts"]},
  "nejūtos": {"gloss": ["nebūs", "justies"]},
  "neapmeklēja": {"gloss": ["nav", "apmeklēt"]},
  "zīmju valoda": {"gloss": ["zīme_valoda", "valoda_zīme"]},
  "temperatūra": {
    "gloss": ["temperatūra_daba"],
    "senses": [
      {"hint": "gaisa/ūdens temperatūra",     "gloss": ["temperatūra_daba"]},
      {"hint": "cilvēka ķermeņa temperatūra", "gloss": ["temperatūra_veselība"]}
    ]
  },
  "atbļaut": {"gloss": ["kliegt"], "note": "uncertain"},
  "rūdekas":  {"gloss": [], "status": "unknown"}
}
```

### Rules
- **`gloss`**: always a list. Required on every entry.
- **Underscore in token** (`"zīmju_valoda"`): compound single sign, shown as one unit.
- **Multiple glosses**: e.g. `labvakar` → `["labs", "vakars"]`.
- **`[]` + `"status": "unknown"`**: no known sign — app will fingerspell.
- **`[]` + `"status": "dropped"`**: drop entirely (silent in app).
- **`"note": "uncertain"`**: gloss is a guess; add when unsure.
- **`senses`**: homograph variants ordered by frequency. `senses[0]["gloss"]` must equal top-level `gloss`.
- All keys **lowercase**.

---

## Edge cases

### Function words
Conjunctions and prepositions have signs in LSL — do not drop them by default. Only use `"gloss": []` if the word genuinely produces no sign; user will clarify.

### Gendered noun pairs
Usually map to the same sign: `policists`/`policiste` → `["policija", "cilvēks"]`. Not always — check corpus, mark uncertain if unsure.

### Homographs
Multiple meanings → use `senses`. Most common meaning first. Top-level `gloss` = `senses[0]["gloss"]`.

### Multi-word phrases
All inflected forms must be explicit keys (no runtime lemmatizer):
```json
"zīmju valoda":  {"gloss": ["zīme_valoda", "valoda_zīme"]},
"zīmju valodas": {"gloss": ["zīme_valoda", "valoda_zīme"]},
"zīmju valodai": {"gloss": ["zīme_valoda", "valoda_zīme"]}
```

### ne- words (negated lemmas)
Three tiers — ask the user which applies per batch:
- **Tier 1 — unique sign** (`negribēt`, `nevarēt`, `nedrīkstēt`, `nepareizs`): `["negribēt"]`
- **Tier 2 — nav + base** (`neapmeklēt`, `negluds`): `["nav", "apmeklēt"]`
- **Tier 3 — default** (everything else): `["nebūt", "glīts"]`
*Note: Corpus might map to `nē`. If so, correct choice is Tier 3 `nebūt`*

### Person-words (singular/plural split)
- Singular person → `["verb_root", "cilvēks"]`
- Plural persons → `["verb_root", "cilvēki"]`

`fetch_inflections.py` auto-splits person-word inflections into sg/pl keys in `extra_inflections.json` — add both keys to `corrections.json` with appropriate glosses.

**Singular forms** (Vsk): nom `-s`/`-a`, gen `-a`/`-as`, dat `-am`/`-ai`, acc `-u`, loc `-ā`
**Plural forms** (Dsk): nom `-i`/`-as`, gen `-u`, dat `-iem`/`-ām`, acc `-us`/`-as`, loc `-os`/`-ās`

### Missing inflections — report to user
If a word appears in `batch_summary.json` with `"inflections_warning"`, it means only 1 form was found in the XML. **Always report this explicitly in your end-of-batch summary** so the user can provide the full inflection table. Write the provided forms directly to `lsl_dict.json` via Python patch after the normal write.

### Reflexive verb forms (refl. →)
Definition starting with "refl. → verbX" → share verbX's gloss. Check `gloss_index.txt`; if not present use `"status": "unknown"`.

### Conflicting forms (homograph collision)
`write_batch.py` reports collisions. **NEVER overwrite an existing gloss — not even temporarily. Deleting a meaning corrupts the dictionary permanently.** For each collision:
- Both meanings genuinely different → add/expand `senses`, dominant (existing) first.
- Same meaning → skip (already covered).
- Dominance unclear → ask the user.

When patching in Python, always read the current value before writing. If `d[form]` already has a gloss, the patch must produce a `senses` entry, not a replacement.

Patch collisions directly in Python after the normal write, then regenerate `gloss_index.txt`.

### Synset duplicates in same batch
Words sharing a synset → identical gloss. Decide once, apply to all members **that genuinely share the meaning**. A synset groups rough synonyms, but members can still differ significantly — check each one before assigning the shared gloss.

### Unknown signs
```json
"saulcerīte": {"gloss": [], "status": "unknown"}
```
Flag words likely to be unknown: technical/medical/legal terms, rare/archaic words, proper names, words with no visual LSL equivalent. It is much better to leave `[]` than to hallucinate a gloss.

### POS mismatches
Definition starting with "tāds, kas..." → likely adjective despite verb POS tag.

---

## User's workflow (for reference — Claude does not run these)

1. `python get_batch.py --size 30` — writes `batch_summary.json` (no inflections) + `current_batch.json` (full)
   - Or `python get_batch.py --size 30 --corpus-first` to prioritise corpus-attested words
2. Open Claude Code session, say: "New batch is here, process per CLAUDE.md rules"
3. Review Claude's proposals table
4. Approve → Claude writes and runs the pipeline
5. Next session: run `get_batch.py` again (already-processed words are skipped automatically)

---

## Batch processing workflow for Claude

### Step 1 — Load sources
Read **`batch_summary.json`** (not `current_batch.json` — it has inflections and is too large).
Read `gloss_index.txt` to know which tokens exist.
Do NOT read `lsl_dict.json` or `lsl_synsets.csv`.

### Step 2 — Corpus search
```powershell
$env:PYTHONIOENCODING="utf-8"; python tools/corpus_search.py word1 word2 ...
```
Run all batch lemmas in one call. Corpus hits are ground truth.

### Step 3 — Build proposals table
Apply rules, check synsets in each entry's `synset` field. Present ONLY the table (format below) — no preamble, no other sections.

### Step 4 — After user approves
1. Write `corrections.json` with all approved mappings (plain list format — see below).
2. For each batch word with a synset: identify siblings not yet in the dict and **critically evaluate each one** — does it genuinely share the same core meaning, or does it just loosely belong to the same semantic field? Add only siblings whose primary meaning truly matches. Skip siblings whose primary meaning differs even if they appear in the same synset (e.g. `problēma` ≠ `situācija`; `skaidrs` has a different dominant meaning than `patiess`). Add to `corrections.json`, fetch their inflections:
   ```powershell
   $env:PYTHONIOENCODING="utf-8"; python tools/fetch_inflections.py sibling1 sibling2 ...
   ```
3. Build proposals:
   ```powershell
   $env:PYTHONIOENCODING="utf-8"; python tools/build_proposals.py
   ```
4. Write to dict:
   ```powershell
   $env:PYTHONIOENCODING="utf-8"; python write_batch.py proposals.json --yes
   ```
5. Patch any collisions reported by `write_batch.py` directly in Python. **CRITICAL: never overwrite an existing gloss — always read the existing value first and merge into `senses`.** Pattern:
   ```python
   # WRONG — destroys existing meaning:
   d["saglabāt"] = {"gloss": ["uzturēt"]}

   # CORRECT — preserves both meanings:
   d["saglabāt"] = {
       "gloss": ["glabāt"],  # dominant (existing) meaning first
       "senses": [
           {"hint": "saglabāt failu", "gloss": ["glabāt"]},
           {"hint": "uzturēt stāvokli", "gloss": ["uzturēt"]}
       ]
   }
   ```
   Then regenerate `gloss_index.txt` if you patched manually.
6. Report any words that had `inflections_warning` so the user can provide the full table.
7. Clear working files:
   ```powershell
   python -c "open('corrections.json','w').write('{}'); open('extra_inflections.json','w').write('{}')"
   Remove-Item proposals.json
   ```

---

## corrections.json format

Plain list (simplest — most entries):
```json
{
  "aiziet":   ["iet"],
  "saule":    ["saule"],
  "neglīts":  ["nebūt", "glīts"]
}
```

Dict with extra fields (when you need status, note, or senses):
```json
{
  "acots":    {"gloss": [], "status": "unknown"},
  "atbļaut":  {"gloss": ["kliegt"], "note": "uncertain"},
  "zāles": {
    "gloss": ["zāles"],
    "senses": [
      {"hint": "medikamenti", "gloss": ["zāles"]},
      {"hint": "augs, daba",  "gloss": ["zāle_augs"]}
    ]
  }
}
```

Both formats can be mixed freely in the same file. `build_proposals.py` normalises them.

---

## Proposals table format

Output ONLY this table — no preamble, no extra sections:

| ID | Word | Definition (short) | Proposed gloss | Corpus | ⚠ | Uncertainty | Synset members |
|----|------|-------------------|----------------|--------|---|-------------|-------------|
| 1 | aiziet | iet | `["iet"]` | | | | staigāt, soļot, cilpāt |
| 2 | atmeimurot | meimurojot atkļūt šurp | `[]` unknown | | ⚠ | dialectal; no LSL sign likely | atnākt |
| 3 | atklāts | vaļējs/neslēpts | `["atklāts"]` | | ⚠ | new gloss token | atvērts |
| 4 | zāle | augs; liela telpa | `["zāle_augs"]` / `["zāle_telpa"]` | x | ⚠ | homograph — 2 meanings | halle, istaba, zālājs |
| 5 | lēnāk | nav ātrs | `["lēns"]` | x | | | |

- ⚠: mark any entry where gloss is uncertain.
- Corpus column: `x` if found in corpus.
- Uncertainty column: one-sentence reason for ⚠.
- Do NOT list inflected forms — they are applied automatically.

---

## What to never do

- Do not read `current_batch.json` — read `batch_summary.json` instead.
- Do not read `lsl_dict.json` — use `gloss_index.txt` for token lookup.
- Do not read `lsl_synsets.csv` — synset info is in `batch_summary.json`.
- Do not spawn agents to search the corpus — use `tools/corpus_search.py`.
- Do not write raw JSON to `lsl_dict.json` directly — always use `write_batch.py`.
- Do not fetch inflections for batch words yourself — they are pre-fetched in `current_batch.json`. For synset siblings, use `tools/fetch_inflections.py`.
- Do not read inflection output into context — `fetch_inflections.py` writes to file without loading into memory.
- Do not write a one-off build script — always use `tools/build_proposals.py` with `corrections.json`.
- Do not trust `lemma_db.sqlite` as authoritative — use only as a hint.
- Do not write gloss as a string — always a list.
- Do not overwrite an existing gloss when patching collisions — always merge into `senses`. Read the existing value first; if it has a gloss, the result must have `senses`.
- Do not add entries without human review.
- Do not modify source CSV files in `tools/`.
- Do not use `ambiguous` field — `senses` presence implies ambiguity.
