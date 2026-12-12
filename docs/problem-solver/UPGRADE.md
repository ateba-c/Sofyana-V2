# Problem Solver — "Missions" upgrade

Status: in build (branch `problem-solver`), grades 4 and 6 first. Owner of content: Claude (authoring + blind
solves), human review optional in the QA Studio.

## 1. What we are building

A **Mission** is one real-life problem with **one goal** reached through **3 to 5 graded checkpoints**:

> *Plan the class trip.* The bus costs 185 $, each ticket 12 $, 24 children go, the school gives 300 $.
> ① Cost of the tickets? → ② Total cost? → ③ Is 300 $ enough? → ④ How much is missing (or left)?

Every checkpoint is answered and checked on its own, with feedback for the classic mistake made **at that
step**. Each checkpoint is tagged with the **concept (skill)** it exercises, so a mission tells a parent not
only "succeeded / failed" but *which concept held and which one broke* — the live verification of a concept.

Missions prepare the child for GMAT/SAT-style reasoning at their level: read a long text, decide what is
asked, keep only the useful information, chain the steps, check that the result makes sense, and judge
whether the information given is *sufficient*.

### Why not a live AI writing problems (decision)
The "AI narrative skinner" of the first draft is replaced by what Sofyana already does well:

* **Scale comes from templates, not from AI at runtime.** A mission is written once as a *model*
  (numbers, rules, texts with slots). The engine draws the numbers, names and objects: one template gives
  thousands of different missions, in French and English.
* **Every text a child sees has been vetted**: automatic checks + blind solves (+ optional human review).
  A runtime LLM would bypass the gate, cost money per problem, add latency and break offline use.
* AI is used **at authoring time**: drafting templates (agents) and solving them blind before they go live.

So "hundreds of scenarios" = hundreds of *templates*, each vetted once, each producing endless variants.

## 2. The template (JSON) — extends `quiz/applications`

Missions live next to the story templates (`quiz/applications/templates/missions_*.json`) and reuse the
whole engine: `params`, `let`, `require`, `pick`, `people`, slot syntax, exact fractions, FR/EN.

```jsonc
{
  "id": "m4-class-trip",            // 3–20 chars, a-z 0-9 -
  "kind": "mission",
  "title": "Class trip: tickets, total, budget",
  "schema": "multi-step",
  "grades": [4], "level": "medium",
  "skills": ["g4-times-tables", "applications-g4"],   // concepts where the mission is offered
  "theme": "trip",
  "people": ["p1"], "pick": {...}, "params": {...}, "let": {...}, "require": [...],
  "facts": ["min_per_hour"],        // known rules the text may leave implicit (see §4)
  "goal":  {"fr": "Organise la sortie de la classe", "en": "Plan the class trip"},
  "story": {"fr": "…{kids}… {price:$} …", "en": "…"},          // no question in the story
  "looking_for": [                  // optional, used by Guided mode
    {"fr": "Combien d’argent il manque ou il reste", "en": "How much money is missing or left", "correct": true},
    {"fr": "Combien d’élèves vont à la sortie", "en": "How many children go on the trip"}
  ],
  "checkpoints": [
    {"id": "tickets", "type": "number", "skill": "g4-times-tables",
     "ask": {"fr": "Combien coûtent les billets ?", "en": "How much do the tickets cost?"},
     "value": "tix", "answer_type": "money",
     "hint": {"fr": "Combien d’élèves ? Combien coûte un billet ?", "en": "…?"},
     "explain": {"fr": "{kids} × {price:$} = {tix:$}", "en": "…"},
     "mistakes": [{"value": "kids + price", "error_type": "added_not_multiplied", "fr": "…", "en": "…"}]},
    {"id": "enough", "type": "choice", "skill": "g4-compare",
     "ask": {"fr": "Les 300 $ suffisent-ils ?", "en": "Is $300 enough?"},
     "options": [{"fr": "Oui", "en": "Yes", "correct": "total <= budget"},
                 {"fr": "Non", "en": "No",  "correct": "total > budget"}],
     "explain": {...}},
    {"id": "info", "type": "enough", "skill": "g4-...",
     "ask": {...}, "a": {...}, "b": {...}, "answer": "both", "explain": {...}},
    ...
  ]
}
```

Checkpoint types (v1):

| type | the child… | graded by |
|---|---|---|
| `number` | types a number (integer, decimal, money, fraction) with its unit | same parser as practice (`check_answer`) + known mistakes |
| `choice` | picks one option (yes/no, which plan is cheaper, is the result reasonable…) | an expression per option, exactly one true per draw |
| `enough` | *Data sufficiency*: fact A alone, B alone, both together, either one, not enough | fixed answer |

The goal is the last checkpoint. Earlier checkpoint values may be used by later ones (Output A → Input B).

## 3. The child's experience

