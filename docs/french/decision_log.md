# Sofyana — French Subject Decision Log

| Date | Decision | Rationale | Reference |
|---|---|---|---|
| 2026-12-12 | Launch Grades 3–6 first | Matches live Math `SHOW_EARLY_GRADES=0` (Decision D1); avoids Grade 1–2 phonology/handwriting blockers in initial launch. | `upgrades.md` §5.4 #1 |
| 2026-12-12 | French content stays French in EN UI; hints/explanations bilingual | Français langue d'enseignement keeps stimulus/choices in French while EN-UI parents can help via English hints and explanations. | `upgrades.md` §5.4 #2 |
| 2026-12-12 | Always-on French QA gate | French skills never appear to students unless certified (independent of math `QA_GATE_ENABLED`). | `upgrades.md` §5.4 #3 |
| 2026-12-12 | Park Phase 4 (LLM writing & child voice recording/STT) | Preserves Sofyana's zero-PII / Law 25 posture and deterministic reliability for Phases 0–3. | `upgrades.md` §5.4 #4 |
| 2026-12-12 | LLM certifies French skills under §5.7 guard rails | Stored distinctly from human approvals (`ai_approved`, model, prompt version), strict bar, student `🚩` reports degrade skill, one-step revocation (`qa_french_cert`). | `upgrades.md` §5.4 #5, §5.7 |
| 2026-12-12 | French excluded from free daily quota | Encourages adoption without cutting into daily Math quota. | `upgrades.md` §5.4 #6 |
| 2026-12-12 | Simple `SOFYANA_FRENCH=off\|on` kill switch (no beta list) | Keeps gating simple; turns on after owner inspects vertical slice + switcher. | `upgrades.md` §5.4 #7 |
| 2026-12-12 | OQLF Québec French (`FRENCH_VARIANT='qc'`) now; France variant later | Variant-specific typography and lexicon entries isolated behind `FRENCH_VARIANT` (`qc`). | `upgrades.md` §5.4 #8, §5.6 |
| 2026-12-12 | Curated JSON data in `quiz/french/data/` + lightweight `SkillDomain.subject` | Preserves Sofyana's 2-table taxonomy + Git-versioned data architecture instead of 17 parallel tables. | `upgrades.md` §3D, §5 |
| 2026-12-12 | AI certification runs on Anthropic proper only | Owner decision 5 named Anthropic; the general LLM provider is DeepSeek. A dedicated client (`QA_FR_CERT_*`) certifies; any other model's review is advisory. | `upgrades.md` §6.9 |
| 2026-12-12 | Dictée accommodation = slower replay, never the text | Showing the words turns a dictée into copying. | `upgrades.md` §6.9 |
| 2026-12-12 | French offered only once a French skill is live | Flag on + nothing certified must not show an empty « Français » page. | `upgrades.md` §6.9 |
| 2026-12-12 | One frozen seed migration (`0039_seed_french` + JSON) | Migrations must not change when `quiz/french` evolves; a test guards drift. | `upgrades.md` §6.9 |
