"""
Tests for French upgrade Phase 0a — invisible guard rails (upgrades.md §5.3 & §6.1).

Verifies:
- SkillDomain.subject defaults to 'math' and is exposed in taxonomy helpers.
- SOFYANA_FRENCH (FRENCH_ENABLED) kill switch hides French everywhere & blocks all URLs.
- Always-on French QA gate blocks uncertified French skills even when QA_GATE_ENABLED=False.
- Competitions, AI search, and ai_enrich_skills stay math-only.
- Free daily quota excludes French interactions and never blocks French practice.
- French answer types preserve accents/diacritics (NFC) and return early (no fallback).
- French content bypasses translate_label in EN UI, keeps fr-CA read-aloud, renders hints
  from hint_fr or hint_en, and keeps bilingual hints/explanations for EN-UI families.
"""
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from qastudio.certification import is_skill_live
from qastudio.models import SkillCertification
from quiz import answers, competitions, labels, plans, taxonomy
from quiz.ai import search as ai_search
from quiz.generators import GENERATORS
from quiz.models import ParentAssignment, ParentProfile, ProblemInteraction, Skill, SkillDomain, Student


def _sample_fr_mc_gen(level='medium'):
    return {
        'q_type': 'multiple_choice',
        'prompt_fr': 'Choisis le bon mot : Le **Chat** mange ___ dort.',
        'prompt_en': 'Choose the right word.',
        'choices': [
            {'label': 'et', 'correct': True, 'error_type': '', 'feedback_fr': '', 'feedback_en': ''},
            {'label': 'est', 'correct': False, 'error_type': 'orth_homophone',
             'feedback_fr': '« est » est le verbe être.', 'feedback_en': '"est" is the verb être.'},
            {'label': 'ou', 'correct': False, 'error_type': 'orth_homophone', 'feedback_fr': '', 'feedback_en': ''},
            {'label': 'Chat', 'correct': False, 'error_type': '', 'feedback_fr': '', 'feedback_en': ''},
        ],
        'hint_fr': 'Essaie de remplacer par « et puis ».',
        'hint_en': 'Try replacing with "et puis" (and then).',
        'explanation_fr': 'On écrit « et » quand on peut le remplacer par « et puis ».',
        'explanation_en': 'Write "et" when it can be replaced by "et puis".',
    }


def _sample_fr_typed_gen(level='medium'):
    return {
        'q_type': 'text_input',
        'prompt_fr': 'Complète : Les fleurs sont ___ (joli).',
        'prompt_en': '',
        'correct_answers': ['jolies'],
        'answer_type': 'french_word',
        'hint_fr': '« fleurs » est féminin pluriel.',
        'hint_en': '',   # intentionally blank to test hint_fr-only rendering
        'explanation_fr': 'Au féminin pluriel, « joli » prend -es : jolies.',
        'explanation_en': 'Feminine plural adds -es: jolies.',
    }


