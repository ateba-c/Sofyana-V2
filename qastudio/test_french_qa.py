"""
Tests for Phase 0c — QA Studio French subject support & §5.7 AI certification guard rails.
"""
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings

from qastudio import ai_review, certification, lint, services, taxonomy as qa_tax
from qastudio.models import CRITERIA_KEYS, AIReview, QuestionSample, SkillCertification
from quiz import taxonomy
from quiz.generators import GENERATORS
from quiz.models import Skill, SkillDomain


def _clean_fr_gen(level='medium'):
    return {
        'q_type': 'text_input',
        'content_lang': 'fr',
        'prompt_fr': 'Complète : Nous ___ (finir, présent).',
        'prompt_en': '',
        'correct_answers': ['finissons'],
        'answer_type': 'french_word',
        'hint_fr': 'Les verbes réguliers en -ir prennent -issons avec nous.',
        'hint_en': 'Regular -ir verbs take -issons with nous.',
        'explanation_fr': 'Au présent, le verbe finir avec nous donne : nous finissons.',
        'explanation_en': 'In the present tense, finir with nous is nous finissons.',
    }


class FrenchQALintAndTaxonomyTests(TestCase):
    def setUp(self):
        taxonomy.invalidate()
        self.dom = SkillDomain.objects.create(
            slug='fr-g3-conjugaison-qa', subject='fr',
            name_en='Conjugation (G3)', name_fr='Conjugaison (3e)',
            icon='📖', grade=3, order=990,
        )
        self.skill = Skill.objects.create(
            slug='fr-g3-present-ir-qa', domain=self.dom,
            name_en='Present (-ir)', name_fr='Présent des verbes en -ir',
            curriculum_ref='FR-CONJ-010', answer_type='french_word', is_active=True, order=1,
        )
        taxonomy.invalidate()

    def tearDown(self):
        taxonomy.invalidate()

    def test_qa_taxonomy_classifies_french_skill_not_arithmetic(self):
        key, fr_title, _ = qa_tax.field_of(self.skill)
        self.assertEqual(key, 'conjugaison')
        self.assertEqual(fr_title, 'Conjugaison')

    @override_settings(FRENCH_VARIANT='qc')
    def test_french_lint_respects_oqlf_and_skips_math_rules(self):
        payload = _clean_fr_gen()
        # OQLF: no space before ? is clean in qc; space before : is required
        payload['prompt_fr'] = 'Complète : Quelle forme convient?'
        findings = lint.lint_payload(payload, self.skill.slug)
        errors = [f for f in findings if f['severity'] == 'error']
        self.assertEqual(errors, [], findings)
        self.assertFalse(any(f['rule'] == 'LINT-06' for f in findings), findings)

        # Missing space before colon still warns under OQLF
        bad_colon = dict(payload, prompt_fr='Complète: Nous ___ (finir).')
        findings_colon = lint.lint_payload(bad_colon, self.skill.slug)
        self.assertTrue(any(f['rule'] == 'LINT-06' for f in findings_colon))

        # Intentional grammar error in prompt is allowed when flagged
        err_prompt = dict(payload, prompt_fr='Corrige cette phrase : Je vais à le parc.', intentional_error=True)
        findings_err = lint.lint_payload(err_prompt, self.skill.slug)
        self.assertFalse(any(f['rule'] == 'LINT-10' for f in findings_err), findings_err)

        # A letter's name is not an elision error (« le e »); a real missing elision still is (« le arbre »)
        letter = dict(payload, hint_fr='Écoute le e de la fin : il sonne « è ».')
        self.assertFalse(any(f['rule'] == 'LINT-10' for f in lint.lint_payload(letter, self.skill.slug)))
        pron = dict(payload, hint_fr='Essaie de le remplacer par « avait ».')
        self.assertFalse(any(f['rule'] == 'LINT-10' for f in lint.lint_payload(pron, self.skill.slug)))
        contraction = dict(payload, hint_fr='Pense au bord de le lac.')
        self.assertTrue(any(f['rule'] == 'LINT-10' for f in lint.lint_payload(contraction, self.skill.slug)))
        elision = dict(payload, hint_fr='Regarde le arbre.')
        self.assertTrue(any(f['rule'] == 'LINT-10' for f in lint.lint_payload(elision, self.skill.slug)))

    def test_select_tokens_lint_and_solver_compare(self):
        q = {
            'q_type': 'select_tokens',
            'content_lang': 'fr',
            'prompt_fr': 'Touche tous les adjectifs.',
            'tokens': [
                {'id': 't0', 'text': 'Les'},
                {'id': 't1', 'text': 'petits'},
                {'id': 't2', 'text': 'chats'},
                {'id': 't3', 'text': 'noirs'},
                {'id': 't4', 'text': 'dorment.'},
            ],
            'correct_token_ids': ['t1', 't3'],
            'hint_fr': 'Cherche les mots qui décrivent les chats.',
            'hint_en': 'Find the words that describe the cats.',
            'explanation_fr': '« petits » et « noirs » sont des adjectifs.',
            'explanation_en': '"petits" and "noirs" are adjectives.',
        }
        findings = lint.lint_payload(q, self.skill.slug)
        self.assertEqual([f for f in findings if f['severity'] == 'error'], [], findings)
        self.assertEqual(ai_review.compare(q, {'selected_tokens': ['t3', 't1'], 'confident': True})['status'], 'match')
        self.assertEqual(ai_review.compare(q, {'selected_tokens': ['t1'], 'confident': True})['status'], 'mismatch')


