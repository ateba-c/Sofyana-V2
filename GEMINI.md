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

### 2026-12-12 — Synced with `github/master` (`f7f58a6`) & Created §6 Execution Plan
- **Verified files:** Local `upgrades.md`, `GEMINI.md`, and `AGENTS.md` match `github/master` (`f7f58a6`). Noted `sofyana-v2` checkout is currently on `clock-wave2` (`0d519d8`) with another agent active in the repo.
- **Inspected Phase 0a hooks:** `quiz/plans.py`, `quiz/admin.py`, `quiz/management/commands/ai_enrich_skills.py`, `quiz/templatetags/quiz_extras.py`, `quiz/templates/partials/read_aloud.html`, `practice_widgets.html`, and latest migration `0037_seed_missions.py`.
- **Extra Phase 0a catches added to §6:**
  1. `quiz/views.py` (`practice_next` / `practice_check`) must also bypass the `plans.questions_left == 0` wall and suppress `free_left` banners for French skills (not just exclude French in `plans.answered_today()`).
  2. `practice_widgets.html:117` and `review_question.html:149` also gate hints on `question.hint_en` (same fix needed as `practice_question.html`).
  3. `answered_card.html` must render `prompt_fr` when `content_lang == 'fr'` so EN-UI day reviews keep French prompts intact.
- **Updated `upgrades.md`:** Added §6 (Execution Plan & Live Build Tracker, Phase 0a → 0b → 0c QA Studio → Phase 1–4 + multi-agent git worktree safety protocol).
- **Next step:** Start Phase 0a on an isolated branch/worktree from `github/master` (`french-phase-0a`) so `clock-wave2` is never disturbed.

### 2026-12-12 — Completed Phase 0a (Invisible Guard Rails) on `french-phase-0a`
- **Worktree:** Created isolated worktree `C:\Users\minko\Documents\SOFYANA\sofyana-french` on branch `french-phase-0a` from `github/master` (`f7f58a6`); `sofyana-v2` (`clock-wave2`) untouched.
- **Implemented:** `SOFYANA_FRENCH` (`off|on`) & `FRENCH_VARIANT` (`qc`) in `sofyana/settings.py`; `SkillDomain.subject` + additive migration `0038_skilldomain_subject.py` + admin filters; `taxonomy.py` subject exposure, `subject_of()`, `french_slugs()`, flag-keyed cache, and always-on French gate in `qastudio/certification.py` + `SkillCertification` cache-invalidation signals; math-only isolation in `competitions.py`, `ai/search.py`, and `ai_enrich_skills.py`; free daily quota exclusion in `plans.py` & `views.py`; NFC accent-preserving `french_word`/`french_strict`/`french_sentence` answer types with early return in `answers.py` + mobile accent bar; `content_lang='fr'` bypass in `labels.py` & `qastudio/sampling.py`; `fr-CA` read-aloud voice & hint/prompt template fixes across `practice_question.html`, `practice_widgets.html`, `answered_card.html`, `review_question.html`, `read_aloud.html`, `speech_js.html`.
- **Tests:** 14/14 new tests in `quiz/test_french_phase0a.py` passed; full 689-test suite ran with 688 pass + 1 pre-existing flaky apostrophe-escape assertion in `quiz.test_activity.DayReviewTests.test_child_opens_a_day` (passed 6/6 on re-run); `makemigrations --check` and `manage.py check` clean.
- **Stop gate:** Stopped after Phase 0a per `upgrades.md` §5.5 for owner review before starting Phase 0b UX mock.

### 2026-12-12 — Completed Phase 0b (Subject Switcher UX) on `french-upgrade`
- **Implemented:** `resolve_subject()` in `quiz/labels.py`, `french_enabled`/`subject` in `context_processors.py`, subject-filtered `skill_summaries()` in `progress.py`, sticky `Maths | Français` switcher preserving `grade_filter` across Home, Practice drawer, Progress, Parent Dashboard, Assignment Picker, and Sidebar Search (all hidden when `SOFYANA_FRENCH=off`).
- **Tests:** 30/30 passed (`test_french_phase0a`, `test_french_phase0b`, `test_home_catalog`, `test_language`, `test_no_third_party`).
- **Next step:** Phase 0c — QA Studio subject support & §5.7 AI certification.

