# Sofyana — Upgrades Log

This file tracks major product/architecture upgrades, design critiques, decisions, and rollout phases.

---

## Upgrade 1: French Language Subject (`français langue d’enseignement`)

- **Date:** 2026-12-12
- **Reviewer:** Gemini
- **Reviewed spec:** `sofyana_french_implementation_design.md`
- **Status:** Design evaluated (Gemini), cross-checked against the code and amended (Claude, 2026-12-12). **§5 below is the authoritative plan; where §3–§4 disagree with §5, §5 wins.** All owner decisions settled (§5.4). Next: Phase 0a only, then stop for owner review before the subject switcher (0b).

### 1. Executive Verdict

**Verdict: Adapt and streamline — do NOT implement `sofyana_french_implementation_design.md` literally as written.**

The design doc has strong pedagogical instincts (Québec PFEQ terminology, deterministic-first generators, accent preservation, phased rollout, privacy caution), and it honestly notes in §12 that it was drafted without repository access. Because of that, it misses **Sofyana's actual production architecture** — most critically the **QA Studio approval pipeline (`qastudio/`)**, the **minimalist SQLite/Django/HTMX/Alpine design**, **existing Missions/Applications multi-checkpoint patterns**, and **several silent math-only assumptions in `quiz/`** that would actively break French exercises or corrupt live Math features if not fixed first.

Keeping Sofyana's elegance means **extending the existing 2-table taxonomy + generator + QA Studio pipeline with a `subject` axis**, NOT building the 17-entity parallel schema or jumping straight into live LLM writing/audio-recording pipelines.

---

### 2. What the Design Doc Gets Right (Keep)