* **Entry points**: a 🧭 *Mission* pill on every concept page that has a live mission (next to the levels),
  and a **Missions** hub (sidebar) listing the concepts of the child's grade + a *mixed mission*.
* **Phone first**: the story stays pinned at the top (folds away), checkpoints below, one active at a time;
  solved ones stay visible with their value (the child builds on them).
* **Two tries per checkpoint.** A wrong answer that matches a classic mistake gets *that* explanation;
  after the second miss the right value and its worked step are shown and the mission **continues** —
  one slip on step 1 must not ruin steps 2–5 — but the step counts as missed.
* **Guided mode** (button *Aide-moi à démarrer*, or offered after a first miss):
  1. *What are we looking for?* (`looking_for`, when the template has it)
  2. *Which numbers do you need?* — the child taps the numbers in the story; the engine knows which ones
     the solution uses and which are extra (computed, nothing to author).
  Guided success earns stars but is marked *guided*: mastery needs an independent success.
* **Result**: per checkpoint ✓ / ✓ 2nd try / shown, stars, the full worked solution, and the concepts
  practised. Parents see the same card in the day review.

## 4. Guardrails (nothing reaches a child before passing them)

Automatic checks (`apps_check`, extended for missions):
* 3–5 checkpoints; each `ask` is one question ending in « ? », FR and EN show the same numbers;
* each checkpoint is **solvable from what the child has seen so far**: the story, the earlier asks, and
  the earlier checkpoint values; a number left out of the text must be a declared **fact** from the fixed
  list (`min_per_hour = 60`, `days_per_week = 7`, `cm_per_m = 100`, …) — this is the "inference" tier,
  checkable instead of free-form;
* every number shown is used by some checkpoint, unless declared `unused` (extra information, hard level);
* no checkpoint's answer is printed before it is asked; every skill tag is a real skill of the grade;
* 300 random draws: answer types (whole when counting, 2 decimals for money), no negatives, exactly one
  correct option per choice, mistakes that don't collide with the answer, QA linter clean in both languages.

Vetting pipeline (unchanged, extended): `ingest` 3 samples per template into the QA skill
`missions-g4` / `missions-g6` → `apps_blind_pack` exports the story and **every checkpoint**, each language
separately, never the key → blind solvers answer every checkpoint → `apps_blind_apply` compares each one →
a template is **live** after 3 clean samples (AI approval) or human approvals, and is **blocked** at once by
a disagreement, an "ambiguous" call, or a human rejection. After launch, per-checkpoint error rates show a
checkpoint that misleads.

## 5. Levels = inference tiers

We keep easy / medium / hard so adaptivity and recommendations work unchanged:

| level | text | checkpoints |
|---|---|---|
| easy | every number stated | 3, straight chain |
| medium | one implicit fact (a declared `fact`) or one comparison/choice | 3–4 |
| hard | extra information (`unused`), a sufficiency or reasonableness check, nested results | 4–5 |

## 6. Recording and progress

* One `ProblemInteraction` per mission (`level="mission"`, `item=template id`, `topic` = the concept page
  it was opened from), `is_correct` = every checkpoint solved (none shown), the full checkpoint log in
  `review` (shown in the day review and to parents).
* **Each checkpoint updates the rating of its own concept** (`skill_ratings`), so a mission feeds every
  concept it touches.
* Parent assignments on the concept count the mission like a question.

## 7. Content plan

Themes that carry the maths of grades 4 and 6: class trip, bake sale / fundraiser, garden plot, sports
tournament, pet care, recipe, room makeover, bike ride, aquarium, birthday party, school library, field day.

* **Grade 4** (first wave ~12): multiplication/division with remainders (buses, boxes, teams), money
  totals and change, elapsed time and schedules (24 h), time units, comparing/ordering, decimals in
  measurement, equivalent fractions in recipes, line-graph reading.
* **Grade 6** (first wave ~12): multi-digit multiplication and estimation, rates and unit price (best buy),
  fractions of a quantity and adding fractions, percentages (discounts, surveys), integers (temperatures),
  volume, schedules, relevant information, "more than / less than" translations.
* Then: every concept of the two grades that makes a real situation gets ≥ 2 missions (easy→hard), then
  grades 3 and 5. Authoring is done by agents writing templates against this spec and iterating on
  `apps_check`; blind solves by separate agents that never see the key.

## 8. Build steps

1. Engine: mission templates (checkpoints, choice/enough, facts, story tokens for guided extraction).
2. Checks: mission static + sample checks; `apps_check` runs them.
3. QA: `missions-g4` / `missions-g6` skills (migration), ingest, blind pack/apply per checkpoint, Studio display.
4. Student: mission page + JSON endpoints (answer, guide, finish), hub, 🧭 pill on concept pages,
   day-review card, recording + per-concept ratings.
5. Content: first wave G4 + G6, checked, ingested, blind-solved, live.
6. Tests; then deploy (ingest + blind solve run against prod's database).