### 2026-12-12 — Completed Phase 0c (QA Studio Subject Support & §5.7 AI Certification) on `french-upgrade`
- **Implemented:** `qastudio/migrations/0004_ai_certification.py` (`ai_approved*` on `QuestionSample`, `certified_by` on `SkillCertification`), French Tier 2 fields in `qastudio/taxonomy.py`, OQLF & French-subject lint rules in `qastudio/lint.py`, French solver/reviewer/diagnose prompts + strict §5.7 AI certification bar in `qastudio/ai_review.py` & `qastudio/certification.py`, student-report degradation for French samples in `qastudio/services.py`, and `qa_french_cert` list/revoke management command.
- **Tests:** 33/33 passed (`qastudio.test_french_qa`, `qastudio.test_ai`, `qastudio.tests`).
- **Next step:** Phase 1 — PFEQ Grades 3–6 mapping, `select_tokens` widget, multi-order `ordering`, curated Québec French datasets, and ~40 core deterministic skills.

### 2026-12-12 — Completed Phase 1 (41 Core Deterministic French Skills + `select_tokens` Widget) on `french-upgrade`
- **Implemented:** `select_tokens` tap-to-select widget (`practice_question.html`, `answered_card.html`, `views.py`), multi-order `ordering` (`accepted_orders`), 17 French error codes in `ERROR_TYPE_LABELS` + `progress.TIPS`, variant-tagged Québec datasets (`quiz/french/data/`), 4 generator modules (`conjugaison.py`, `accords.py`, `classes.py`, `orthographe.py`) covering 41 Grades 3–6 skills, `0039_seed_french_phase1.py`, and `docs/french/decision_log.md`.
- **Tests:** `quiz.test_french_phase1` passed 4/4 (1,230+ seeded samples lint-clean & answerable, acyclic prereqs, vertical slice end-to-end).
- **Next step:** Phase 2 — Syntaxe, Ponctuation, Vocabulaire, self-hosted Dictation audio, and subject-scoped AI Search.

### 2026-12-12 — Completed Phase 2 (+30 Skills: Syntaxe, Ponctuation, Vocabulaire, Dictée & Subject-Scoped AI Search) on `french-upgrade`
- **Implemented:** 4 new variant-tagged Québec datasets (`syntaxe.json`, `ponctuation.json`, `vocabulaire.json`, `dictee.json`), 4 generator modules (`syntaxe.py`, `ponctuation.py`, `vocabulaire.py`, `dictee.py`) adding 30 Grades 3–6 skills (71 total) via `0040_seed_french_phase2.py`; self-hosted dictation player + `fr-CA` Web Speech fallback + `accommodation` logging in `ProblemInteraction.review`; subject-scoped AI search (`quiz/ai/search.py`, `search.html`, `views.py`) and `--subject fr` in `ai_enrich_skills.py`; case-sensitive NFC `LINT-03` for French punctuation/capitalization skills.
- **Tests:** 17/17 passed (`test_french_phase2`, `test_french_phase1`, `qastudio.test_french_qa`, `test_no_third_party`), 900+ Phase 2 generated samples lint-clean & answerable.
- **Next step:** Phase 3 — Lecture & Littérature (curated Québec French passages, standalone comprehension/literature skills, Missions-style multi-checkpoint reading hub, and `docs/french/` curriculum mapping & coverage report).