1. **Same app, same UX, same accounts (§1, §4):** French lives beside Maths inside Sofyana with shared accounts, stars, assignments, streaks, and Tailwind/HTMX/Alpine UI components.
2. **Deterministic-first evaluation (§1, §5.2–5.3):** Curated Québec French lexicons, conjugation tables, and annotated sentence templates instead of runtime LLM generation (matches Sofyana's own decision in `docs/problem-solver/UPGRADE.md`).
3. **Linguistic rigor (§5.1–5.3, §6.1):** Explicit Québec PFEQ grammar terms (*groupe du nom*, *donneur/receveur d’accord*, *prédicat*, *complément de phrase*), strict diacritic preservation, no naive irregular-verb suffix rules, disambiguating context for homophones, and distinguishing grammatical class from syntactic function.
4. **Vertical slice & feature flag (§1, §10, §12):** Ship behind a flag (e.g. `SOFYANA_FRENCH=1`, mirroring `SOFYANA_EARLY_GRADES`) starting with a single end-to-end conjugation vertical slice before scaling content.

---

### 3. Critical Gaps & Weaknesses Against Sofyana's Actual Codebase

#### A. Missing QA Studio & Approval Pipeline Integration (Major Gap)
Sofyana already has a production approval & certification engine in `qastudio/` (`QuestionSample`, seeded fingerprints, 13 auto-lint rules in `qastudio/lint.py`, advisory AI blind-solver/reviewer in `qastudio/ai_review.py`, 6-criterion human rubric, `SkillCertification` `LOCKED → CERTIFIED → DEGRADED` gate, and in-practice student reporting `🚩`). The design doc is unaware of `qastudio/` and proposes ad-hoc status flags (`curriculum_mapping_status`, `validation_state`, `review_status`).

Worse, **`qastudio/` currently assumes every skill is bilingual Math** and will break on French skills until adapted:
- `qastudio/lint.py`:
  - `lint_payload()` renders **both `'fr'` and `'en'`** and runs `LINT-07` (`rule_language`), which emits an `ERROR` (auto-flagging the sample!) whenever French words appear in the EN rendering. French-subject content must stay in French regardless of UI language.
  - `LINT-09` (`rule_length`) hard-errors at >450 chars — incompatible with reading passages (`Lecture`), just as `lint_mission()` had to carve out `MISSION_STORY_MAX = 700`.
  - `LINT-10` (`rule_grammar`) flags `de le`, `à le`, un-elided vowels — which may be intentional prompts in error-spotting/correction exercises.
  - `LINT-12` (`rule_primary`) is math-only (`√`, negative numbers).
- `qastudio/models.py`: `CRITERIA` hardcodes `('accuracy', 'Exactitude mathématique', 'Mathematical accuracy')`; `ReviewerProfile` can scope by `grades`/`domains`/`skills`, not by `subject`.
- `qastudio/ai_review.py`: `SOLVE_SYSTEM`, `REVIEW_SYSTEM`, and `DIAGNOSE_SYSTEM` hardcode *"elementary-school math teacher"*, bilingual parity checks, and primary-math rules.
- `qastudio/taxonomy.py`: Tier 2 (`domain`) resolves from numeric math audit IDs `QC-001..236` (`quiz/curriculum.py`) and defaults to `'arithmetic'` — every French skill would be categorized under **Arithmétique** in QA Studio.

#### B. Silent Technical Traps in `quiz/` That Will Break French
1. **Global accent stripping in `quiz/answers.py:154-161`:** `normalize_text()` uses NFKD decomposition and strips all combining marks (`é → e`, `à → a`, `ç → c`). Under `answer_type='text'`, `"a"` matches `"à"`, `"ou"` matches `"où"`, `"eleve"` matches `"élève"`. We MUST add accent-preserving French answer types (e.g., `french_strict`, `french_word`, `french_sentence` using Unicode NFC, apostrophe normalization `’`/`'`, explicit case/punctuation rules) while leaving math `'text'` intact.
2. **Choice translation mangling in `quiz/labels.py:129-180`:** When UI `lang == 'en'`, `localize_problem()` runs `translate_label()` regex replacements (`et` → `and`, `ou` → `or`, `Chat` → `Cat`, `Pomme` → `Apple`, etc.). A French grammar or homophone question (`et / est`) opened with EN UI would be silently corrupted. French-subject problems must bypass `translate_label()` and keep stimulus/choices/answers in French (while UI chrome and optional parent-facing explanations/tips can follow `lang`).
3. **Hint visibility bug in `quiz/templates/partials/practice_question.html:97,221,322`:** Templates check `{% if question.hint_en %}` before showing the hint button even when `lang == 'fr'`. Any French-only generator leaving `hint_en` blank will hide hints completely. Fix to `{% if question.hint_fr or question.hint_en %}`.
4. **Math-only practice hooks in `quiz/views.py`:**
   - `practice_check` runs numeric `diagnose()` on untagged wrong answers (lines 813–833).
   - `practice_next` randomly sets `show_illustration = True` 30% of the time (lines 720–723).
   - `quiz/generators/base.py` `_shuffle_mc` / `_tagged_shuffle_mc` have numeric-oriented fallback logic.
5. **Slug length & convention mismatch:** The design doc proposes `FR-CONJ-001` IDs. Sofyana exposes lowercase semantic slugs in `/practice/<slug:topic>/` and stores them in `Skill.slug` (`max_length=60`), `ProblemInteraction.topic` (`max_length=50`), and `ParentAssignment.topic_slug` (`max_length=50`). Use lowercase slugs ≤50 chars (e.g., `fr-g3-present-er`) and put `FR-CONJ-010` + verified PFEQ references in `Skill.curriculum_ref`.
6. **Grades 1–2 hidden in prod (`SHOW_EARLY_GRADES=0`, Decision D1):** Sofyana currently serves Grades 3–6 in production (`sofyana/settings.py:53`). The design doc budgets substantial effort for Grade 1–2 phonology (`PHON`, 10 skills) and optional letter tracing. Launching French for **Grades 3–6 first** aligns with active users and avoids early-literacy audio/tracing bottlenecks in Phase 1–2.

#### C. Existing Production Features Missed by the Design Doc
1. **Competitions (`quiz/competitions.py:48-58`) — HIGH RISK:** `grade_skills(grade)` pulls *all* active `topic_groups()` for that grade. Adding active French skills without adding `subject` filtering to `Competition` will silently inject French questions into live Maths competitions!
2. **AI Search (`quiz/ai/search.py`) — TOKEN BLOAT:** Currently injects all ~260 active skills into the LLM system prompt and explicitly instructs *"elementary-school math practice app"*. Adding 150 French skills (~410 total) will blow up prompt size/latency/cost unless scoped by subject or pre-filtered.
3. **Home / Practice / Dashboard / Parent UX (`views.py`, `base.html`, `index.html`, `practice.html`, `parent_dashboard.html`):**
   - No `subject` switcher exists yet (`Maths` | `Français`, sticky in session like `lang`).
   - `practice.html` renders all `topic_groups` in the bottom "Changer de compétence" drawer — needs filtering by current subject (and ideally grade).
   - `recommend.py` mixes all skills in `catalog` — needs subject scoping.
   - `views.py:1167` (`dashboard`) and landing/search copy hardcode *"en maths"*.
   - `base.html` sidebar search (`SKILLS` JSON) needs subject tagging/badges so results clearly distinguish `📐 Maths` vs `📖 Français`.
4. **Missions synergy (`quiz/applications/missions.py` + `mission.html`):** Sofyana *already* built a vetted multi-checkpoint story UI (1 narrative on top + 3–5 sequential graded checkpoints below, each tagged with its own skill). Phase 3 Reading comprehension (`Lecture`) can reuse this exact architecture instead of inventing a new passage engine from scratch!
5. **Existing Read-Aloud (`partials/speech_js.html`) & Zero-Third-Party Policy (`quiz/test_no_third_party.py`):**
   - Browser Web Speech API (`fr-CA`) already exists for accessibility, though its math symbol replacement (`+` → `plus`, etc.) should be gated or harmless for French.
   - `test_no_third_party.py` enforces **zero third-party browser requests** — any prerecorded/neural Québec French audio for Dictation/Oral MUST be self-hosted under Sofyana static/media files.

#### D. Over-Engineering in §7 (Data Model) & Scope Risk in Phase 4 (Writing/Oral)
- **§7 proposes 17 entities** (`Subject`, `CurriculumVersion`, `Competency`, `CurriculumExpectation`, `SkillExpectation`, `SkillGradeMapping`, `SkillPrerequisite`, `Lexicon`, `VerbForm`, `Passage`, `AudioAsset`, `ExerciseInstance`, `WritingSubmission`, `OralSubmission`, etc.).
- **Sofyana's actual model:** 2 taxonomy tables (`SkillDomain`, `Skill`), 1 attempt table (`ProblemInteraction`), 1 assignment table (`ParentAssignment`), Git-versioned curriculum mapping (`quiz/curriculum.py` + `docs/curriculum/`), and Git-versioned JSON/Python datasets (`quiz/applications/templates/*.json`).
- **Recommendation:** Add ONE `subject` field (choices `'math'`, `'fr'`, default `'math'`, indexed) on `SkillDomain` (and on `Competition`), keep Lexicon/VerbForms/Sentence templates as versioned JSON/Python data in `quiz/french/data/`, keep curriculum mappings in `docs/french/` + `quiz/curriculum.py` + `Skill.curriculum_ref`, and use Sofyana's existing grade-specific `Skill` rows instead of a `SkillGradeMapping` join table.
- **Difficulty levels:** Keep Sofyana's existing 3-level scale (`easy`, `medium`, `hard`) — NOT 5 levels — so `recommend.py`, `practice.html`, `qastudio`, and `LEVEL_STARS` work seamlessly.
- **Diagnostic error codes:** Plug the design doc's French error codes (in lowercase `snake_case`, e.g. `agr_gender`, `agr_number`, `agr_subject_verb`, `conj_person`, `orth_accent`, `orth_homophone`) directly into `ProblemInteraction.error_type`, `ERROR_TYPE_LABELS` (`quiz/views.py`), and `TIPS` (`quiz/progress.py`).
- **Defer Phase 4 (Free Writing LLM grading + Audio Recording/STT):** Sofyana is strictly data-minimized (children have usernames only, no emails, no audio, no PII sent to third parties). Child voice recording + external STT + Law 25 consent/retention legal obligations + async worker infrastructure are a completely different risk class. Park Phase 4 as a separate future proposal; ship deterministic + reading French cleanly first.

---

### 4. Proposed Way Forward (Lean, Sofyana-Native Roadmap)

#### Pre-Flight Decisions Needed from Owner
1. **Grades scope for initial launch:** Grades 3–6 first (matching `SHOW_EARLY_GRADES=0` / Decision D1), or Grades 1–6? *(Recommended: Grades 3–6 first.)*
2. **French UI when app language is EN:** Keep French exercises/prompts/choices strictly in French while UI chrome & parent reports follow EN/FR? *(Recommended: Yes — it is français langue d'enseignement.)*
3. **QA approval mode for French:** Gate French skills behind `QA_GATE_ENABLED` / per-subject certification (or template-level gate like Applications) so unreviewed French skills never reach students even when `SOFYANA_FRENCH=1`? *(Recommended: Always gate French skills via QA Studio certification, independent of math's `QA_GATE_ENABLED` toggle.)*
4. **Phase 4 (Writing AI + Oral recording):** Agree to park as a separate post-launch spec so Phases 0–3 stay fast, deterministic, offline-friendly, and privacy-clean? *(Recommended: Yes.)*

#### Phased Execution Plan

> **Superseded for Phase 0 by §5.3** (Phase 0 is split into 0a / 0b; `Competition.subject` and `ReviewerProfile.subjects` are dropped; the flag becomes `off | beta | on`). Phases 1–4 below stand, with the additions in §5.3.

| Phase | Scope | Concrete Sofyana Changes | Exit Gate |
|---|---|---|---|
| **Phase 0: Foundation & Subject Plumbing** | Multi-subject support without changing Math behavior; PFEQ Grades 3–6 audit | • Add `subject` (`math`/`fr`, default `math`) to `SkillDomain` & `Competition` (additive migration)<br>• Feature flag `SOFYANA_FRENCH` (`0` by default)<br>• Sticky subject switcher (`Maths` \| `Français`) in session, Home, Progress, Parent Dashboard, Assignment Picker, AI Search<br>• Fix `quiz/answers.py` (add NFC accent-preserving `french_word`/`french_strict`/`french_sentence` + mobile accent helper bar `é è ê à ç ù ô î û œ`)<br>• Fix `quiz/labels.py` (skip `translate_label` for French-subject skills) & `practice_question.html` (`hint_fr or hint_en`)<br>• Make `qastudio` subject-aware (`lint.py`, `taxonomy.py`, `ai_review.py`, `ReviewerProfile.subjects`, generic accuracy criterion)<br>• Ingest & verify PFEQ Grades 3–6 French expectations in `docs/french/` | All existing math tests green; `Competition` excludes French; QA Studio lints & previews French cleanly; `SOFYANA_FRENCH=0` produces zero visible diff |
| **Phase 1: Vertical Slice → Core Deterministic French (Grades 3–6)** | Prove end-to-end with 1 Conjugation skill first, then expand to ~35–45 verified skills across **Conjugaison**, **Accords**, **Classes de mots**, **Orthographe grammaticale (homophones & accents)** | • Curated, licensed/original `quiz/french/data/` (verb tables, lexicon with gender/number/class, annotated Québec sentence templates)<br>• Reuses existing `multiple_choice`, `text_input`, `ordering`, `mix_match` widgets<br>• Add 1 clean new widget: `select_tokens` (tap words in sentence by token ID, keyboard + touch accessible, with frozen `answered_card` review)<br>• Wire French error codes into `ERROR_TYPE_LABELS` & `progress.TIPS` | Vertical slice approved by owner; all launched skills pass unit tests + QA Studio lint + AI blind solve + human certification |
| **Phase 2: Syntaxe, Ponctuation, Vocabulaire & Self-Hosted Dictation** | Expand to ~75–90 verified skills (Grades 3–6) | • Syntaxe (manipulations: remplacement, effacement, déplacement), Ponctuation, Vocabulaire (familles, préfixes/suffixes, synonymes/antonymes, polysémie en contexte)<br>• Optional self-hosted Québec French audio clips (zero third-party calls) for Orthographe/Dictation with replay & transcript/accommodation flags | Audio assets verified & self-hosted; `test_no_third_party` green; parent/student dashboard parity verified |
| **Phase 3: Lecture & Littérature (Missions-style Passages)** | Reading comprehension & Québec literary genres (~20–30 curated passages) | • Reuse/generalize the `quiz/applications/missions.py` multi-checkpoint architecture: immutable passage + 3–5 checkpoints (repérage explicite, inférence, idée principale, référent, vocabulaire en contexte), each updating `ProblemInteraction` for its tagged skill<br>• Vetted in QA Studio via the same template-level approval pipeline | Passages reviewed for grade level, evidence spans, and unambiguous keys |
| **Phase 4 (Parked / Future): Early Grades 1–2, Guided Writing & Oral** | Separate design & privacy/legal review after Grades 3–6 French is proven in production | • Enable Grades 1–2 (`PHON`, decoding) alongside Math `SHOW_EARLY_GRADES`<br>• Separate Law 25 / consent / retention / AI rubric calibration RFC before any child free-text or voice recording | Explicit owner & privacy sign-off |

---

### 5. Cross-check & Amendments (Claude, 2026-12-12) — AUTHORITATIVE

Every claim in §3 was checked against the code. Confirmed: accent stripping (`quiz/answers.py:154`), EN translation of French choices (`quiz/labels.py:46-97`, only when `lang == 'en'`), hints gated on `hint_en` (`practice_question.html:97,221`), competition leak (`quiz/competitions.py:49`), QA Studio lint/taxonomy/AI-review math assumptions, 50-char `topic` / `topic_slug`, math-only AI search prompt. Corrections and additions below.

#### 5.1 Corrections to §3

1. **MC builders are mostly fine for words.** `_tagged_shuffle_mc` only pads numeric answers and dedupes by exact label (`a` / `à` stay distinct). Only plain `_shuffle_mc` pads with numbers → French generators use `_tagged_shuffle_mc` (or their own builder), never `_shuffle_mc`.
2. **Existing widgets do not cover ~85% as-is.** `ordering` accepts exactly one sequence (`views.py` `_check_practice`), so syntax items with a movable *complément de phrase* need an accepted-orders list (or a prompt constrained to one order). `mix_match` is keyed by left label, so two identical left items collide.
3. **A French answer type must return early in `check_answer`** (like `clock_time`, `answers.py:230`); otherwise it falls through to the accent-stripping universal fallback and the numeric fallback.
4. **No `Competition.subject` field yet.** Filter `grade_skills()` to `subject == 'math'` + a test. Add the field only when French competitions are actually wanted.
5. **No `ReviewerProfile.subjects`.** French skills live in their own `SkillDomain` rows; domain scoping already covers reviewer assignment.

#### 5.2 Traps missed in §3

1. **Hidden ≠ blocked.** `practice_page` / `practice_next` only check `topic in GENERATORS` and `_skill_locked` → `is_skill_live`, which returns `True` whenever `QA_GATE_ENABLED` is off (it is off in prod). Filtering `taxonomy._load()` alone would leave French reachable by URL, assignment, AI search or day review. **The French gate must sit in `_skill_locked` / `is_skill_live`**, modeled on Applications' always-on gate.
2. **Kill switch.** `SOFYANA_FRENCH` = `off | on`, default `off`. Owner decision 7: no beta allow-list — once `on`, each French skill reaches every student as soon as it is certified. The flag stays as the one-switch kill switch.
3. **Read-aloud voice follows UI language** (`partials/speech_js.html:23-30`): French content would be read with an English voice in EN mode. For French skills the voice is always `fr-CA` (content language, not UI language). Read-aloud on Lecture items changes the measured skill → treat as an accommodation and record it.
4. **LINT-06 enforces France typography** (space before `; ! ?`). Québec/OQLF usage differs. Owner decision 8: OQLF for French-subject content (see §5.6); math lint behaviour unchanged.
5. **French would share the free daily quota** (`quiz/plans.py` counts all interactions). Owner decision 6: French does **not** count — `answered_today()` counts math-subject interactions only.
6. **French skills must declare `Skill.answer_type`**; inference defaults to `'text'` (accent-stripping).
7. **Mobile predictive keyboards.** Input already has `spellcheck="false" autocapitalize="off"`; add `autocorrect="off"`. iOS QuickType can still suggest the correct spelling → strict spelling targets prefer MC / token selection over free typing.
8. **Certification capacity.** Owner decision 5: for now French is certified by the LLM (Anthropic, via the existing `qastudio/ai_review.py` client), not a human reviewer. See §5.7 for the guard rails this requires.
9. **Skill rows ship via seed data migrations** (pattern: `quiz/migrations/0037_seed_missions.py`), deployed by `sofyana-work deploy` (migrate). French skills are seeded behind the French gate, never visible on seed alone.

#### 5.3 Amended phase plan

| Phase | Scope | Exit gate |
|---|---|---|
| **0a — Invisible guard rails** (deployable alone) | • `SkillDomain.subject` (`math`/`fr`, default `math`, additive migration); `subject` exposed in `topic_groups()` / `topic_meta()` / `skill_index()`<br>• `grade_skills()` math-only; AI search + `ai_enrich_skills` scoped to math<br>• `quiz/plans.py`: French interactions excluded from the daily count<br>• `SOFYANA_FRENCH = off\|on` + always-on French gate enforced in `_skill_locked` / `is_skill_live` and in listings<br>• Accent-preserving French answer type(s) (NFC, `’`/`'` unified, per-skill case policy) with early return in `check_answer`<br>• `localize_problem` / `translate_label` bypass for French-subject problems; read-aloud voice by content language<br>• Hint button on `hint_fr or hint_en`<br>• Tests for each item, incl. "French skill unreachable by URL when off" | All math tests green; with flag `off`, zero visible diff and French unreachable by any route |
| **0b — Subject switcher (UX)** | Mock first, owner approves, then build: sticky `Maths \| Français` (session, like `ui_lang`) on Home, Practice drawer, Progress, Parent Dashboard, Assignment picker, sidebar search | Owner sign-off on screenshots (mobile + desktop) |
| **QA Studio, just enough** | Generalize only what the first French skill needs: French-only render for prompt/choices (EN still linted for hints/explanations), LINT-07/09/10/12 subject-aware, LINT-06 OQLF rules for French, QA taxonomy fields for French, French solver/reviewer prompts, generic accuracy criterion label, **AI certification path (§5.7)** | First French skill lints clean and is AI-certified end-to-end; owner looks at the vertical slice before more skills are certified |
| **1 — Vertical slice, then core** | As §4 Phase 1, plus: ordering accepts multiple orders; `select_tokens` widget; French generators use `_tagged_shuffle_mc` | As §4, with AI certification (§5.7) in place of human certification |
| **2–4** | As §4 | As §4 |

#### 5.4 Owner decisions

| # | Decision | Status |
|---|---|---|
| 1 | Grades 3–6 first | **Agreed** |
| 2 | French content stays French in EN UI | **Agreed, with:** hints/explanations stay bilingual (`hint_en`, `explanation_en`) — EN-UI families are often parents of children in French schools, and EN explanations let them help |
| 3 | French always QA-gated | **Agreed, implemented like Applications:** always-on French gate, independent of `QA_GATE_ENABLED` |
| 4 | Park writing & oral (Phase 4) | **Agreed** |
| 5 | Who certifies French content in QA Studio | **Decided: the LLM (Anthropic) for now**, with the guard rails in §5.7; human review can be added later without rework |
| 6 | Does French share the free daily quota | **Decided: no** — French questions never count toward the free daily limit |
| 7 | Beta allow-list for piloting French on prod | **Decided: no beta** — French skills go live for all students as soon as certified; `SOFYANA_FRENCH` is the kill switch |
| 8 | Typography standard for French content | **Decided: OQLF** (Québec and the US). Later: country variants (France / Africa → France French), see §5.6 |

#### 5.5 Working rules for every agent on this upgrade

- French work happens on its own branch from `master`, never mixed with other work in progress (e.g. `clock-wave2` missions).
- One phase per reviewable change; stop after 0a and after the 0b mock for owner review.
- Prod deploys follow `AGENTS.md` (server lock). `SOFYANA_FRENCH` stays `off` on prod until the vertical slice (one AI-certified conjugation skill + the 0b switcher) has been seen by the owner.

#### 5.6 French variants (decision 8, future-proofing)

OQLF Québec French is the only variant built now; it is also used for the US. Later, France and francophone Africa get France French. To keep that cheap later without building it now:

- Variant-specific rules live behind one variant key (`qc` now; `fr` later), never hardcoded: typography (LINT-06 and any punctuation answer keys), and lexicon / sentence-template entries that differ (e.g. *déjeuner / dîner / souper*, *courriel*, *magasiner*, currency `$` vs `€`).
- Data files in `quiz/french/data/` tag only the entries that differ by variant; the rest are shared.
- A real country variant is more than spelling: France's curriculum, grade names (CE2…CM2) and progression differ from the PFEQ, so a `fr` launch needs its own curriculum mapping. That is a separate future upgrade, not part of Phases 0–4.

#### 5.7 AI certification guard rails (decision 5)

QA Studio's AI review is advisory today; certification counts human-approved samples (`qastudio/certification.py`, `approved ≥ N`). Making the LLM the certifier for French means:

1. **Recorded as AI.** An AI approval is stored as such (model + prompt version), distinct from a human approval, so a human pass can be layered on later and AI-only certifications can be listed or revoked in one step.
2. **Strict bar per sample.** The blind solver's answer must match the key under the French answer checker, *and* the reviewer verdict must pass every criterion, *and* auto-lint must have no ERROR. Anything less leaves the sample for a human.
3. **Same N as math**, applied per skill.
4. **Student 🚩 reports stay the safety net.** A report on a French question sends the sample back to review and degrades the skill like today; reports are never auto-dismissed by the AI.
5. **Only generated samples go to the LLM.** Never a child's answers or report text (privacy rules unchanged).
6. **Owner looks at the vertical slice** before the AI certifies the rest of Phase 1.