class FrenchAICertificationGuardRailsTests(TestCase):
    def setUp(self):
        taxonomy.invalidate()
        self.dom = SkillDomain.objects.create(
            slug='fr-g4-conj-cert', subject='fr',
            name_en='Conjugation (G4)', name_fr='Conjugaison (4e)',
            icon='📖', grade=4, order=991,
        )
        self.skill = Skill.objects.create(
            slug='fr-g4-cert-test', domain=self.dom,
            name_en='Present (-ir)', name_fr='Présent (-ir)',
            answer_type='french_word', is_active=True, order=1,
        )
        self.cert = certification.cert_for(self.skill)
        self.cert.threshold = 2
        self.cert.save(update_fields=['threshold'])
        self.kid = User.objects.create_user('kid_qa', password='secret')
        taxonomy.invalidate()

    def tearDown(self):
        taxonomy.invalidate()

    def _clean_review(self):
        return {
            'verdict': AIReview.CLEAN,
            'criteria': {k: {'ok': True, 'reason': ''} for k in CRITERIA_KEYS},
            'solver': {'status': 'match', 'ai_answer': 'finissons', 'key': 'finissons', 'confident': True, 'ambiguous': False},
            'summary': 'Conforme au PFEQ.',
            'suggestion': None,
            'error': '',
        }

    def test_ai_certification_strict_bar_revocation_and_student_report_degradation(self):
        s1 = services._store(self.skill, 'easy', 101, _clean_fr_gen('easy'), 'fp-101', None)
        s2 = services._store(self.skill, 'medium', 102, _clean_fr_gen('medium'), 'fp-102', None)

        # 1) Failing solver mismatch must NOT AI-certify
        bad_rev = self._clean_review()
        bad_rev['solver'] = {'status': 'mismatch', 'ai_answer': 'finisons', 'key': 'finissons'}
        ai_review.save_reviews([s1], {s1.pk: bad_rev}, model='anthropic:claude-opus-5-5')
        s1.refresh_from_db()
        self.assertFalse(s1.ai_approved)

        # 2a) A clean review from the general provider (not the Anthropic certifier) stays advisory
        ai_review.save_reviews([s1, s2], {s1.pk: self._clean_review(), s2.pk: self._clean_review()}, model='deepseek-flash')
        s1.refresh_from_db()
        self.assertFalse(s1.ai_approved)

        # 2b) The Anthropic certifier passing the strict bar on both samples certifies the skill as certified_by='ai'
        cert_model = 'anthropic:claude-opus-5-5'
        ai_review.save_reviews([s1, s2], {s1.pk: self._clean_review(), s2.pk: self._clean_review()}, model=cert_model)
        s1.refresh_from_db()
        s2.refresh_from_db()
        self.assertTrue(s1.ai_approved)
        self.assertEqual(s1.status, QuestionSample.UNREVIEWED)   # kept distinct from human APPROVED
        self.assertEqual(s1.ai_approved_model, cert_model)
        self.assertEqual(s1.ai_approved_prompt_version, ai_review.FRENCH_PROMPT_VERSION)

        self.cert.refresh_from_db()
        self.assertEqual(self.cert.state, SkillCertification.CERTIFIED)
        self.assertEqual(self.cert.certified_by, 'ai')
        self.assertEqual(self.cert.approved_count, 2)

        # 3) Student 🚩 report clears ai_approved, flags the sample, and degrades the skill (§5.7.4)
        p2 = dict(_clean_fr_gen('medium'), prompt_fr='Complète : Nous ___ (choisir, présent).', correct_answers=['choisissons'])
        s2.payload = p2
        s2.fingerprint = services.sampling.fingerprint(p2)
        s2.save(update_fields=['payload', 'fingerprint'])
        services.student_report(self.skill.slug, 'medium', None, p2, self.kid, 'unclear', '')
        s2.refresh_from_db()
        self.assertFalse(s2.ai_approved)
        self.assertEqual(s2.status, QuestionSample.FLAGGED)
        self.cert.refresh_from_db()
        self.assertEqual(self.cert.state, SkillCertification.DEGRADED)

        # 4) One-step revocation command clears remaining AI approvals (§5.7.1)
        out = StringIO()
        call_command('qa_french_cert', '--revoke-skill', self.skill.slug, stdout=out)
        s1.refresh_from_db()
        self.assertFalse(s1.ai_approved)
        self.assertIn(self.skill.slug, out.getvalue())

    def test_fresh_certifier_review_approves_a_regenerated_sample(self):
        """qa_refresh marks a regenerated sample stale; a certifier review of the current text clears it."""
        s = services._store(self.skill, 'easy', 103, _clean_fr_gen('easy'), 'fp-103', None)
        s.stale = True
        s.save(update_fields=['stale'])
        ai_review.save_reviews([s], {s.pk: self._clean_review()}, model='anthropic:claude-opus-5-5')
        s.refresh_from_db()
        self.assertTrue(s.ai_approved)
        self.assertFalse(s.stale)
        self.assertEqual(certification.ai_approved_count(self.skill), 1)

    def test_review_of_text_that_changed_meanwhile_does_not_certify(self):
        s = services._store(self.skill, 'easy', 104, _clean_fr_gen('easy'), 'fp-104', None)
        QuestionSample.objects.filter(pk=s.pk).update(fingerprint='fp-104-regenerated', stale=True)
        ai_review.save_reviews([s], {s.pk: self._clean_review()}, model='anthropic:claude-opus-5-5')   # s holds fp-104
        s.refresh_from_db()
        self.assertFalse(s.ai_approved)
        self.assertTrue(s.stale)

    def test_math_skills_are_never_ai_certified(self):
        math_skill = Skill.objects.filter(domain__subject='math').first()
        s = QuestionSample.objects.create(
            skill=math_skill, level='easy', seed=999,
            payload={'q_type': 'text_input', 'prompt_fr': '2 + 2', 'prompt_en': '2 + 2',
                     'correct_answers': ['4'], 'hint_fr': 'Compte.', 'hint_en': 'Count.',
                     'explanation_fr': '2 + 2 = 4', 'explanation_en': '2 + 2 = 4'},
            fingerprint='math-fp-999', status=QuestionSample.UNREVIEWED,
        )
        ai_review.save_reviews([s], {s.pk: self._clean_review()}, model='anthropic:claude-opus-5-5')
        s.refresh_from_db()
        self.assertFalse(s.ai_approved)
        self.assertEqual(certification.ai_approved_count(math_skill), 0)


