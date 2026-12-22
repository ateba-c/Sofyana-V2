# Unit bridges — the rule of three as a key skill (grades 3–6)

Source: the owner's « Unit Bridges » workbook (72 problems, easy 1 step / medium 2 steps / hard 3 steps:
conversions, unit rates, speed, area and volume, money, chains of rates). Children struggle with this category,
so it becomes a **key-skill track** of the Missions (`"track": "rule3"`), with its own card on the Missions hub
(« Compétence clé : la règle de trois »), in French and English.

## The method we teach (the same words in every mission)

1. **Find the unit.** What we are looking for goes on top: a price per cake is « $ par gâteau ».
2. **Write what we know** as a fraction with that unit: [[10 $ // 5 gâteaux]].
3. **Write what we are looking for** the same way: [[? $ // 7 gâteaux]].
4. **Find the missing number**: multiply the two numbers on the diagonal, divide by the third:
   ? = 10 × 7 ÷ 5 = 14 $. Check by « passage à l'unité »: 1 cake costs 10 ÷ 5 = 2 $, 7 cakes cost 14 $.

Variants (each is its own mission, several contexts each):

| Variant | Example | What changes |
|---|---|---|
| A. missing numerator | 5 cakes cost 10 $; 7 cakes? | the base pattern |
| B. missing denominator | 5 cakes cost 10 $; how many cakes for 28 $? | the « ? » is at the bottom: ? = 5 × 28 ÷ 10 |
| C. convert first | 24 $ per hour; works 90 min | a conversion checkpoint (90 min = 1,5 h) before setting up; the units on both sides must match |
| D. chained | price of milk for 24 cakes (mL per cake → L → $) | the result of one rule of three feeds another computation |
| E. is it proportional? | taxi: 4 $ to get in + 2 $ per km | a choice checkpoint: the rule of three does not apply to a fixed fee |
| F. best buy | 3 kg for 7,50 $ or 5 kg for 11 $ | two unit rates compared |

Grade 3 uses whole numbers and the « for 1, then for N » path (a ratio table « 4 gâteaux → 12 $ »), no fractions.
Grade 4 brings the fraction layout, money with cents, min ↔ h (whole and half hours), mL ↔ L, g ↔ kg.
Grade 5 does everything: speeds (km/h), miles (1 mile ≈ 1,6 km given in the text), area and volume costs,
« 1 L of water weighs 1 kg », chains of 3 relations.

## Help for a child who is stuck (engine features added for this track)

From light to strong, all optional per checkpoint:

- `hint`: a question that points the way (« 💡 Un indice »).
- `hint2`: a more precise second hint, may be a sentence (« 💡 Un autre indice »).
- `guide`: step-by-step sub-questions of a **number** checkpoint (« 🪜 Guide-moi pas à pas »). Each sub-step is
  a small number question `{ask, value, answer_type, unit, explain}` with its own key, 2 tries, then its value
  is shown. Then the child answers the checkpoint itself. Using it counts as guided (no « perfect » bonus).
- `method`: the mission's method in a few lines, behind « 📘 La méthode » and repeated in the summary.
- Texts may hold line breaks (`\n`) and stacked fractions `[[top // bottom]]` (asks, options, hints, explains,
  method; not the story). Reports and blind solvers read them flattened (`a / b`).
- Explanations are detailed and multi-line: the setup, the computation with every number, and a sense check.

Sub-steps are vetted like checkpoints: `apps_blind_pack` exports them (before their checkpoint) and
`apps_blind_apply` compares them with their keys; `apps_check` checks their data, units, questions and types.

## Authoring rules (for whoever writes these missions)

Read first: `quiz/applications/README.md` (template fields, slots, missions, times),
the reference `templates/missions_r3_ref.json` (`m4-r3-bakery`) — copy its structure.

- `"kind": "mission"`, `"track": "rule3"`, `grades` = one grade, `level` easy / medium / hard, `skills` from the
  grade's concept slugs (below) plus `applications-g{g}`; each checkpoint's `skill` is one of these.
- 3 to 5 checkpoints. The usual shape: (1) choice « quelle unité ? », (2) choice « ce que l'on sait »,
  (3) choice « ce que l'on cherche » (2 and 3 may merge into one choice of the whole equality), (4) number
  « le nombre manquant » with a `guide`; variants C/D add a conversion or a follow-up number checkpoint.
  Grade 3: the unit choice, then « pour 1 » and « pour N » numbers (or the conversion), no fraction markup.
- Choice options: exactly one right per draw, 3 options, each wrong one with `why_fr`/`why_en` that teaches
  (swapped fraction, mismatched pair, wrong unit). `"shuffle": true`.
- Number checkpoints: `hint` (question), `hint2`, `guide` (2–3 sub-steps), a 3–5 line `explain`, 2–4 `mistakes`
  (classic: wrong diagonal, forgot to divide, forgot to convert, gave the unit rate only, added instead of
  multiplied). A mistake that equals the right answer in some draw is skipped automatically.
- Numbers: every shown number comes from `params` (drawn) — a derived quantity the child must read is fine only
  if its parts are shown. Draw the *shown* numbers, derive the hidden ones in `let`, and `require` nice results
  (whole numbers, cents, `floor(x) == x`). No rounding needed anywhere.
- French: Québec usage (« dépanneur », « 4,50 $ »), agreement with people (`{p1.il}`, `{p1.e}`), espace before
  `?` `:` `!` — inside fractions write `[[ ? $ // …]]` in French; in English `[[$? // …]]`.
- Never a raw `|`, `{`, `}` in text; questions end with one `?`; the story asks no question.
- Run `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe manage.py apps_check` until every template passes.

Concept slugs: grade 3 `multiply-context`, `division-sharing`, `choose-operation`, `repeated-addition`,
`count-groups`, `time-convert`, `money-change`, `unit-by-quantity`, `measure-unit`; grade 4 `g4-times-tables`,
`g4-missing-factor`, `g4-division-remainder`, `g4-grouping-problem`, `g4-time-units`, `g4-arrays`,
`g4-decimal-equivalences`; grade 5 `g5-decimal-mult`, `g5-div-decimal`, `g5-decimal-div`, `g5-decimal-story`,
`g5-times-power-of-ten`, `g5-capacity-convert`, `g5-mass-convert`, `g5-area-units`, `g5-volume`,
`g5-elapsed-time`, `g5-expression-for-story`.

## Files

`templates/missions_r3_ref.json` (reference), `missions_r3_g3.json`, `missions_r3_g4.json`,
`missions_r3_g5_rates.json`, `missions_r3_g5_chains.json`, `missions_r3_g6.json` (percent, scale, recipe
fractions, inverse-proportion trap). QA samples on `missions-g3` … `missions-g5`
(migration 0040 adds grades 3 and 5). Live after 3 clean blind-solved samples, like every mission.

## Status (2026-12-22)

59 missions live (grade 3: 10, grade 4: 13, grade 5: 24, grade 6: 12) after independent blind solves in French
and English: every one of the ~3 500 answers matched its key; the rounds fixed wording, ambiguous distractors
(flipped fractions, inverse rates), helpers that repeated a step, wrong helper units and realism.
Lessons for authors are kept in the rules above. Payload rule: new fields appear only when a mission uses them
(a QA sample's fingerprint is the hash of its whole payload).
