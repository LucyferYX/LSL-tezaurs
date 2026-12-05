### Generating inflections — mandatory priority order

**⚠ Always follow this order. Do not skip steps.**

**Step 1 — local XML** (`local_inflections.py` / `fetch_inflections.py`):
```powershell
$env:PYTHONIOENCODING="utf-8"; python fetch_inflections.py word1 word2 ...
```
This is always the first attempt. Most words are found here.

**Step 2 — online Tēzaurs** (only if Step 1 reports NOT FOUND):
Fetch `https://tezaurs.lv/{word}` and parse the inflection table from the page. This covers words missing from the local XML snapshot.

**Step 3 — manual derivation** (only if Step 2 also fails — page 404s or has no inflection table):
Use the declension/conjugation tables below. This is a last resort only.

The main risk area in manual derivation is **genitive palatalization** (k→ķ, n→ņ, l→ļ, t→š, d→ž, etc.) in some `-is`/`-s` nouns and 5th-declension `-e` nouns. When uncertain about palatalization, go back to Step 2 rather than guess.

---

#### Noun declensions

**1st declension — masculine `-s` / `-is` (regular)** — e.g. `putns`, `leopards`, `tītars`

| Case | Sg | Pl |
|------|----|----|
| Nom. | putns | putni |
| Gen. | putna | putnu |
| Dat. | putnam | putniem |
| Acc. | putnu | putnus |
| Loc. | putnā | putnos |

Pattern: strip `-s`, then add endings. Nom.pl = stem + `-i`.

**2nd declension — masculine `-is`** — e.g. `ezis`, `lācis`, `alnis`

These have palatalization in Gen.sg and throughout plural. You must know the palatalized stem.

| Case | Sg | Pl |
|------|----|----|
| Nom. | ezis | eži |
| Gen. | eža | ežu |
| Dat. | ezim | ežiem |
| Acc. | ezi | ežus |
| Loc. | ezī | ežos |

Common palatalization pairs: z→ž, c→č, n→ņ, l→ļ, k→ķ, g→dž (rare), t→š.
- `ezis` → `eža/eži` (z→ž)
- `lācis` → `lāča/lāči` (c→č)
- `alnis` → `aļņa/aļņi` (ln→ļņ)
- `kaķis` → `kaķa/kaķi` (no change — k before a stays k)
- `vilks` → `vilka/vilki` (no change)
- `gulbis` → `gulbja/gulbji` (b+j insertion — fetch these)

If unsure of the palatalized stem, fetch from tezaurs.

**3rd declension — masculine `-us`** (rare, e.g. `tirgus`) — use `local_inflections.py`.

**4th declension — feminine `-a`** — e.g. `lapsa`, `cūka`, `kaza`, `aita`

| Case | Sg | Pl |
|------|----|----|
| Nom. | lapsa | lapsas |
| Gen. | lapsas | lapsu |
| Dat. | lapsai | lapsām |
| Acc. | lapsu | lapsas |
| Loc. | lapsā | lapsās |

Pattern: strip `-a`, add endings. Nom.pl = stem + `-as`. No palatalization.

**5th declension — feminine `-e`** — e.g. `pele`, `bite`, `pūce`, `vāvere`

| Case | Sg | Pl |
|------|----|----|
| Nom. | pele | peles |
| Gen. | peles | peļu |
| Dat. | pelei | pelēm |
| Acc. | peli | peles |
| Loc. | pelē | pelēs |

Gen.pl uses palatalized stem + `-u`: pele→peļu, bite→bišu, pūce→pūču, ērce→ērču, spāre→spāru, vāvere→vāveru (no change when stem ends in r/v). When unsure of Gen.pl palatalization, use `local_inflections.py`.

**6th declension — feminine `-s`** (e.g. `govs`, `zoss`, `blakts`) — these are irregular, always use `local_inflections.py`.

---

#### Adjective declensions

**Short-form adjective — masculine** (e.g. `skaists`, `labs`, `mazs`)

| Case | Sg | Pl |
|------|----|-----|
| Nom. | skaists | skaisti |
| Gen. | skaista | skaistu |
| Dat. | skaistam | skaistiem |
| Acc. | skaistu | skaistus |
| Loc. | skaistā | skaistos |

**Short-form adjective — feminine** (e.g. `skaista`)

