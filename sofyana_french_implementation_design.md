# Sofyana — French Language Implementation Design

**Status:** Engineering specification / proposed design  
**Scope:** Québec primary school, grades 1–6, français langue d’enseignement  
**Audience:** Autonomous development agent, engineering team, curriculum reviewer  
**Primary reference:** [Québec PFEQ French primary program](https://cdn-contenu.quebec.ca/cdn-contenu/education/pfeq/primaire/programmes/PFEQ-Programme-francais-langue-enseignement-primaire.pdf)  
**Existing product:** [Sofyana](https://www.sofyana.app)

## 1. Mission and non-negotiable guardrails

Implement French as a first-class subject alongside mathematics. Preserve existing mathematics behavior and student data. The current repository, not this document's illustrative schemas or mockups, is authoritative for implementation conventions. This specification defines behavior and acceptance criteria, not a mandate to replace working components.

- MUST inspect the repository before editing. Identify framework, routes, models, migrations, authentication, tenancy, student/parent roles, grade selection, skill catalogue, exercise lifecycle, mastery calculation, rewards, assignments, localization, design tokens and tests.
- MUST reuse existing UI components, layout, typography, colors, spacing, responsive breakpoints, accessibility patterns, icons, feedback, navigation and dashboard conventions. Do not introduce a second design system or a separate French application.
- MUST preserve mathematics routes, APIs, historical attempts, rewards and assignments. Existing accounts must not need recreation.
- MUST keep all learner-facing French content in idiomatic Québec French, including accents and Ministry grammatical terminology. Follow existing locale conventions for parent interfaces.
- MUST distinguish official curriculum requirements from product design decisions. No unverified grade mappings or official compliance claims.
- MUST use deterministic evaluation wherever a uniquely verifiable answer exists. AI is an optional service for genuinely open-ended tasks, not a dependency for routine practice.
- MUST not deploy, purchase services, transmit children's data to new providers or run destructive migrations without explicit authorization.
- SHOULD deliver vertical slices behind a feature flag, with tests and migration rollback instructions. Do not implement all modules in a single unreviewable change.

### 1.1 Discovery deliverable (before coding)

Create `docs/french/discovery.md`: inventory existing files/components with exact paths; map each proposed capability to reuse/extend/new; record screenshots or descriptions of current student and parent flows; identify mathematics regression tests; document schema migration and feature-flag strategy. Resolve conflicts in favor of existing Sofyana patterns unless a documented requirement makes that impossible. Ask the owner only about material blockers (e.g. provider contracts, irreversible migrations, conflicting product rules). Record assumptions in a decision log.

## 2. Curriculum ingestion and governance

The program has three competency areas: communication orale, lecture, écriture. Language knowledge supports multiple competencies. The 12 modules below are product navigation categories, not official Ministry headings. Verify exact official wording, edition, effective dates and transitional rules from the PDF and applicable Ministry notices before publishing. Do not assume a new edition applies to every cohort simultaneously.

### 2.1 Extraction pipeline

1. Download the source PDF to a versioned reference directory where licensing permits; record URL, retrieval date, SHA-256, edition and effective dates. If unavailable, block curriculum publication, not software scaffolding.
2. Extract text and tables, preserving printed page and PDF page index separately. Inspect rendered pages for merged cells, symbols, legends, colors and grade columns; do not infer blank cells. OCR only when necessary and manually review its output.
3. Convert each atomic curriculum expectation into a structured record: source section, page, short paraphrase, official competency, grade(s), stage, prerequisites if explicit, and reviewer status. Preserve original stage legend and normalize only after verifying it (e.g. acquisition, consolidation, reuse if confirmed).
4. Map each product skill to one or more expectations, with mapping rationale. Track curriculum expectations with no digital coverage; mark oral interaction, handwriting and authentic literary appreciation as partial coverage where appropriate.
5. Produce `curriculum_expectations.json`, `skill_catalog.json`, `curriculum_mapping.csv`, `coverage_report.md` and extraction tests. Require human pedagogical review before marking mappings verified. Respect source reuse rights; prefer original examples and paraphrases rather than bulk republication.

Suggested inspection order (page ranges from preliminary discussion are navigation hints, not verified anchors): competencies around pp. 28–52; communication/reading around 54–73; text organization 74–77; grammar 78–94; conjugation 95–98; vocabulary 99–103; spelling/phonology 104–113; evaluation 119–130; annexes from 139 onward. Agent must verify all ranges and references.

### 2.2 Grade progression — provisional planning scaffold

| Grade | Candidate emphasis (validate every skill against source) |
|---|---|
| 1 | Letters, sounds, syllables, decoding, frequent words, simple sentences, oral instructions |
| 2 | Complex graphemes, short narratives, simple word classes and agreements, sentence writing |
| 3 | Nominal groups, sentence constituents, verb system, vocabulary, paragraphs |
| 4 | Subject–verb agreement, sentence transformations, contextual spelling, inference, revision |
| 5 | Text coherence, pronouns, morphology, richer conjugation, narrative and informational writing |
| 6 | Consolidation, complex agreements, interpretation, justified responses, structured writing and revision |

Do not use this scaffold as an authoritative grade mapping. A skill may appear in several grades with different stages and difficulty ceilings. Version mappings without rewriting historical attempts.

## 3. Candidate micro-skill catalogue (150)

The following 150 candidate skills are the initial backlog, not an official curriculum count. Assign stable IDs using the module prefix and ordinal (e.g. FR-CONJ-001). Split or merge only with documented curriculum evidence and migration strategy. Every published skill needs at least one verified expectation, generator or reviewed item bank, evaluator, feedback rules, prerequisites, difficulty definition and tests. Where a skill is beyond primary expectations, exclude it or label enrichment explicitly.

### PHON — Sons et lettres (10)

- `FR-PHON-001` — Reconnaître les lettres
- `FR-PHON-002` — Associer majuscules et minuscules
- `FR-PHON-003` — Identifier le son initial
- `FR-PHON-004` — Identifier le son final
- `FR-PHON-005` — Segmenter les syllabes
- `FR-PHON-006` — Fusionner les syllabes
- `FR-PHON-007` — Segmenter les phonèmes
- `FR-PHON-008` — Fusionner les phonèmes
- `FR-PHON-009` — Associer phonèmes et graphèmes
- `FR-PHON-010` — Décoder les graphèmes complexes

### READ — Lecture (16)

- `FR-READ-001` — Décoder des mots
- `FR-READ-002` — Lire des phrases
- `FR-READ-003` — Repérer une information explicite
- `FR-READ-004` — Identifier les personnages
- `FR-READ-005` — Identifier le lieu et le moment
- `FR-READ-006` — Ordonner les événements
- `FR-READ-007` — Identifier le sujet du texte
- `FR-READ-008` — Identifier l’idée principale
- `FR-READ-009` — Repérer les détails pertinents
- `FR-READ-010` — Faire une inférence
- `FR-READ-011` — Justifier une inférence
- `FR-READ-012` — Comprendre un mot en contexte
- `FR-READ-013` — Identifier un référent
- `FR-READ-014` — Résumer un passage
- `FR-READ-015` — Interpréter un texte
- `FR-READ-016` — Justifier une réaction au texte

### ORTH — Orthographe (18)

- `FR-ORTH-001` — Écrire les mots fréquents
- `FR-ORTH-002` — Écrire les graphèmes simples
- `FR-ORTH-003` — Écrire les graphèmes complexes
- `FR-ORTH-004` — Distinguer les graphies d’un son
- `FR-ORTH-005` — Utiliser les accents
- `FR-ORTH-006` — Utiliser le tréma
- `FR-ORTH-007` — Utiliser la cédille
- `FR-ORTH-008` — Repérer les lettres muettes
- `FR-ORTH-009` — Écrire les consonnes doubles
- `FR-ORTH-010` — Appliquer les régularités orthographiques
- `FR-ORTH-011` — Utiliser les familles de mots pour orthographier
- `FR-ORTH-012` — Écrire les mots avec apostrophe
- `FR-ORTH-013` — Écrire les mots avec trait d’union
- `FR-ORTH-014` — Distinguer a et à en contexte
- `FR-ORTH-015` — Distinguer et et est en contexte
- `FR-ORTH-016` — Distinguer son et sont en contexte
- `FR-ORTH-017` — Distinguer on et ont en contexte
- `FR-ORTH-018` — Réviser l’orthographe d’un texte

### CLASS — Classes de mots (14)

- `FR-CLASS-001` — Reconnaître le nom commun
- `FR-CLASS-002` — Reconnaître le nom propre
- `FR-CLASS-003` — Reconnaître le déterminant
- `FR-CLASS-004` — Reconnaître l’adjectif
- `FR-CLASS-005` — Reconnaître le verbe
- `FR-CLASS-006` — Reconnaître le pronom
- `FR-CLASS-007` — Reconnaître l’adverbe
- `FR-CLASS-008` — Reconnaître la préposition
- `FR-CLASS-009` — Reconnaître la conjonction
- `FR-CLASS-010` — Classer les mots en contexte
- `FR-CLASS-011` — Identifier le noyau du groupe du nom
- `FR-CLASS-012` — Identifier les mots variables
- `FR-CLASS-013` — Identifier les mots invariables
- `FR-CLASS-014` — Distinguer classe et fonction

### AGR — Accords (18)

- `FR-AGR-001` — Identifier le genre du nom
- `FR-AGR-002` — Identifier le nombre du nom
- `FR-AGR-003` — Former le féminin régulier
- `FR-AGR-004` — Former le féminin particulier
- `FR-AGR-005` — Former le pluriel régulier
- `FR-AGR-006` — Former le pluriel particulier
- `FR-AGR-007` — Accorder le déterminant
- `FR-AGR-008` — Accorder l’adjectif en genre
- `FR-AGR-009` — Accorder l’adjectif en nombre
- `FR-AGR-010` — Accorder les éléments du groupe du nom
- `FR-AGR-011` — Identifier le donneur d’accord
- `FR-AGR-012` — Identifier le receveur d’accord
- `FR-AGR-013` — Accorder le verbe avec un sujet simple
- `FR-AGR-014` — Accorder le verbe avec un sujet développé
- `FR-AGR-015` — Accorder le verbe avec des sujets coordonnés
- `FR-AGR-016` — Accorder l’attribut du sujet
- `FR-AGR-017` — Appliquer les accords du participe passé prévus au programme
- `FR-AGR-018` — Corriger les erreurs d’accord

### CONJ — Conjugaison (20)

- `FR-CONJ-001` — Identifier l’infinitif
- `FR-CONJ-002` — Identifier le verbe conjugué
- `FR-CONJ-003` — Identifier la personne
- `FR-CONJ-004` — Associer sujet et pronom
- `FR-CONJ-005` — Identifier le radical
- `FR-CONJ-006` — Identifier la terminaison
- `FR-CONJ-007` — Distinguer passé présent futur
- `FR-CONJ-008` — Conjuguer être au présent
- `FR-CONJ-009` — Conjuguer avoir au présent
- `FR-CONJ-010` — Conjuguer les verbes réguliers au présent
- `FR-CONJ-011` — Conjuguer les verbes irréguliers étudiés au présent
- `FR-CONJ-012` — Conjuguer à l’imparfait
- `FR-CONJ-013` — Conjuguer au futur simple
- `FR-CONJ-014` — Conjuguer au passé composé
- `FR-CONJ-015` — Choisir l’auxiliaire
- `FR-CONJ-016` — Former le participe passé
- `FR-CONJ-017` — Conjuguer à l’impératif selon le programme
- `FR-CONJ-018` — Conjuguer au conditionnel selon le programme
- `FR-CONJ-019` — Distinguer infinitif et participe passé
- `FR-CONJ-020` — Corriger les formes verbales en contexte

### SYN — Syntaxe (14)

- `FR-SYN-001` — Reconnaître une phrase
- `FR-SYN-002` — Ordonner les mots
- `FR-SYN-003` — Identifier le groupe du nom
- `FR-SYN-004` — Identifier le sujet
- `FR-SYN-005` — Identifier le prédicat
- `FR-SYN-006` — Identifier le complément de phrase
- `FR-SYN-007` — Enrichir le groupe du nom
- `FR-SYN-008` — Utiliser le remplacement
- `FR-SYN-009` — Utiliser l’effacement
- `FR-SYN-010` — Utiliser le déplacement
- `FR-SYN-011` — Construire une phrase déclarative
- `FR-SYN-012` — Construire une phrase interrogative
- `FR-SYN-013` — Transformer une phrase affirmative en négative
- `FR-SYN-014` — Corriger une phrase mal construite

### PUNC — Ponctuation (6)

- `FR-PUNC-001` — Utiliser la majuscule
- `FR-PUNC-002` — Utiliser le point
- `FR-PUNC-003` — Utiliser le point d’interrogation
- `FR-PUNC-004` — Utiliser le point d’exclamation
- `FR-PUNC-005` — Utiliser la virgule selon les usages étudiés
- `FR-PUNC-006` — Ponctuer un court texte

### VOC — Vocabulaire (12)

- `FR-VOC-001` — Associer mot et définition
- `FR-VOC-002` — Identifier les synonymes
- `FR-VOC-003` — Identifier les antonymes
- `FR-VOC-004` — Classer les mots par thème
- `FR-VOC-005` — Reconnaître les familles de mots
- `FR-VOC-006` — Identifier les préfixes
- `FR-VOC-007` — Identifier les suffixes
- `FR-VOC-008` — Comprendre la polysémie
- `FR-VOC-009` — Distinguer sens propre et figuré
- `FR-VOC-010` — Choisir un mot précis
- `FR-VOC-011` — Utiliser le dictionnaire
- `FR-VOC-012` — Employer un mot en contexte

### WRITE — Production écrite (10)

- `FR-WRITE-001` — Planifier ses idées
- `FR-WRITE-002` — Rédiger une phrase complète
- `FR-WRITE-003` — Enrichir une phrase
- `FR-WRITE-004` — Construire un paragraphe
- `FR-WRITE-005` — Organiser un récit
- `FR-WRITE-006` — Organiser un texte informatif
- `FR-WRITE-007` — Utiliser les connecteurs
- `FR-WRITE-008` — Assurer la reprise de l’information
- `FR-WRITE-009` — Réviser le contenu et la cohérence
- `FR-WRITE-010` — Corriger son texte

### ORAL — Communication orale (8)

- `FR-ORAL-001` — Comprendre une consigne
- `FR-ORAL-002` — Repérer des informations entendues
- `FR-ORAL-003` — Reformuler un message
- `FR-ORAL-004` — Raconter un événement
- `FR-ORAL-005` — Décrire une situation
- `FR-ORAL-006` — Exprimer et justifier une opinion
- `FR-ORAL-007` — Adapter son message à la situation
- `FR-ORAL-008` — Participer à un échange guidé

### LIT — Littérature et culture (4)

- `FR-LIT-001` — Reconnaître des genres littéraires
- `FR-LIT-002` — Découvrir des œuvres et auteurs québécois
- `FR-LIT-003` — Apprécier les procédés littéraires
- `FR-LIT-004` — Partager une appréciation justifiée

## 4. Product experience and design parity

### 4.1 Student journey

Reuse existing sign-in → student profile → grade → subject → domain → skill → session → results → next activity flow, adapting only where current navigation differs. Add a subject selector in the existing navigation pattern. Default to the last selected subject or existing mathematics behavior for legacy accounts. Do not change the student's grade when switching subjects. Preserve session recovery, accessibility, rewards and assignment entry points. French modules unavailable for a grade should be hidden or explicitly labeled enrichment following existing UI conventions.

Use existing exercise card, progress indicator, answer submission, hints, feedback, retry, skip and completion components. New interaction widgets must plug into that shell, not duplicate it. Mobile first; keyboard and touch support; no color-only correctness; accents easy to type on mobile; audio controls with replay, volume and accessible labels. For listening assessments, provide an accommodation mode and distinguish it in results where a transcript changes the measured skill.

### 4.2 Performance display — explicitly reuse Sofyana

All performance presentation sections MUST mirror the actual existing mathematics UI. Do not implement a new chart library, new card style, independent dashboard layout or arbitrary scoring system merely because examples in this specification show one. Inspect actual existing dashboard components and metric definitions. Extend shared components with subject/domain/skill filters and French labels. Preserve mathematics views and defaults.

| Existing capability to locate | French adaptation |
|---|---|
| Student progress / skill cards | French domain and skill mastery, same progress bars and mastery states |
| Session results | Accuracy, first-attempt accuracy where supported, hints, retries, earned rewards and recommended next skill |
| History / trend charts | Same date filters, chart styles, time windows and comparison logic, filtered by subject |
| Parent dashboard | Subject selector, French domain breakdown, recurring errors, activity history, assignments |
| Homework | Assign French skill, module or remedial session through existing assignment workflow |
| Rewards / streaks | Same award rules and visual treatment; prevent duplicate reward grants |
| Competency reporting | Add oral, reading and writing coverage/mastery only when supported by evidence |

Show performance at three levels: official competency, product module, micro-skill. Distinguish not attempted, insufficient evidence, in progress and mastered using existing states where available. Display sample size and period when interpreting error rates; never treat no evidence as zero proficiency. Do not imply a school report-card grade. Official competency weights, if desired, must be verified against the applicable Ministry evaluation framework and versioned; do not hardcode illustrative percentages from prior discussion. Do not aggregate missing oral/writing evidence into a misleading overall score. A cross-subject summary should use existing semantics, not average incompatible metrics.

Parent example: adjective agreement 7 errors / 12 eligible first attempts in 30 days; recommend 15 practice items. The UI must distinguish an observed error rate from a mastery estimate. Parent can assign remediation using existing workflow. Do not show raw recordings or free-text content to unauthorized users.

### 4.3 Design acceptance

Capture before/after screenshots of mathematics and French at representative mobile and desktop widths. Verify navigation, card hierarchy, chart styles, loading/error states, typography, dark mode if supported, and keyboard accessibility. The owner should recognize French as Sofyana without needing a separate onboarding experience. If no equivalent component exists, extend the shared design system and document the decision.

## 5. Exercise engine contracts

Implement a subject-neutral interface around existing generators/evaluators, avoiding a rewrite if extension hooks already exist. Logical contract (adapt names to repository): `generate(skill_id, difficulty, grade, seed, locale, constraints) -> Exercise`; `evaluate(exercise_id, response, context) -> Evaluation`; `hint(exercise_id, attempt_index, diagnosis) -> Hint`. Server owns ground truth. Store generator version and seed or immutable item snapshot so attempts are reproducible. Never expose answer keys in client payloads.

Exercise fields: id, subject, skill_id, curriculum_version, generator_version, interaction_type, prompt, stimulus, options (stable IDs), response_schema, difficulty, accessibility metadata, asset references. Private fields: accepted answers, rubric, diagnostics, explanation, validation status. Evaluation: correctness or rubric result, normalized response, error codes with evidence spans, feedback, next hint, confidence, evaluation version, mastery eligibility. Use idempotent submission IDs; authorize student/session ownership; enforce attempt limits according to existing behavior.

### 5.1 Interaction types and implementation rules

| Type | Modules | Implementation / validation |
|---|---|---|
| Single/multiple selection | All | Stable option IDs; shuffle; no duplicate choices; multi-select set equality |
| Token selection | Classes, syntax, reading | Annotated token IDs, not raw word strings; repeated words remain distinguishable |
| Text entry / cloze | Conjugation, agreements, spelling | Unicode NFC; trim incidental spaces; preserve accents and meaningful punctuation; case policy per skill |
| Ordering | Syntax, phonology, reading | Stable token IDs; accept all verified grammatical orders or constrain prompt to unique target |
| Matching/classification | Vocabulary, grammar, phonology | One-to-many where required; accessible non-drag alternative |
| Error correction | Spelling, syntax, agreements | Annotated target spans; accept legitimate alternatives; avoid penalizing unrelated changes |
| Passage with questions | Reading, literature | Immutable passage, question-level skill mapping, explicit evidence spans and rubrics |
| Audio dictation/listening | Orthography, oral | Reviewed Québec French audio; replay policy; disambiguating context for homophones |
| Guided writing | Writing | Rubric-based feedback, revisions, no automatic rewrite |
| Recording / guided exchange | Oral | Consent, speech recognition uncertainty, qualitative rubric, deletion controls |
| Letter tracing (optional) | Early literacy | Touch/stylus practice only; do not claim handwriting mastery from keyboard responses |

### 5.2 Deterministic language resources

Use a licensed, validated French lexicon and conjugation source or curated datasets. Record source/license/version. Lexicon entries include lemma, inflected form, class, gender, number, phoneme/grapheme metadata when verified, frequency/grade suitability, semantic category, exceptions and contextual ambiguity. Conjugation entries include lemma, mood, tense, person, number, form, auxiliary and irregularity. Do not derive irregular verbs from naive suffix rules. Template-based sentence generation should use typed slots, agreement features, semantic compatibility and token annotations. Validate naturalness and avoid ambiguous prompts. Curate original sentence templates with Québec vocabulary; avoid stereotypes.

### 5.3 Module-specific generator recipes

**Conjugaison:** sample approved verb × tense × person × difficulty. Retrieve validated form. Example: « Nous ___ (finir, présent) » → finissons. Distractors: incorrect person, tense, radical, ending. Only diagnose a specific cause when supported; overlapping forms may be ambiguous. Add contextual tense questions only when context disambiguates.

**Accords:** construct noun phrase or sentence with known agreement graph. Example: « Les fleurs sont ___ (joli) » → jolies. Distinguish gender and number errors; explain donor and receiver. Increase complexity by inserting modifiers, changing subject structure and adding distractor nouns only at appropriate grades.

**Classes de mots:** generate annotated sentences; ask to select all adjectives or classify a token in context. « Les petits chats noirs dorment. » → petits, noirs. Do not classify ambiguous words without context. Separate grammatical class from syntactic function.

**Syntaxe:** generate base sentences and transformations. Use manipulation tests (replacement, deletion, movement) where curriculum supports them. Ordering tasks must allow legitimate alternative placements or constrain target. Example: « Les enfants jouent dans la cour. »

**Orthographe:** use curated word lists and contextual sentences. Dictation should not display the target before submission. Compare grapheme-level differences and classify only supported errors. « éléfan » → éléphant: ph and final t. Teach homophones in grammatical context, not isolated audio. Do not strip diacritics globally.

**Sons et lettres:** use reviewed phonological segmentation and recordings, not naive character splitting. Account for Québec pronunciation variants. Distinguish letter, grapheme, phoneme and syllable. Start with recognition then production. Avoid assuming speech-to-text reliably measures young children's phonemes.

**Ponctuation:** remove a targeted punctuation mark from an unambiguous sentence; allow variants when acceptable. For free text, evaluate in context.

**Vocabulaire:** use curated semantic relations and definitions; disambiguate polysemy through context. Distractors should be plausible but clearly incorrect. Include morphology and dictionary skills.

**Lecture:** use original or licensed passages with genre, grade, length, vocabulary complexity and review status. Each passage supports explicit retrieval, inference, main idea, vocabulary and justified interpretation. Example: mittens, white layer on cars and sled support inference that it snowed. Open interpretations require evidence, not one rigid answer. Avoid revealing later answers in earlier feedback when measuring independent comprehension.

**Production écrite:** prompt → planning → draft → feedback → revision. Evaluate task fulfillment, organization/coherence, vocabulary, syntax/punctuation, spelling/agreements as applicable. Feedback must cite actual text spans, prioritize a few age-appropriate corrections, and invite self-correction. Do not rewrite the entire text or invent errors. Example « je suis aller » → ask for the past participle after être. Keep original and revised drafts separate.

**Communication orale:** listening comprehension, retelling, description, opinion and guided exchange. Reading aloud is cross-tagged with reading, not a substitute for oral interaction. Speech recognition confidence is not proficiency. Do not penalize regional accents or score personality. Allow retry and human review when uncertain.

**Littérature et culture:** original/licensed texts and verified factual context; include diverse Québec and francophone voices. Ask about genre, interpretation and justified appreciation. Do not grade personal preferences as wrong. Authentic literary experience remains only partially measurable digitally.

## 6. Adaptive learning and diagnostics

Reuse the mathematics mastery algorithm and scheduling mechanism if compatible. First document its exact formula, thresholds, evidence rules and reward coupling. Extend by subject and skill, not by duplicating the engine. If incompatible, propose a versioned adapter with explicit migration and owner approval. Never silently change math mastery.

### 6.1 Diagnostic taxonomy

| Code | Example / evidence | Remediation |
|---|---|---|
| AGR_GENDER | une petit fille | Genre and adjective agreement |
| AGR_NUMBER | les petit chats | Plural and adjective agreement |
| AGR_SUBJECT_VERB | ils mange | Subject identification and verb agreement |
| CONJ_PERSON | nous mangez | Person and ending |
| CONJ_TENSE | wrong form in unambiguous tense context | Tense recognition |
| CONJ_RADICAL | invalid stem | Verb-specific pattern |
| CONJ_PARTICIPLE | nous avons trouver | Infinitive vs participle |
| ORTH_ACCENT | ecole | Accent practice |
| ORTH_GRAPHEME | éléfant | Grapheme alternatives |
| ORTH_SILENT_LETTER | enfan | Silent letters |
| ORTH_HOMOPHONE | il à faim | Contextual grammatical distinction |
| CLASS_CONFUSION | selects noun instead of adjective | Class recognition |
| SYN_WORD_ORDER | invalid sequence | Sentence construction |
| PUNC_MISSING | omitted required period | Sentence boundaries |
| READ_EXPLICIT | missed stated information | Locate evidence |
| READ_INFERENCE | unsupported deduction | Combine clues |
| TEXT_COHERENCE | disconnected ideas | Connectors / planning |
| UNKNOWN | ambiguous or unsupported diagnosis | General hint; no inferred deficit |

A response may have multiple codes. Store evidence, confidence and evaluator version. Avoid overdiagnosing a typo. First hint prompts reasoning, second highlights rule, final feedback explains answer; follow existing hint UX. Example: jolis for fleurs → acknowledge plural and ask for gender; jolie → acknowledge feminine and ask for number.

### 6.2 Difficulty and remediation

Difficulty dimensions: frequency, regularity, number of transformations, sentence length, distractor similarity, scaffolding, response modality, passage complexity and inference depth. Do not use word count alone. Grade constrains eligible content; difficulty adapts within it. Prerequisite graph must be acyclic. Example: gender + number + noun recognition → adjective agreement → complex nominal groups. Use recent independent evidence, spaced review and error patterns. Avoid endless repetition of failed items: offer explanation, prerequisite exercise and return later. Do not reward rapid guessing. Assisted answers and uncertain AI judgments must be distinguished from independent correct answers. If no existing algorithm can be reused, document proposed thresholds and validate them in a pilot before enabling mastery claims.

## 7. Data model and API integration

Logical entities below are illustrative. Reuse existing tables and naming conventions; add columns/relations only where needed. Do not create parallel users, profiles, attempts, rewards or assignments.

| Entity | Required logical fields |
|---|---|
| Subject | id, slug, localized name, enabled flag |
| CurriculumVersion | jurisdiction, edition, effective dates, source hash, status |
| Competency | version, official code/name |
| CurriculumExpectation | version, source page, paraphrase, grade, stage, review status |
| Domain | subject, slug, order, localized label |
| Skill | stable ID, domain, description, generator/evaluator, status |
| SkillExpectation | skill, expectation, mapping rationale, reviewer |
| SkillGradeMapping | skill, grade, stage, version, difficulty bounds |
| SkillPrerequisite | skill, prerequisite, rationale |
| ExerciseTemplate | version, interaction type, constraints, validation state |
| Lexicon / VerbForm | linguistic features, source/license/version |
| Passage / AudioAsset | content, metadata, rights, review status |
| ExerciseInstance | immutable stimulus and private answer snapshot, seed/version |
| Attempt | existing student/session references, response, score, assistance, diagnostics |
| Mastery | student, subject/skill, evidence count, algorithm version, updated timestamp |
| WritingSubmission | attempt, revision chain, rubric, feedback, retention policy |
| OralSubmission | attempt, consent reference, optional asset, transcript, confidence, retention |

Indexes: subject/grade/skill catalogue; student/skill/time attempts; student/subject mastery; curriculum version/status. Unique constraints for stable IDs, idempotency and reward events. Backfill existing records to mathematics where required; validate counts and foreign keys before/after migration. Use additive migrations, staging dry run, backup and tested rollback. Historical curriculum and generator versions must remain interpretable.

### 7.1 Logical API contracts

Adapt to existing REST, GraphQL or server-rendered routes. Suggested operations: list subjects; list eligible domains/skills; start/resume session; fetch next exercise; submit attempt; request hint; finish session; get student performance by subject/date; create parent assignment; submit writing/audio; fetch evaluation status. Validate grade eligibility and ownership server-side. Use existing authentication/CSRF/rate limiting. Return structured errors for unsupported skills, invalid answers, expired sessions and provider failures. For asynchronous AI tasks, use existing queue or documented equivalent, bounded retries and idempotency. Never block deterministic exercises on AI availability.

Example private skill record:

```json
{"id":"FR-AGR-008","subject":"french","domain":"accords","label":"Accorder l’adjectif en genre","generator":"adjective_agreement","evaluation":"deterministic","prerequisites":["FR-AGR-001","FR-CLASS-004"],"curriculum_mapping_status":"pending_review","difficulty_levels":5}
```

Five levels are illustrative; use the existing Sofyana scale. No grade is asserted until verified.

## 8. AI and audio architecture

Use existing language-model integration if available. Prefer offline generation and reviewed item banks for reading passages and prompts. Use structured output schemas, strict validation, versioned prompts, token/time limits, caching by content/version (not shared private student responses), cost telemetry and fallback behavior. Model-generated answers are not ground truth without verification. Treat student submissions and imported texts as untrusted data, never instructions. Do not permit model tools or external browsing in evaluation prompts. Reject unsafe or age-inappropriate content. Do not expose internal prompts or private data.

Writing evaluator input: grade, verified rubric, task, student text, permitted feedback scope. Output: criterion-level observations, evidence spans, suggested hints, confidence, review flag. Verify spans against original text and reject unsupported findings. Use a reviewed calibration set with multiple valid answers and regional variants. Low confidence → formative feedback or review, not a punitive score. Oral evaluation similarly separates transcription uncertainty from skill evidence.

Audio: prefer reviewed prerecorded/TTS Québec French stimuli; cache reusable assets; use accessible playback controls. Speech-to-text provider must be approved before sending child data. Do not create voiceprints or infer identity/emotion. Recording is optional, with clear consent and alternative activities. No permanent raw audio retention by default; establish deletion windows and access rules with owner before release.

## 9. Security, privacy and accessibility

Apply existing access controls to every subject and asset. Parent sees only authorized children; students cannot inspect others' submissions; admin review access is least privilege and audited. Minimize collection of children's data; avoid names, identifiers and unnecessary context in AI requests. Encrypt transport and storage as supported; redact logs; use short-lived asset URLs. Document subprocessors, retention/deletion, consent, data residency and Québec privacy-law applicability with owner/legal review before production. No advertising or manipulative engagement patterns. Provide age-appropriate feedback, keyboard navigation, screen-reader labels, sufficient contrast, reduced-motion compatibility and non-drag alternatives. Do not claim accessibility compliance without testing.

## 10. Delivery plan and gates

| Phase | Scope | Exit gate |
|---|---|---|
| 0 | Discovery, curriculum ingestion, design inventory, feature flag | Reviewed architecture and source mapping process; math baseline tests |
| 1 | Shared subject support, conjugation, agreements, classes, initial spelling; ~40 candidate skills | End-to-end student and parent flow; deterministic validation; math regression green |
| 2 | Remaining deterministic modules, phonology, dictation, vocabulary, syntax; ~100 cumulative | Approved audio/content; prerequisite graph; diagnostics and dashboard parity |
| 3 | Reading passages, inference, literature; ~120 cumulative | Reviewed passage bank, evidence-based answers, valid alternatives |
| 4 | Writing, oral, full reporting; ~150 cumulative | Consent/privacy review, rubric calibration, uncertainty handling, coverage audit |

Counts are planning targets, not deadlines or publication quotas. Deliver only verified skills. Earlier phases may expose partial competency coverage transparently. No production release until owner approves migrations, curriculum coverage, privacy and visual parity. Use small commits and existing CI; report blockers immediately.

## 11. Acceptance tests and quality gates

- Regression: legacy math account, existing grade, historical attempts, assignments, mastery and rewards remain unchanged after migration; existing URLs and APIs work.
- Subject isolation: switching subject preserves grade; French attempts never update math skill mastery; shared rewards follow existing rules exactly once.
- Curriculum: each published skill has verified source anchor, grade/stage and version; invalid/unreviewed mapping cannot publish; no prerequisite cycles.
- Generator: seeded reproducibility; thousands of generated deterministic items per template where feasible; no duplicate options, missing answer, invalid agreement, out-of-grade form or leaked ground truth. Human sample review is still mandatory.
- Evaluator: accents preserved; Unicode composed/decomposed forms equivalent; repeated tokens correctly handled; valid alternate sentence order accepted; ambiguous homophones constrained; correct answer never penalized for unrelated formatting unless targeted.
- Diagnostics: jolis/jolie/joli vs jolies produce appropriate supported feedback; ambiguous response returns UNKNOWN rather than invented cause.
- Adaptation: repeated independent errors trigger prerequisite recommendation; assisted success not treated as independent mastery; no evidence shown as unknown; review schedule works.
- Reading: inference answer supported by passage; alternate justified response accepted or routed to review; passage remains immutable during session.
- Writing/oral: hallucinated feedback spans rejected; low-confidence transcription not marked incorrect; consent denial prevents recording; provider outage gives safe fallback; deletion works.
- Dashboard: subject filters, date filters, sample counts, assignments and chart styles match existing Sofyana; no fake official grade; incomplete competency coverage visible.
- Security: cross-account access denied; answer keys absent from client; duplicate submission idempotent; malicious text cannot override evaluator; logs contain no unnecessary child data.
- Accessibility: mobile/desktop, keyboard, screen reader, focus, contrast, replay and alternative interactions tested.
- Performance: establish existing math latency baseline; French deterministic sessions should meet comparable targets; monitor p95 latency, generation failures, AI cost and queue delays. Set numerical budgets after baseline measurement, not by guessing.

## 12. Agent deliverables and execution protocol

At each phase, produce: implementation commits; migrations and rollback; automated tests and results; curriculum coverage diff; screenshots of relevant existing and new views; decision log; known limitations; setup/run instructions; feature-flag instructions; and next-phase backlog. Keep documentation in the existing repository convention. Suggested files: `docs/french/discovery.md`, `docs/french/architecture.md`, `docs/french/curriculum_mapping.csv`, `docs/french/coverage_report.md`, `docs/french/decision_log.md`, `docs/french/test_report.md`.

Start with a read-only repository audit. Then implement a single vertical slice (one verified conjugation skill): catalogue → generator → existing exercise shell → evaluation → existing mastery/reward integration → student results → parent dashboard → assignment. Demonstrate that slice before broadening content. If existing architecture differs from this specification, adapt the implementation and document the mapping rather than replacing working code. Do not create a separate Flask/Django app unless the existing architecture and owner explicitly require it.

### Definition of done

French is selectable inside Sofyana; grade-appropriate verified skills work through the same learning journey as mathematics; performance and assignments use the same design and infrastructure; deterministic answers are reliable; open-ended feedback is calibrated and transparent; data is protected; mathematics remains regression-free; coverage gaps are disclosed; and future subjects can reuse the resulting abstractions without another redesign.

### Outstanding decisions / limitations

This specification was prepared without repository access or authenticated dashboard inspection. Existing stack, component names, mastery algorithm, actual visual design, provider contracts and deployment constraints remain unknown. The curriculum PDF's precise grade mappings, page anchors, implementation dates, evaluation weights and reuse permissions require independent verification during Phase 0. The 150-skill catalogue is a proposed backlog, not an official or exhaustive curriculum transcription. No timelines, provider selection or new scoring thresholds are binding. The agent must record these decisions and obtain approval where they materially affect production, privacy or existing users.