class FrenchAnswerCheckerTests(TestCase):
    def test_french_word_preserves_accents_and_nfc(self):
        self.assertTrue(answers.check_answer('à', ['à'], 'french_word'))
        self.assertFalse(answers.check_answer('a', ['à'], 'french_word'))
        self.assertFalse(answers.check_answer('ou', ['où'], 'french_word'))
        self.assertFalse(answers.check_answer('eleve', ['élève'], 'french_word'))
        self.assertFalse(answers.check_answer('garcon', ['garçon'], 'french_word'))
        # Composed (NFC) and decomposed (NFD) accents must match
        self.assertTrue(answers.check_answer('e\u0301le\u0300ve', ['élève'], 'french_word'))
        # Case-insensitive & apostrophe normalization
        self.assertTrue(answers.check_answer('Finissons', ['finissons'], 'french_word'))
        self.assertTrue(answers.check_answer("l'arbre", ['l’arbre'], 'french_word'))
        self.assertTrue(answers.check_answer('  très   bien ', ['très bien'], 'french_word'))
        # Never falls back to numeric or accent-stripping normalization
        self.assertFalse(answers.check_answer('1.0', ['1'], 'french_word'))

    def test_french_strict_checks_case_and_punctuation(self):
        self.assertTrue(answers.check_answer('Paris', ['Paris'], 'french_strict'))
        self.assertFalse(answers.check_answer('paris', ['Paris'], 'french_strict'))
        self.assertTrue(answers.check_answer('À bientôt !', ['À bientôt !'], 'french_strict'))
        self.assertFalse(answers.check_answer('A bientôt !', ['À bientôt !'], 'french_strict'))
        self.assertFalse(answers.check_answer('À bientôt', ['À bientôt !'], 'french_strict'))

    def test_french_sentence_preserves_accents_and_case_tolerates_punct_spacing(self):
        self.assertTrue(answers.check_answer('Où vas-tu?', ['Où vas-tu ?'], 'french_sentence'))
        self.assertTrue(answers.check_answer('Où vas-tu\u202f?', ['Où vas-tu ?'], 'french_sentence'))
        self.assertFalse(answers.check_answer('Ou vas-tu ?', ['Où vas-tu ?'], 'french_sentence'))
        self.assertFalse(answers.check_answer('où vas-tu ?', ['Où vas-tu ?'], 'french_sentence'))
        self.assertTrue(answers.check_answer('«Bonjour!»', ['« Bonjour ! »'], 'french_sentence'))

    def test_math_text_behavior_unchanged(self):
        self.assertTrue(answers.check_answer('carre', ['carré'], 'text'))
        self.assertTrue(answers.check_answer('3,5', ['3.5'], 'decimal'))

    def test_input_spec_for_french_sets_accent_bar(self):
        for t in ('french_word', 'french_strict', 'french_sentence'):
            spec = answers.input_spec(t, 'fr')
            self.assertTrue(spec.get('accent_bar'))
            self.assertEqual(spec['inputmode'], 'text')
        self.assertFalse(answers.input_spec('integer', 'fr').get('accent_bar'))

    def test_french_punct_is_one_exact_sign_without_accent_reminder(self):
        self.assertTrue(answers.check_answer(' ! ', ['!'], 'french_punct'))
        self.assertFalse(answers.check_answer('.', ['!'], 'french_punct'))
        self.assertFalse(answers.check_answer('', ['!'], 'french_punct'))
        spec = answers.input_spec('french_punct', 'fr')
        self.assertFalse(spec.get('accent_bar'))
        self.assertNotIn('accent', spec['hint'])


class FrenchLocalizationTests(TestCase):
    def test_content_lang_fr_bypasses_translate_label_in_en_ui(self):
        q = _sample_fr_mc_gen()
        q['content_lang'] = 'fr'
        loc = labels.localize_problem(q, 'en')
        choice_labels = [c['label'] for c in loc['choices']]
        # Without the bypass, 'et' -> 'and', 'ou' -> 'or', 'Chat' -> 'Cat'
        self.assertEqual(choice_labels, ['et', 'est', 'ou', 'Chat'])

    def test_content_lang_fr_keeps_bilingual_mix_match_why(self):
        q = {
            'q_type': 'mix_match',
            'content_lang': 'fr',
            'pairs': [
                {
                    'left': 'Chat',
                    'right': 'nom commun',
                    'options': ['nom commun', 'verbe'],
                    'why': [None, ['class_confusion', '« Chat » est un nom.', '"Chat" is a noun.']],
                }
            ],
        }
        loc = labels.localize_problem(q, 'en')
        self.assertEqual(loc['pairs'][0]['left'], 'Chat')
        self.assertEqual(loc['pairs'][0]['right'], 'nom commun')
        self.assertEqual(loc['pairs'][0]['why']['verbe'], ['class_confusion', '"Chat" is a noun.'])
        self.assertEqual(loc['correct_answers'], ['nom commun'])

    def test_math_problem_still_translates_in_en_ui(self):
        q = {'q_type': 'multiple_choice', 'choices': [{'label': 'Chat', 'correct': True}]}
        loc = labels.localize_problem(q, 'en')
        self.assertEqual(loc['choices'][0]['label'], 'Cat')