| Case | Sg | Pl |
|------|----|-----|
| Nom. | skaista | skaistas |
| Gen. | skaistas | skaistu |
| Dat. | skaistai | skaistām |
| Acc. | skaistu | skaistas |
| Loc. | skaistā | skaistās |

**Long-form adjective** — add `-ais`/`-ā` suffix to the short form stem and decline. Only needed when the word appears in long-form in text (e.g. `skaidrais`). Most common forms:

Masc: `-ais`, `-ajam`, `-ā` (loc), `-o` (acc), `-ie`, `-ajos`, `-iem`, `-os`, `-ā`
Fem: `-ā`, `-ajai`, `-ajām`, `-ās`, `-o` (acc.sg)

In practice, generate both short and long forms and merge (deduplicate).

---

#### Verb conjugations

**1st conjugation `-āt`** — e.g. `strādāt`, `mācīt` (subtype `-īt`)

Present tense (es/tu/viņš/mēs/jūs/viņi): strādā-ju, -ā, -ā, -ājam, -āt/-ājat, -ā
Past: strādā-ju, -ji, -ja, -jām, -jāt, -ja
Future: strādā-šu, -si, -s, -sim, -sit/-siet, -s; also `-šot` (3rd person oblique)
Imperative: strādā, strādājiet
Debitive: jā+strādā
Conditional: strādā-tu

Full form list for `strādāt`: strādā, strādāja, strādājam, strādājat, strādāji, strādājiet, strādājot, strādāju, strādājām, strādājāt, strādās, strādāsi, strādāsiet, strādāsim, strādāsit, strādāt, strādātu, strādāšot, strādāšu, jāstrādā

**1st conjugation `-ināt`** — e.g. `modināt`: modina, modini, modiniet, modinot, modinu, modināja, modināji, modināju, modinājām, modinājāt, modinām, modinās, modināsi, modināsiet, modināsim, modināsit, modināt, modinātu, modināšot, modināšu, jāmodina

**2nd conjugation `-īt`/`-ināt`** — e.g. `mācīt`: māca, māci, māciet, mācot, mācu, mācīja, mācīji, mācīju, mācījām, mācījāt, mācām, mācāt, mācīs, mācīsi, mācīsiet, mācīsim, mācīsit, mācīt, mācītu, mācīšot, mācīšu, jāmāca

**3rd conjugation** — stems ending in consonant clusters, very irregular — use `local_inflections.py`.

**Reflexive verbs** (`-ties`) — append reflexive suffixes: present adds `-s`/`-amies`/`-aties`/`-ies`/`-ieties`/`-oties`; past adds `-ies`/`-os`/`-āmies`/`-ās`/`-āties`; future adds `-sies`/`-sieties`/`-simies`/`-sities`; debitive: `jā-` + 3rd present + `-s`.

---

#### Compound words

For compound words where `local_inflections.py` returns only the nominative (1 form), derive the full paradigm by prepending the prefix to all forms of the base word:
- `mājdzīvnieks` → prepend `māj` to all `dzīvnieks` forms
- `garkājzirneklis` → prepend `garkāj` to all `zirneklis` forms
- `mājputns` → prepend `māj` to all `putns` forms

---

#### Passive participles with no tezaurs entry (`-ts` ending)

Words like `atcelts`, `anulēts`, `sakārtots` are passive participles acting as adjectives. They follow the **same short-form adjective pattern** as `skaists` above — apply both the masculine and feminine tables and collect all unique surface forms. Example for `atcelts`:

Masculine Vsk: atcelts, atcelta, atceltam, atceltu, atceltā
Masculine Dsk: atcelti, atceltu, atceltiem, atceltus, atceltos
Feminine Vsk: atcelta, atceltai, atceltas, atceltu, atceltā
Feminine Dsk: atceltas, atceltu, atceltām, atceltas, atceltās

Unique merged set (deduplicated): atcelts, atcelta, atceltam, atceltu, atceltā, atcelti, atceltiem, atceltus, atceltos, atceltai, atceltas, atceltām, atceltās

All forms map to the same gloss as the base verb.
There are a couple exceptions where singular and plural do not map to same sign: `cilvēks` and `cilvēki`, `bērns` and `bērni`.

For verbs, gendered adjectives, and participles the form count is even higher.
When adding a new word outside a batch, follow the mandatory priority order: `fetch_inflections.py` first, then online Tēzaurs, then manual derivation.
Note: verbs return ~200 forms (all conjugations, participles, negated variants). Nouns return ~8–10. All are valid and should be added.