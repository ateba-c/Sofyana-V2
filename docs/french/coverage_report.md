# French subject — coverage report (Grades 3–6)

Generated from the code catalogue (`quiz/french/__init__.py`); regenerate after any catalogue change.

> **Curriculum status.** The `catalogue_ids` (FR-CONJ-001…) are this product's own backlog ids from
> `sofyana_french_implementation_design.md` §3, **not official PFEQ codes**. Grade placement follows the PFEQ
> *Progression des apprentissages* as understood by the content reviewers, but no mapping has been checked
> against the Ministry documents yet: every row is `to_verify` in `curriculum_mapping.csv`, and Sofyana makes
> no claim of official alignment until a human curriculum review signs it off.

## Summary

- **Skills:** 83 in 38 domains (one domain per grade and module).
- **Reading passages:** 20 original texts (5 per grade), 82 comprehension questions, used by the Reading Missions (`/lecture/`) and the Lecture & Littérature skills.
- **Language variant:** Québec French (OQLF typography, Québec vocabulary), `SOFYANA_FRENCH_VARIANT=qc`. Data items carry no variant tag yet: before a France variant, tag every Québec-specific item `"variant": "qc"` (upgrades.md §5.6).
- **Answer checking:** deterministic (`quiz/answers.py` French types keep accents; `select_tokens`, `ordering` with every valid order). No LLM at practice time.

## Skills by grade

| Grade | Skills |
|---|---:|
| 3e année | 31 |
| 4e année | 23 |
| 5e année | 16 |
| 6e année | 13 |

## Skills by module

| Module | Skills |
|---|---:|
| accords | 10 |
| classes | 9 |
| conjugaison | 13 |
| dictee | 4 |
| lecture | 9 |
| litterature | 3 |
| orthographe | 9 |
| ponctuation | 5 |
| syntaxe | 11 |
| vocabulaire | 10 |

## Not covered (intentional)

- Grades 1–2 (phonology, decoding): parked with `SOFYANA_EARLY_GRADES` (decision 1).
- Open writing and oral communication (reading fluency included): need child text or voice processing — a separate privacy (Law 25) proposal first (decision 4).
- France / francophone Africa variant: separate curriculum, later (decision 8).
