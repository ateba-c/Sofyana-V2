# Applications — real-life word problems

Students practise « Problèmes mélangés » per grade (`applications-g3` … `applications-g6`): short
everyday stories drawn from **every certified template of the grade**, so the child has to recognise
the operation instead of applying the one the page is about.

## How a story is built

A template (`templates/*.json`) is the *model* of a problem, not its text:

| Field | What it is |
|---|---|
| `id` | 3–20 chars, `a-z0-9-` (stored on each attempt as `ProblemInteraction.item`) |
| `schema` | the problem structure, from `engine.SCHEMAS` (compare, equal-groups, division-remainder, …) |
| `grades`, `level` | where it is served; the first grade is its *home* (where its QA samples live) |
| `skills` | the skills the story applies (for tracking) |
| `people`, `pick` | random first names; word sets in both languages (`{"fr": {...}, "en": {...}}`) |
| `params` | the numbers drawn: `[lo, hi]`, `{"int": [lo, hi], "step": 5}`, `{"money": [lo, hi], "step": 0.25}`, `{"from": [..]}` |
| `let` | named results, in order: `"left": "tot - given"` (exact fractions; `ceil floor min max gcd lcm abs round`) |
| `require` | conditions every draw must meet (realism, no awkward cases) |
| `answer` | `value` (a name or expression), `type` (integer / decimal / money / fraction), `unit` |
| `story`, `question` | FR + EN text with slots |
| `hints` | written **as questions**; each may have `"when": "expr"` |
| `steps` | the worked solution; the last step shows the answer; `"when"` allowed |
| `mistakes` | classic wrong answers as expressions, with the feedback the child reads |
| `unused` | numbers shown on purpose but not needed (extra information, hard level only) |

Slots: `{a}` number (bold in story/question) · `{a:$}` money · `{a:frac}` `{a:mixed}` `{a:d1}` ·
`{a#item}` number + agreed noun · `{a|carte|cartes}` / `{answer|item}` agreed word ·
`{item.field}` word set field · `{p1}` name, `{p1.il}` `{p1.Il}` `{p1.e}` `{p1.le}` / `{p1.he}` `{p1.He}` `{p1.him}` `{p1.his}`.
French « de / que » before a name starting with a vowel is elided automatically (« qu’Emma »).

Because the answer, the steps, the hints and the mistake feedback all come from the same numbers,
they cannot disagree. A typed answer equal to a listed mistake gets that mistake's explanation.

## Vetting pipeline (nothing reaches a child before step 3 passes)

1. **Automatic checks** — `python manage.py apps_check [ids] --show 2 --lang both`
   Static rules: every number the answer needs is shown, every number shown is used (or declared
   `unused`), FR and EN show the same numbers, one question ending in « ? », a unit, hints as
   questions, last step reaches the answer, mistakes listed. Then 300 draws: answer type
   (whole when counting, 2 decimals for money), no negatives, enough variety, QA linter clean.
2. **Samples** — `services.ingest_templates(skill, per_template=3)` (or the Studio's ingest button
   on an Applications skill) creates samples pinned to their template.
3. **Blind solve** — `python manage.py apps_blind_pack OUT.json` exports only what the child sees,
   French and English separately. Solvers (AI reviewers, one per language, no access to the key)
   return `{id, answer, unit, confident, ambiguous, note, issues}`;
   `python manage.py apps_blind_apply RESULTS.json --model NAME` stores the comparison on each
   sample (an AI review, advisory) and prints a per-template summary. Fix, `qa_refresh`, repeat.
4. **Going live** — a template is **live** when `APPLICATIONS_TEMPLATE_THRESHOLD` (default 3) of its
   samples pass and none is blocked. A sample passes when a human approved it in `/qa/`, or
   (`APPLICATIONS_AI_APPROVAL`, on by default) when its latest blind solve at the current text is
   clean. A sample is blocked when a human rejected or flagged it, or its blind solve is "major"
   (disagrees with the key or calls the text ambiguous). Human review in `/qa/` stays available:
   each story sample shows its template, live status, blind solve and the feedback for every
   known mistake, and **rejecting one sample takes its template offline at once**.
   The grade's card appears for students once one template is live.
5. **After launch** — every attempt records the template (`ProblemInteraction.item`) and the
   mistake (`error_type`): a template whose error rate or one wrong value stands out goes back to
   review (reject one of its samples to take it offline at once).

Changing a template's text or numbers changes its samples (the Studio marks them regenerated):
they need a new blind solve and a new approval before the template is live again.

## Missions (multi-step problems with checkpoints)

A template with `"kind": "mission"` is a **Mission** (spec: `docs/problem-solver/UPGRADE.md`): one `goal`, a
`story` without a question, and 3–5 `checkpoints` shown per draw (a checkpoint may carry `"when"` to pick a
branch). Checkpoint types: `number` (`value`, `answer_type`, `unit`, `mistakes`), `choice` (`options` whose
`correct` is an expression, exactly one true per draw), `enough` (facts `a` / `b`, `answer` a | b | both | none).
Every checkpoint has a `skill` (the concept it exercises), a `hint` (a question) and an `explain` (worked step).
`skills` lists the concept pages the mission is offered on. `facts` declares known rules the text may leave
implicit (`engine.FACTS`: `min_per_hour`, `cm_per_m`, …); `looking_for` feeds guided mode.

Checks (`apps_check`): each checkpoint is solvable from the story, the asks so far, earlier answers and declared
facts; no answer is shown before its step; every number shown is used or declared `unused`; 3–5 checkpoints
per draw; exactly one right option; QA linter per checkpoint. QA samples live on `missions-g4` / `missions-g6`;
`apps_blind_pack` exports every checkpoint and solvers answer them all (`"answers": [...]`); one wrong step
blocks the template. Children open missions from the 🧭 pill on a concept page or the Missions hub
(`quiz/mission_views.py`).

### Times of day and durations

A time of day is a number of **minutes after midnight**; a duration is a number of minutes. So `require`,
`let` and mistakes use ordinary arithmetic (`leave + ride`, `home - leave`, `floor(t / 60)`, `t % 60`).

- Parameter: `"leave": {"time": ["8:00", "10:30"], "step": 5}` draws a time; a duration parameter is an
  ordinary number with `"kind": "duration"` (`{"from": [45, 60, 90], "kind": "duration"}`).
- Results: name their kind in `"kinds": {"arrive": "clock_time", "away": "duration"}` so slots format
  them; or force a format in a slot: `{x:time}` → « 13 h 45 » / "1:45 p.m.", `{x:dur}` → « 1 h 25 min ».
- Checkpoint answers: `"answer_type": "clock_time"` (accepts 13:45, 13 h 45, 1:45 pm, and a bare 1:45 for
  an afternoon time) or `"duration"` (accepts 85, 85 min, 1 h 25 min, 1:25). No `unit` needed.
- `apps_check` refuses a time outside the same day and a duration that is not a positive whole number of
  minutes. Reference mission: `m4-swim-lesson` (`missions_g4_core.json`).
