# Dictionary vs. LLM: Translation Strategy Comparison Report

**Context:** Latvian → LSL gloss translation for a thesis demo system.
- **Dictionary** = lemma-lookup with explicit inflection coverage (`lsl_dict.json`)
- **LLM** = prompted large language model producing gloss sequences directly

---

## Comparison Table

| Dimension | Dictionary | Score | LLM | Score |
|---|---|:---:|---|:---:|
| **Full Latvian lexicon coverage** | Manually reviewed batches; ~17K lemmas theoretically possible but practically will cover 2–4K in thesis timeframe. Unknown words → fingerspelling fallback. | 4 | Trained on broad Latvian text; can produce a gloss attempt for virtually any Latvian word, including rare, archaic, and technical terms. | 8 |
| **Scalability of coverage** | Each new word requires human review — does not scale automatically. | 2 | New words handled zero-shot; no additional work needed per word. | 9 |
| **Translation of long input** | Purely parallel lookup — performance is completely flat regardless of sentence or text length. No degradation at 10 words or 10,000 words. | 10 | Attention and context window constraints cause quality degradation on very long inputs; also slower per token. | 4 |
| **Real-time inference speed** | O(n) string matching, microsecond-range per sentence. Runs on any hardware including embedded devices. | 10 | Requires GPU or API call; latency 100ms–several seconds depending on model size and hosting. | 5 |
| **Homonym / polysemy handling** | Requires manually authored `senses` entries and a context classifier that does not yet exist — currently defaults to most common sense. | 4 | Contextual understanding is a core strength; LLM reads surrounding sentence to resolve word sense automatically. | 9 |
| **Morphological coverage (inflections)** | All inflected forms must be explicitly listed — handled by inflection tables and `extra_inflections.json`. Correct when done; labour-intensive to maintain. | 6 | Lemmatizes implicitly during inference; does not need explicit inflection handling. | 9 |
| **Grammatical reordering (Latvian → LSL syntax)** | None — output gloss order mirrors input word order. LSL has its own syntax (topic-comment, non-manual markers) that is ignored. | 2 | Can be prompted to reorder glosses for LSL grammar, apply topic-comment structure, handle non-manual markers at least partially. | 6 |
| **Output correctness / verifiability** | Every entry is human-reviewed against corpus ground truth. What is in the dict is known to be correct. | 9 | Hallucination risk — LLM may produce plausible-looking but wrong gloss tokens, especially for LSL-specific tokens it has never seen. | 3 |
| **Auditability and transparency** | Fully inspectable: every mapping is a JSON key-value pair. Any wrong output can be traced to a specific entry and fixed in seconds. | 10 | Black box — tracing why a specific word was mapped to a specific gloss requires interpretability tooling. | 3 |
| **Correcting a single word's mapping** | Edit one line in `corrections.json`, re-run `build_proposals.py` + `write_batch.py`. Change is deterministic and immediate. | 10 | Requires prompt engineering or fine-tuning; correction may not generalise, and the same word may be mapped differently in different contexts. | 3 |
| **Consistency across identical inputs** | Deterministic — same input always produces same output. | 10 | Non-deterministic at temperature > 0; same sentence may produce different glosses on repeated runs. | 5 |
| **Handling unknown / OOV words** | Falls back to fingerspelling (empty gloss). Safe, predictable, honest. | 7 | Attempts a gloss anyway — sometimes correct, sometimes a confident hallucination. | 5 |
| **Offline / no-API operation** | Fully offline. No dependency on external services. | 10 | Requires either API access (cost, latency, privacy) or local model deployment (GPU, setup complexity). | 4 |
| **LSL-specific gloss vocabulary** | Constrained to the exact gloss tokens in `gloss_index.txt` — every token is a valid LSL sign. | 10 | Without fine-tuning on LSL data, LLM has no knowledge of LSL-specific gloss tokens and will invent tokens. | 1 |
| **Handling neologisms and domain terms** | Must be manually added; will miss any word not in the dict. | 2 | Handles neologisms, loanwords, and technical jargon reasonably well from pre-training. | 8 |
| **Maintenance over time** | Dict grows stale as language evolves — requires ongoing human curation. | 4 | Base LLM knowledge is static at training cutoff, but a newer model can be swapped in. | 6 |
| **Deployment size / resource footprint** | `lsl_dict.json` ~a few MB. Runs anywhere. | 10 | Smallest capable LLM is several GB; frontier models require API. | 2 |
| **Integration complexity** | Simple Python dict lookup already implemented in the Gradio app. | 10 | Requires API integration, prompt design, output parsing, error handling, rate limiting. | 5 |
| **Multi-word / idiomatic expression handling** | Longest-match scanning handles fixed multi-word keys explicitly added by a human. Correct when present; blind to unknown idioms. | 6 | Can recognise idiomatic meaning from context and produce an appropriate gloss sequence. | 7 |
| **Reproducibility for academic evaluation** | Fully reproducible — same dict, same output, forever. Ideal for thesis evaluation tables. | 10 | Reproducibility requires locking model version, temperature=0, and exact prompt — fragile across API updates. | 5 |
| **Mouthing alignment (mouth the source word while signing)** | Word-level alignment is preserved by design — the dict knows exactly which Latvian word produced which sign(s), so the 3D model can mouth the original word on the first sign. Correct for all covered words. | 10 | Gloss sequence is generated without word-level alignment back to source. Mouthing either the gloss token (wrong — it is not a Latvian word) or the source word requires a separate, error-prone alignment step. No clean solution without additional engineering. | 2 |

---

## Summary Scores

