# LSL-tezaurs

Dictionary-first Latvian → Latvian Sign Language (LSL) gloss mapping. This repo builds and holds `lsl_dict.json`, a lookup table from Latvian word forms to LSL glosses, plus the tools and source data used to populate it in reviewed batches.

### Read the Handbook here: https://lucyferyx.github.io/LSL-handbook

## What it is for

[LSL-demo](https://huggingface.co/spaces/LucyferYX/LSL-demo) translates a Latvian sentence by looking up each word in `lsl_dict.json`. Words that are not in the dictionary are fingerspelled. To update the demo, copy `lsl_dict.json` from this repo to `LSL-demo/data/lsl_dict.json`.

The demo currently uses only the top-level `gloss` of each entry. `senses` are stored for future homonym handling but are not used yet.

## Project structure

```
LSL-tezaurs/
├── lsl_dict.json              # The dictionary (output of this repo)
├── gloss_index.txt            # One gloss token per line (auto-generated after every write)
├── get_batch.py               # Picks the next batch of lemmas to review
├── write_batch.py             # Merges approved proposals into lsl_dict.json
├── txt/                       # Verified Latvian sentence / LSL gloss pairs (line-aligned)
├── tools/                     # Batch tools and source data (see below)
├── Tēzaurs.lv 2026 (Summer Edition)/   # NOT in the repo, download it (see below)
└── lemma_db.sqlite            # NOT in the repo, optional (see below)
```

`tools/` holds the scripts (`build_proposals.py`, `fetch_inflections.py`, `local_inflections.py`, `corpus_search.py`, `replace_gloss.py` and others), the source word lists (`lsl_vocab_priority.csv`, `lsl_synsets.csv`, `lsl_antonyms.csv`, `lsl_phrase_table.csv`) and `strategy_comparison.md`, which compares the dictionary approach with an LLM approach. It also holds two one-off notebooks kept for provenance, not part of the workflow: `new_code.ipynb` generated those four CSVs from the Tēzaurs LMF file, and `build_lemma_db.ipynb` built `lemma_db.sqlite`.

## Data that is not in this repo

The Tēzaurs.lv data dumps are too large for git (about 15 GB) and are listed in `.gitignore`.

### Tēzaurs.lv 2026 (Summer Edition), required for the batch workflow

1. Open https://repository.clarin.lv/repository/xmlui/handle/20.500.12574/160 (handle http://hdl.handle.net/20.500.12574/160).
2. Download `tezaurs_2026_3_wordforms_tei.xml.zip` (about 205 MB). Check its checksum against the one published on that page.
3. Unzip it into a folder named exactly `Tēzaurs.lv 2026 (Summer Edition)` in the repo root. You should end up with:
   `Tēzaurs.lv 2026 (Summer Edition)/tezaurs_2026_3_wordforms_tei.xml` (about 13 GB unzipped, so plan for the disk space).

This is the only dump the scripts read (`get_batch.py` and `tools/local_inflections.py` use it to look up inflected forms). The first run builds `tools/xml_index_cache.json` from it automatically, which can take a while.

The other files in that CLARIN-LV item (`tei.xml`, `lmf.xml`, `.ispell`, `.pgsql.gz`) are not needed to run anything. `lmf.xml` was used once, in `tools/new_code.ipynb`, to generate the CSVs in `tools/` (which are already in this repo); `tei.xml` was only inspected there.

A newer Autumn 2026 edition exists (handle 20.500.12574/162, files named `tezaurs_2026_4_*`). The dictionary was built on the Summer edition and the scripts expect its file name, so use Summer unless you update the paths in `get_batch.py` and `tools/local_inflections.py`.

### `lemma_db.sqlite`, optional

An inflected-form → lemma lookup used only by `tools/build_corpus_map.py`. Its output (`tools/corpus_form_map_cache.json`) is already in this repo, so you only need it if you re-run that script. The original was built from the 2025 Summer Edition (handle 20.500.12574/132) with `tools/build_lemma_db.ipynb`. To rebuild it, download that zip or point the notebook at the 2026 wordforms zip (results will differ slightly).

## `lsl_dict.json` format

```json
{
  "saule":        {"gloss": ["saule"]},
  "policiste":    {"gloss": ["policija", "cilvēks"]},
  "zīmju valoda": {"gloss": ["zīme_valoda", "valoda_zīme"]},
  "temperatūra":  {
    "gloss": ["temperatūra_daba"],
    "senses": [
      {"hint": "gaisa/ūdens temperatūra",     "gloss": ["temperatūra_daba"]},
      {"hint": "cilvēka ķermeņa temperatūra", "gloss": ["temperatūra_veselība"]}
    ]
  },
  "atbļaut":      {"gloss": ["kliegt"], "note": "uncertain"},
  "rūdekas":      {"gloss": [], "status": "unknown"}
}
```

- Keys are lowercase word forms. Every inflected form is its own key, because there is no lemmatizer at runtime. Multi-word phrases are keys with a space.
- `gloss` is always a list. Several glosses are played in order, and consecutive glosses of one entry are played linked in the demo.
- A token with an underscore (`zīme_valoda`) is a single compound sign.
- `[]` with `"status": "unknown"` means no known sign, so the demo fingerspells the word. `"status": "dropped"` means the word is silently skipped.
- `"note": "uncertain"` marks a guessed gloss.
- `senses` lists homograph meanings, most frequent first. `senses[0]["gloss"]` must equal the top-level `gloss`.

## Populating the dictionary

Requires Python 3 and uses only the standard library. On Windows, set `PYTHONIOENCODING=utf-8` before running any script, or Latvian characters crash it.

1. `python get_batch.py --size 30` (add `--corpus-first` to prioritise words found in the corpus). This writes `batch_summary.json` and `current_batch.json`.
2. Review the batch and write the approved glosses to `corrections.json`: `{"aiziet": ["iet"], "saule": ["saule"]}`. Entries can also be dicts with `gloss`, `status`, `note` or `senses`.
3. `python tools/fetch_inflections.py word1 word2 ...` for synonyms you add that are not in the batch.
4. `python tools/build_proposals.py` expands the corrections and inflections into `proposals.json`.
5. `python write_batch.py proposals.json --yes` merges into `lsl_dict.json`, reports collisions and regenerates `gloss_index.txt`. Use `--dry-run` first to preview.
6. Resolve any collision by merging into `senses`. Never overwrite an existing gloss.

Steps 1 to 5 create working files (`batch_summary.json`, `current_batch.json`, `corrections.json`, `extra_inflections.json`, `proposals.json`). They are git-ignored and cleared after each batch.

To look words up in the corpus: `python tools/corpus_search.py word1 word2 ...`

## Corpus

`txt/latvian_sentences_N.txt` and `txt/lsl_glosses_N.txt` are line-aligned: line *k* of one is the gloss sequence for line *k* of the other. They are used as ground truth when choosing glosses.

## Data sources and attribution

Word forms and lemma data come from **Tēzaurs.lv 2026 (Summer Edition)**, AiLab IMCS UL, http://hdl.handle.net/20.500.12574/160, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Please cite it and check the licence terms before reusing or redistributing the dictionary.