class FrenchCertifierRoutingTests(TestCase):
    """§5.7 / owner decision 5: French is certified by Anthropic proper, never by the general LLM provider."""

    def setUp(self):
        self.fr_skill = Skill.objects.filter(domain__subject='fr').select_related('domain').first()
        self.math_skill = Skill.objects.filter(domain__subject='math').select_related('domain').first()

    @override_settings(QA_FR_CERT_API_KEY='', QA_AI_MODEL='deepseek-flash')
    def test_without_anthropic_key_french_reviews_are_advisory(self):
        self.assertEqual(ai_review.model_for(self.fr_skill), 'deepseek-flash')
        self.assertFalse(ai_review.is_certifier_model(ai_review.model_for(self.fr_skill)))

    @override_settings(QA_FR_CERT_API_KEY='k', QA_FR_CERT_BASE_URL='https://api.anthropic.com',
                       QA_FR_CERT_MODEL='claude-opus-5-5', QA_AI_MODEL='deepseek-flash')
    def test_french_goes_to_the_certifier_math_does_not(self):
        self.assertEqual(ai_review.model_for(self.fr_skill), 'anthropic:claude-opus-5-5')
        self.assertEqual(ai_review.model_for(self.math_skill), 'deepseek-flash')

    @override_settings(QA_FR_CERT_API_KEY='k', QA_FR_CERT_BASE_URL='https://api.deepseek.com/anthropic')
    def test_certifier_refuses_a_non_anthropic_endpoint(self):
        from quiz.ai import client as llm
        self.assertFalse(llm.certifier_configured())

    @override_settings(QA_FR_CERT_API_KEY='k', QA_FR_CERT_BASE_URL='https://api.anthropic.com',
                       QA_FR_CERT_MODEL='claude-opus-5-5')
    def test_certifier_call_sends_no_temperature(self):
        from quiz.ai import client as llm

        class _Msg:
            stop_reason = 'end_turn'
            content = [type('B', (), {'type': 'text', 'text': '{"results": []}'})()]

        class _Stream:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def get_final_message(self): return _Msg()

        seen = {}

        class _Messages:
            def stream(self, **kw):
                seen.update(kw)
                return _Stream()

        class _Client:
            messages = _Messages()
            def with_options(self, **kw): return self

        with patch.object(llm, '_certifier', _Client()):
            out = llm.complete_certifier_json('sys', 'user', model='claude-opus-5-5', timeout=5)
        self.assertEqual(out, {'results': []})
        self.assertNotIn('temperature', seen)
        self.assertNotIn('temperature', seen.get('extra_body', {}))
        self.assertEqual(seen['model'], 'claude-opus-5-5')