class FrenchGuardRailsTests(TestCase):
    def setUp(self):
        taxonomy.invalidate()
        self.user = User.objects.create_user('lea_fr', password='secret')
        self.student = Student.objects.create(user=self.user, grade=4)
        self.parent_user = User.objects.create_user('parent_fr', password='secret', email='p@example.com')
        self.parent = ParentProfile.objects.create(user=self.parent_user)
        self.parent.children.add(self.user)

        self.fr_domain = SkillDomain.objects.create(
            slug='fr-g4-orthographe-test', subject='fr',
            name_en='French Spelling (Test)', name_fr='Orthographe (Test)',
            icon='📖', grade=4, order=999,
        )
        self.fr_skill = Skill.objects.create(
            slug='fr-test-homophone', domain=self.fr_domain,
            name_en='et / est', name_fr='Distinguer et / est',
            description_fr='Choisir entre et et est.', description_en='Choose between et and est.',
            keywords_fr='homophone, et, est', keywords_en='homophone',
            answer_type='french_word', is_active=True, order=1,
        )
        self.fr_typed = Skill.objects.create(
            slug='fr-test-accord', domain=self.fr_domain,
            name_en='Adjective agreement', name_fr='Accord de l’adjectif',
            answer_type='french_word', is_active=True, order=2,
        )
        taxonomy.invalidate()

    def tearDown(self):
        taxonomy.invalidate()

    def _certify(self, skill):
        cert, _ = SkillCertification.objects.get_or_create(skill=skill)
        cert.state = SkillCertification.CERTIFIED
        cert.approved_count = cert.threshold
        cert.save()
        taxonomy.invalidate()
        return cert

    def test_existing_domains_default_to_math_and_taxonomy_exposes_subject(self):
        math_domain = SkillDomain.objects.filter(subject='math').first()
        self.assertIsNotNone(math_domain)
        self.assertEqual(taxonomy.subject_of(self.fr_skill.slug), 'fr')
        self.assertIn(self.fr_skill.slug, taxonomy.french_slugs())
        for g in taxonomy.topic_groups():
            self.assertIn('subject', g)
        for item in taxonomy.skill_index():
            self.assertIn('subject', item)

    @override_settings(FRENCH_ENABLED=False, QA_GATE_ENABLED=False)
    def test_french_off_hides_and_blocks_even_certified_skill(self):
        cert = self._certify(self.fr_skill)
        cert.override = 'unlock'
        cert.save()
        taxonomy.invalidate()

        self.assertFalse(is_skill_live(self.fr_skill.slug))
        self.assertNotIn(self.fr_skill.slug, taxonomy.topic_meta())
        self.assertFalse(any(i['slug'] == self.fr_skill.slug for i in taxonomy.skill_index()))

        # Parent cannot assign a hidden French skill
        self.client.login(username='parent_fr', password='secret')
        self.client.post('/parent/assign/', {'child_id': self.user.pk, 'topic_slug': self.fr_skill.slug})
        self.assertFalse(ParentAssignment.objects.filter(student=self.user, topic_slug=self.fr_skill.slug).exists())

        # Direct URLs return 403 even with a generator registered
        self.client.login(username='lea_fr', password='secret')
        with patch.dict(GENERATORS, {self.fr_skill.slug: _sample_fr_mc_gen}):
            self.assertEqual(self.client.get(f'/practice/{self.fr_skill.slug}/').status_code, 403)
            self.assertEqual(self.client.get(f'/practice/{self.fr_skill.slug}/next/').status_code, 403)
            self.assertEqual(self.client.post(f'/practice/{self.fr_skill.slug}/check/', {'answer': '0'}).status_code, 403)

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False)
    def test_french_on_still_blocks_uncertified_skill_independent_of_qa_gate(self):
        self.assertFalse(is_skill_live(self.fr_skill.slug))
        self.assertNotIn(self.fr_skill.slug, taxonomy.topic_meta())

        self.client.login(username='lea_fr', password='secret')
        with patch.dict(GENERATORS, {self.fr_skill.slug: _sample_fr_mc_gen}):
            self.assertEqual(self.client.get(f'/practice/{self.fr_skill.slug}/').status_code, 403)
            self.assertEqual(self.client.get(f'/practice/{self.fr_skill.slug}/next/').status_code, 403)
            self.assertEqual(self.client.post(f'/practice/{self.fr_skill.slug}/check/', {'answer': '0'}).status_code, 403)

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False)
    def test_french_on_certified_skill_practice_en_ui_preserves_french_content_and_bilingual_help(self):
        self._certify(self.fr_skill)
        self._certify(self.fr_typed)

        self.assertTrue(is_skill_live(self.fr_skill.slug))
        self.assertEqual(taxonomy.topic_meta()[self.fr_skill.slug]['subject'], 'fr')

        self.client.login(username='lea_fr', password='secret')
        with patch.dict(GENERATORS, {
            self.fr_skill.slug: _sample_fr_mc_gen,
            self.fr_typed.slug: _sample_fr_typed_gen,
        }):
            # 1) MC question in EN UI: prompt & choices stay French, read-aloud is fr, hint & explanation are EN
            r_next = self.client.get(f'/practice/{self.fr_skill.slug}/next/?lang=en&level=medium')
            self.assertEqual(r_next.status_code, 200)
            self.assertContains(r_next, 'Choisis le bon mot')
            self.assertContains(r_next, '<strong>Chat</strong>')
            self.assertContains(r_next, '<span>et</span>')
            self.assertNotContains(r_next, '<span>and</span>')
            self.assertContains(r_next, 'data-lang="fr"')
            self.assertContains(r_next, 'data-content-lang="fr"')
            self.assertContains(r_next, 'Try replacing with')

            r_check = self.client.post(f'/practice/{self.fr_skill.slug}/check/', {'lang': 'en', 'level': 'medium', 'answer': '0'})
            self.assertEqual(r_check.status_code, 200)
            self.assertContains(r_check, 'Choisis le bon mot')
            self.assertContains(r_check, 'Write &quot;et&quot;')

            # 2) Typed question with hint_fr only (hint_en blank): hint still renders, autocorrect=off, accent bar present
            r_typed = self.client.get(f'/practice/{self.fr_typed.slug}/next/?lang=en&level=medium')
            self.assertEqual(r_typed.status_code, 200)
            self.assertContains(r_typed, 'Les fleurs sont')
            self.assertContains(r_typed, 'autocorrect="off"')
            self.assertContains(r_typed, 'féminin pluriel')
            self.assertContains(r_typed, 'é')

            # Wrong answer without accents/agreement does not trigger numeric diagnose
            r_wrong = self.client.post(f'/practice/{self.fr_typed.slug}/check/', {'lang': 'fr', 'level': 'medium', 'answer': 'joli'})
            self.assertEqual(r_wrong.status_code, 200)
            self.assertContains(r_wrong, 'data-correct="false"')

            # Right answer succeeds
            r_right = self.client.post(f'/practice/{self.fr_typed.slug}/check/', {'lang': 'fr', 'level': 'medium', 'answer': 'jolies'})
            self.assertEqual(r_right.status_code, 200)
            self.assertContains(r_right, 'data-correct="true"')

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False)
    def test_competitions_and_ai_search_exclude_french(self):
        self._certify(self.fr_skill)
        with patch.dict(GENERATORS, {self.fr_skill.slug: _sample_fr_mc_gen}):
            g4_slugs = [slug for slug, _ in competitions.grade_skills(4)]
            self.assertNotIn(self.fr_skill.slug, g4_slugs)

        # AI search catalog & lexical fallback stay math-only in Phase 0a
        ai_search._catalog_cache.clear()
        cat_slugs = {row['slug'] for row in ai_search._catalog()['rows']}
        self.assertNotIn(self.fr_skill.slug, cat_slugs)
        results = ai_search.keyword_search('homophone', lang='fr')
        self.assertFalse(any(r['slug'] == self.fr_skill.slug for r in results))

    @override_settings(FRENCH_ENABLED=True, QA_GATE_ENABLED=False, FREE_DAILY_QUESTIONS=2)
    def test_french_excluded_from_free_daily_quota(self):
        self._certify(self.fr_skill)
        # Answering French questions does not count toward answered_today()
        ProblemInteraction.objects.create(user=self.user, topic=self.fr_skill.slug, is_correct=True)
        ProblemInteraction.objects.create(user=self.user, topic=self.fr_skill.slug, is_correct=True)
        ProblemInteraction.objects.create(user=self.user, topic=self.fr_skill.slug, is_correct=True)
        self.assertEqual(plans.answered_today(self.user), 0)
        self.assertEqual(plans.questions_left(self.user), 2)

        # Even when Math quota is exhausted (0 left), French practice still serves questions and shows no quota banner
        ProblemInteraction.objects.create(user=self.user, topic='add', is_correct=True)
        ProblemInteraction.objects.create(user=self.user, topic='add', is_correct=True)
        self.assertEqual(plans.questions_left(self.user), 0)

        self.client.login(username='lea_fr', password='secret')
        with patch.dict(GENERATORS, {self.fr_skill.slug: _sample_fr_mc_gen}):
            r_math = self.client.get('/practice/add/next/?lang=fr&level=easy')
            self.assertEqual(r_math.status_code, 200)
            self.assertNotContains(r_math, 'id="pq-form"')   # daily limit partial

            r_fr = self.client.get(f'/practice/{self.fr_skill.slug}/next/?lang=fr&level=medium')
            self.assertEqual(r_fr.status_code, 200)
            self.assertContains(r_fr, 'id="pq-form"')

            r_fb = self.client.post(f'/practice/{self.fr_skill.slug}/check/', {'lang': 'fr', 'level': 'medium', 'answer': '0'})
            self.assertEqual(r_fb.status_code, 200)
            self.assertNotContains(r_fb, 'gratuite')