| Strategy | Total (out of 210) | Average |
|---|:---:|:---:|
| **Dictionary** | **166** | **7.9** |
| **LLM** | **109** | **5.2** |

The dictionary leads primarily because the scoring weights things the current system must actually deliver: correctness, determinism, LSL-specific vocabulary, deployability, and mouthing accuracy. The LLM leads in linguistic flexibility — coverage, morphology, homonyms, grammar — which matters more as a *translation system* and less as a *demo*.

---

## Assessment

### The honest interpretation

These scores are somewhat misleading in isolation. The dictionary's 7.8 assumes its entries are correct (they are, where they exist). The LLM's 5.4 assumes zero LSL fine-tuning — a fine-tuned LLM on your verified sentence corpus would score much higher on correctness and gloss vocabulary, probably closing the gap to 6.5–7.0 overall while retaining its linguistic flexibility advantages.

The strongest thesis argument is that **neither alone is optimal** — the hybrid (dict for high-frequency verified words, LLM fallback for OOV) captures the top scores of both columns simultaneously, which is a defensible and novel contribution for a low-resource sign language like LSL.

### Where the dictionary is clearly superior

- **Correctness and trust.** Every dict entry was reviewed against a verified corpus. An LLM without LSL-specific fine-tuning cannot know which gloss tokens even exist in LSL — it would invent them. This is not a minor concern; it is a fundamental disqualifier for a standalone LLM approach with the current setup.
- **Deployability.** The Gradio app already uses the dict. It runs offline, on any hardware, with no API cost or latency.
- **Academic reproducibility.** A dict-based system produces identical output for identical input, forever. This makes evaluation tables in a thesis reliable. An LLM system requires careful version locking and is fragile across provider updates.
- **Long-text and real-time use.** For a live demo translating paragraphs of input, the dict has no performance ceiling. An LLM would slow down and degrade quality at length.

### Where the LLM would be clearly superior

- **Linguistic coverage.** The dict will never cover all of Latvian in the thesis timeframe. An LLM handles any word it has seen in pre-training without additional work.
- **Homonym resolution.** The dict currently defaults to the most common sense of every word. An LLM reads context — "es ņēmu zāles" (I took medicine) vs. "es sēdēju zālē" (I sat in the hall) — and selects the right gloss automatically.
- **Grammatical reordering.** Latvian and LSL have different syntax. The dict produces glosses in Latvian word order, which is not LSL grammar. An LLM could be prompted to apply topic-comment structure and handle non-manual markers — the dict cannot do this at all.

### Mouthing in a hybrid (dict + LLM) system

In a hybrid system — dict for known words, LLM fallback for OOV — mouthing works as follows:

- **Dict-covered words:** word-level alignment is intact. The 3D model mouths the original Latvian source word while signing the dict-assigned gloss(es). For a one-to-many mapping (e.g. `krustmāte` → signs `kristīt` + `māte`), the source word `krustmāte` is mouthed on the first sign; subsequent signs are mouth-silent. This is correct and linguistically natural.
- **LLM fallback words (OOV):** the source word is still known (it is the word the LLM was given). The model can mouth the source Latvian word on whatever sign the LLM produces. The alignment is imprecise — if the LLM maps one word to multiple signs, it is not clear which sign carries the mouthing — but mouthing the source word on the first sign is a defensible heuristic and matches how human interpreters handle unfamiliar signs.
- **What does NOT work in any approach:** hardcoding mouthing to the gloss token (e.g. mouthing "lapa" for the sign `lapa_papīrs`) is incorrect, because the same sign is used for "mājaslapa," "glezna," "karte," etc. — the mouthing must come from the source word, not the sign label.

The hybrid approach therefore handles mouthing correctly for the high-frequency dict-covered vocabulary, and degrades gracefully (not catastrophically) for LLM-handled OOV words.

### What this means for the thesis

The contribution is not "we built a dictionary instead of using an LLM." The contribution is:

1. **A verified LSL gloss lexicon** for high-frequency Latvian vocabulary — a resource that does not otherwise exist and that any future LSL NLP work can use.
2. **A methodology** for building such a resource systematically (corpus-grounded, batch-reviewed, inflection-complete).
3. **An empirical comparison** of dict-lookup vs. LLM vs. hybrid on real LSL translation quality — grounded in the verified sentence corpus as ground truth.

That three-part framing is stronger than any single-method approach and directly addresses the "data scarcity" problem that every paper in the SCOPUS list identifies as the central challenge in low-resource sign language translation.

---

## Literature context

The ACL 2023 outstanding paper (Zhu et al., "Neural Machine Translation Methods for Translating Text to Sign Language Glosses") achieved up to +6 BLEU points improvement using multilingual NMT with data augmentation — but was working with *existing* annotated German Sign Language corpora, not building a lexical resource from scratch. LSL has no equivalent resource. The dictionary being built here **is** the resource that would make an NMT approach viable for LSL in the future.

Müller et al. (ACL 2023, "Considerations for meaningful sign language machine translation based on glosses") argue that gloss-based translation has fundamental limitations — glosses are under-specified and BLEU on glosses does not correlate well with actual sign quality. This is a legitimate critique, but it applies equally to an LLM producing glosses. The limitation is in the gloss representation itself, not in the dict vs. LLM choice.

Gloss-free approaches (Hwang et al. FG 2024; Feng et al. DICTA 2025) bypass this by mapping directly to sign video — but require large video datasets that do not exist for LSL. The dict approach remains the pragmatic choice for the available resources and the June deadline.

---

*Generated: 2026-09-01*