class FrenchSolverInputsTests(TestCase):
    """The certifier's solver must see what the child sees or hears, and not be penalised for valid alternatives."""

    def test_several_accepted_orders_are_not_an_ambiguity(self):
        q = {'q_type': 'ordering',
             'items': [{'label': 'ce soir', 'order': 1}, {'label': 'mon frère', 'order': 2}, {'label': 'cuisine', 'order': 3}],
             'accepted_orders': [['mon frère', 'cuisine', 'ce soir']]}
        res = {'order': ['mon frère', 'cuisine', 'ce soir'], 'ambiguous': True, 'confident': True}
        self.assertEqual(ai_review.compare(q, res)['status'], 'match')
        res_wrong = {'order': ['cuisine', 'mon frère', 'ce soir'], 'ambiguous': True, 'confident': True}
        self.assertEqual(ai_review.compare(q, res_wrong)['status'], 'mismatch')

    def test_single_order_ambiguity_still_counts(self):
        q = {'q_type': 'ordering', 'items': [{'label': 'a', 'order': 1}, {'label': 'b', 'order': 2}]}
        self.assertEqual(ai_review.compare(q, {'order': ['a', 'b'], 'ambiguous': True})['status'], 'unsure')

    def test_dictee_solver_hears_the_audio_but_never_sees_the_key(self):
        taxonomy.invalidate()
        slug = 'fr-g3-dictee-mots'
        from quiz.french import FRENCH_GENERATORS
        skill = Skill.objects.get(slug=slug)
        payload = FRENCH_GENERATORS[slug]('easy')
        s = QuestionSample.objects.create(skill=skill, level='easy', seed=1, payload=payload, fingerprint='fp-dictee')
        d, _ = ai_review.describe(s, with_key=False)
        self.assertEqual(d['fr']['audio_heard'], payload['dictation']['spoken'])
        self.assertNotIn('answer_key', d)
