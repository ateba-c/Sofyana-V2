"""
Record blind-solve results on Applications samples:  python manage.py apps_blind_apply RESULTS.json --model NAME

For each sample, the French and English solves are compared with the key (same comparison as
the Studio's AI pre-review) and stored as an AIReview (model ``blind:NAME``), shown on the
sample in the Studio. Advisory only, like every AI review: it never approves or rejects.
A sample is "major" when a solve disagrees with the key or calls the text ambiguous.

Ends with a per-template summary, the input for fixing a template before human review.
"""
import json
from collections import defaultdict

from django.core.management.base import BaseCommand, CommandError

from qastudio import ai_review
from qastudio.models import CRITERIA_KEYS, AIReview, QuestionSample

from .apps_blind_pack import BLIND_MODEL_PREFIX

def _utf8(out):
    enc = (getattr(getattr(out, '_out', out), 'encoding', '') or '').lower()
    return 'utf' in enc


ORDER = {'match': 0, 'unsure': 1, 'multiple': 2, 'mismatch': 3, 'none': 1}


def compare_mission(payload, res):
    """Every checkpoint against the key; the worst one decides (one wrong step = the mission misleads)."""
    from quiz.answers import check_answer
    from quiz.applications.missions import flat_steps
    cps = flat_steps(payload)          # guide sub-steps are answered (and vetted) like checkpoints
    answers = list(res.get('answers') or []) if isinstance(res, dict) else []
    statuses, shown, bad = [], [], []
    for i, c in enumerate(cps):
        got = answers[i] if i < len(answers) else ''
        if got in ('', None):
            st = 'unsure'
        elif c['type'] == 'number':
            st = 'match' if check_answer(str(got), c.get('correct_answers') or [], c.get('answer_type')) else 'mismatch'
        else:
            try:
                k = int(got) - 1
                st = 'match' if 0 <= k < len(c['choices']) and c['choices'][k]['correct'] else 'mismatch'
            except (TypeError, ValueError):
                st = 'unsure'
        statuses.append(st)
        shown.append(str(got))
        if st != 'match':
            key = c['correct_answers'][0] if c['type'] == 'number' else next(
                (str(j + 1) for j, o in enumerate(c['choices']) if o['correct']), '?')
            bad.append(f"étape {i + 1} ({c.get('id', '')}): « {got} » vs {key}")
    worst = max(statuses or ['unsure'], key=lambda x: ORDER.get(x, 1))
    return {'status': worst, 'ai_answer': ' | '.join(shown)[:200], 'key': ' | '.join(
                c['correct_answers'][0] if c['type'] == 'number' else
                next((str(j + 1) for j, o in enumerate(c['choices']) if o['correct']), '?') for c in cps)[:200],
            'note': ('; '.join(bad) + (' — ' + str(res.get('note') or '') if isinstance(res, dict) and res.get('note') else ''))[:400],
            'confident': bool((res or {}).get('confident', True)), 'ambiguous': bool((res or {}).get('ambiguous'))}


class Command(BaseCommand):
    help = 'Store blind-solve results as AI reviews on Applications samples.'

    def add_arguments(self, parser):
        parser.add_argument('results')
        parser.add_argument('--model', required=True, help='who solved, e.g. claude-opus-5.5')

    def handle(self, results, model, **opts):
        with open(results, encoding='utf-8') as f:
            rows = json.load(f)
        by_sample = defaultdict(dict)
        for r in rows:
            try:
                pk, lang = str(r['id']).split(':')
                by_sample[int(pk)][lang] = r
            except (KeyError, ValueError):
                raise CommandError(f'bad result id: {r!r}')
        per_template = defaultdict(lambda: defaultdict(int))
        notes = defaultdict(list)
        for pk, solves in sorted(by_sample.items()):
            s = QuestionSample.objects.filter(pk=pk).first()
            if s is None:
                self.stderr.write(f'sample {pk} not found')
                continue
            comps = {lang: (compare_mission(s.payload, res) if s.payload.get('q_type') == 'mission'
                            else ai_review.compare(s.payload, res)) for lang, res in solves.items()}
            worst = max(comps.values(), key=lambda c: ORDER.get(c['status'], 1))
            issues = [i for res in solves.values() for i in (res.get('issues') or []) if i]
            ambiguous = any(res.get('ambiguous') for res in solves.values())
            status = worst['status']
            verdict = 'major' if status in ('mismatch', 'multiple') or ambiguous else ('minor' if status == 'unsure' or issues else 'clean')
            lines = [f"{lang.upper()} : « {c['ai_answer']} » ({c['status']})" for lang, c in sorted(comps.items())]
            note = ' · '.join(lines)
            extra = [str(res.get('note') or '') for res in solves.values() if res.get('note')]
            solver = dict(worst, note=(note + (' — ' + ' / '.join(extra) if extra else ''))[:400])
            criteria = {k: {'ok': True, 'reason': ''} for k in CRITERIA_KEYS}
            if status in ('mismatch', 'multiple'):
                criteria['accuracy'] = {'ok': False, 'reason': 'La résolution à l’aveugle ne donne pas le corrigé.'}
            if ambiguous:
                criteria['ambiguity'] = {'ok': False, 'reason': '; '.join(issues)[:400] or 'Lecture ambiguë signalée.'}
            elif issues:
                criteria['clarity'] = {'ok': False, 'reason': '; '.join(issues)[:400]}
            summary = ('Résolue à l’aveugle en français et en anglais : concorde avec le corrigé.' if verdict == 'clean'
                       else 'Résolution à l’aveugle : ' + ('; '.join(issues) if issues else note))[:1000]
            AIReview.objects.create(
                sample=s, fingerprint=s.fingerprint, model=(BLIND_MODEL_PREFIX + model)[:80], verdict=verdict,
                risk=ai_review.risk_of(verdict, criteria, solver, s.lint), criteria=criteria,
                summary=summary, solver=solver)
            tid = s.payload.get('template', '?')
            per_template[tid][verdict] += 1
            if verdict != 'clean':
                notes[tid].append(f'Q-{pk}: {summary}')
        for tid in sorted(per_template):
            c = per_template[tid]
            mark = 'XX' if c['major'] else ('! ' if c['minor'] else 'ok')
            self.stdout.write(f"{mark} {tid:<22} clean {c['clean']}  minor {c['minor']}  major {c['major']}")
            for n in notes[tid]:
                self.stdout.write(f'    {n}'.encode('ascii', 'replace').decode() if not _utf8(self.stdout) else f'    {n}')
