# Gemini

Read and follow AGENTS.md (server lock rules included) before touching the production server.

---

## Work Log

### 2026-12-12 — French Language Upgrade: Codebase Audit & Design Doc Critique
- **Reviewed codebase:** `sofyana/settings.py`, `quiz/` (`models.py`, `taxonomy.py`, `answers.py`, `labels.py`, `views.py`, `widgets.py`, `recommend.py`, `progress.py`, `competitions.py`, `games.py`, `applications/`, `ai/search.py`, templates, privacy & third-party tests), and `qastudio/` (`models.py`, `services.py`, `certification.py`, `sampling.py`, `lint.py`, `ai_review.py`, `taxonomy.py`, `views.py`).
- **Reviewed design doc:** `sofyana_french_implementation_design.md` (448 lines).
- **Key findings (full details in `upgrades.md`):**
  1. **QA Studio blind spot:** The spec omits Sofyana's existing `qastudio/` certification workflow; meanwhile `qastudio/lint.py` (`LINT-07`/`09`/`10`/`12`), `ai_review.py`, `taxonomy.py` (defaults to `arithmetic`), and `models.py` (`Exactitude mathématique`, no subject reviewer scope) have math-only/bilingual assumptions that must be generalized.
  2. **Silent bugs in `quiz/`:** `answers.py:normalize_text()` strips all French accents; `labels.py:translate_label()` translates French words (`et`→`and`, `ou`→`or`, `Chat`→`Cat`) when UI is EN; `practice_question.html` gates hints on `question.hint_en`; `competitions.py:grade_skills()` would mix French questions into live Math competitions if `Competition` isn't subject-scoped.
  3. **Over-engineering & scope:** Replace §7's 17-table schema with a lightweight `subject` field on `SkillDomain` and `Competition`, Git-versioned French datasets (`quiz/french/data/`), lowercase slugs (≤50 chars to fit `ProblemInteraction.topic` / `ParentAssignment.topic_slug`), existing 3-level difficulty scale, and existing `missions` pattern for Phase 3 Reading passages. Launch Grades 3–6 first (matching `SHOW_EARLY_GRADES=0`) and park Phase 4 (LLM writing + child voice recording/STT) for a separate privacy/Law 25 RFC.
- **Next step (updated 2026-12-12):** Plan amended after a code cross-check — read `upgrades.md` §5 (authoritative). All 8 owner decisions settled (§5.4). Work starts with Phase 0a (invisible guard rails) only.