### 2026-12-12 — Completed Phase 3 (Lecture & Littérature: 20 Passages, +12 Skills → 83 Total, Multi-Checkpoint Reading Hub & Curriculum Docs) on `french-upgrade`
- **Implemented:** 20 curated Québec French passages (`quiz/french/data/passages.json`, 5 per grade across Grades 3–6), 12 Lecture & Littérature skills (`quiz/french/lecture.py`, `0041_seed_french_phase3.py`, 83 total French skills), Missions-style multi-checkpoint Reading Hub (`/lecture/`, `/lecture/<passage_id>/`, `/lecture/answer/`, `quiz/lecture_views.py`, `lecture_hub.html`, `lecture_passage.html`, French Home banner), `docs/french/curriculum_mapping.csv`, and `docs/french/coverage_report.md`. Fixed `variant.py` `"all"` tag support and removed standalone circular import in `quiz/french/kit.py`.
- **Tests:** 40/40 passed across all French phases (0a–3), QA Studio French tests, and `test_no_third_party`.
- **Full regression verification:** Ran full 713-test Django suite (`manage.py check`, `makemigrations --check --dry-run`, `manage.py test`); updated `quiz/test_language.py` to assert `content_lang='fr'` preserves French labels in EN UI (Decision 2) while keeping strict EN-translation checks on Math. 713/713 green (`test_language`, `test_privacy`, `test_no_third_party` all OK).
- **Ready for review:** All commits are local on branch `french-upgrade` in isolated worktree `C:\Users\minko\Documents\SOFYANA\sofyana-french` (`sofyana-v2` on `clock-wave2` untouched). No push or prod deploy performed. Phase 4 remains parked per Decisions 1, 4, and 8.

### 2026-12-12 — Claude review of the French branch
- Content and code reviewed and hardened on `french-upgrade`: see `upgrades.md` §6.9 (supersedes §6.1–6.6 where they differ). Next: owner looks at the screens, then AI certification of the first skill on Anthropic.

### 2026-12-14 — December 2026 Facebook Campaign, Landing Page Positioning & Beautified Competitions (`marketing-dec2026`)
- **Landing page & parent positioning:** Upgraded `index_landing.html`, `base_landing.html`, `parent_register.html`, and `quiz/views.py:index()` around parent-first Québec PFEQ benefits (snap-a-photo homework search, daily activity journal, 1-click assignments, practice time/strengths/gaps dashboard, smart next-step recommendations, unlimited kids, adaptive unlimited exercises) and the **Free all December 2026 · No credit card · No questions asked** offer; replaced stale `87 skills` counts with dynamic live grade/skill counts; added self-hosted Open Graph & Twitter Card meta tags (`og-sofyana-fr.png`, `og-sofyana-en.png`) for Facebook link previews.
- **Beautified competitions:** Upgraded `competitions.html`, `competition.html`, `competition_card.html`, `competition_boards.html`, and `competition_banner.html` with a festive SVG trophy hero banner, coming-soon podium + 4-step how-it-works showcase, celebratory Top-3 leaderboard podiums, updated parent trust grid (fixed outdated gift-card wording), and rebuilt minified Tailwind v3.4.17 CSS (`tw-app.css`, `tw-landing.css`, `tw-studio.css`).
- **Marketing campaign kit (`docs/marketing/dec2026/`):** Generated 3 Nano Banana illustrations (`raw/`), reproducible Pillow builder (`build_assets.py`), 4 square Facebook visuals (`fb-01`–`fb-04`), 2 animated 6-scene explainer GIFs (`sofyana-explainer-fr.gif`, `sofyana-explainer-en.gif`), interactive FR/EN HTML5 explainer/video deck (`explainer_deck.html` with 16:9 / 1:1 / 9:16 recording modes), and full messaging/group-post playbook (`CAMPAIGN_PLAYBOOK.md`).
- **Tests:** `manage.py check`, `makemigrations --check --dry-run`, and 68/68 tests passed (including new `quiz/test_marketing_pages.py` and `test_no_third_party.py`).
- **Next step:** Schedule a weekend competition in Django Admin before the first Facebook group wave, and refresh Meta's Sharing Debugger on `https://www.sofyana.app/` so Facebook caches the new OG banners.

### 2026-12-14 — Offer extended to Jan. 15, 2027 + launch review (Claude, `marketing-dec2026`)
- Site, OG banners, FB images, GIFs and deck now say "Gratuit jusqu'au 15 janvier 2027 / Free until January 15, 2027". Fixed nginx upload limit (1 MB default → 413 on phone photos). Playbook rewritten for a brand-Page + paid-ads launch (Dec. 18–21): `docs/marketing/dec2026/CAMPAIGN_PLAYBOOK.md` §0 (checklist) and §8 (open owner decisions).
