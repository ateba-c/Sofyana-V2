# Sofyana French Curriculum Coverage Report (Grades 3–6, Québec PFEQ)

> **Audit transparency:** Every PFEQ reference (FR-XXX-NNN) below is mapped as candidate_pending_human_pfeq_audit until a human curriculum reviewer signs off on the final official *Progression des apprentissages* alignment. All French skills remain hidden behind SOFYANA_FRENCH and the always-on French QA certification gate (upgrades.md §5).

## 1. Summary

- **Total Grades 3–6 French skills implemented:** **83** across **38** domains
- **Curated Québec French reading passages:** **20** (5 per grade, 80 comprehension checkpoints + 20 chronological ordering sets)
- **Regional variant:** FRENCH_VARIANT=qc (OQLF Québec typography and vocabulary; France variant r isolated behind ariant.py for future upgrade)
- **Full skill-by-skill CSV:** docs/french/curriculum_mapping.csv

## 2. Coverage by Grade

| Grade | Skills | Reading Passages |
|---|---:|---:|
| 3e année (Grade 3) | 31 | 5 |
| 4e année (Grade 4) | 23 | 5 |
| 5e année (Grade 5) | 16 | 5 |
| 6e année (Grade 6) | 13 | 5 |

## 3. Coverage by Module

| Module | Phase | Skills | QA Studio Tier 2 Field |
|---|---|---:|---|
| Conjugaison | Phase 1 | 13 | conjugaison |
| Accords | Phase 1 | 10 | accords |
| Classes | Phase 1 | 9 | classes |
| Orthographe | Phase 1 | 9 | orthographe |
| Syntaxe | Phase 2 | 11 | syntaxe |
| Ponctuation | Phase 2 | 5 | ponctuation |
| Vocabulaire | Phase 2 | 10 | vocabulaire |
| Dictee | Phase 2 | 4 | orthographe |
| Lecture | Phase 3 | 9 | lecture |
| Litterature | Phase 3 | 3 | litterature |

## 4. Partial Coverage & Parked Scope (Intentional per Owner Decisions)

- **Partial coverage (FR-READ-001, FR-READ-002 — reading fluency / oral phrasing):** Silent comprehension, explicit/inferential reading, referents, sequence, and read-aloud accommodation are covered in Phase 3; oral reading fluency requires child voice recording/STT and is intentionally deferred.
- **Parked (Phase 4 / Decision 1):** Grades 1–2 early literacy (PHON, decoding) — aligned with SHOW_EARLY_GRADES=0.
- **Parked (Phase 4 / Decision 4):** Open-ended LLM essay writing rubric and child voice recording / speech-to-text — requires a dedicated Law 25 privacy, consent, retention, and calibration RFC.
- **Parked (Phase 4 / Decision 8):** France / francophone Africa (FRENCH_VARIANT=fr) curriculum and grade-name mapping.
