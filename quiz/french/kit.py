"""
Shared deterministic builders for French-subject exercises.

Every builder sets content_lang='fr' (so EN UI keeps French stimulus/choices untouched
while showing bilingual hint_en / explanation_en per upgrades.md §5.4 Decision 2),
and uses _tagged_shuffle_mc (never numeric-padding _shuffle_mc).
"""
import random
import unicodedata


def _french_shuffle_mc(correct_label, distractors):
    """Build and deterministically shuffle French MC choices (case-sensitive NFC dedup, no numeric padding)."""
    correct_s = str(correct_label).strip()
    seen = {unicodedata.normalize('NFC', correct_s)}
    choices = [{'label': correct_s, 'correct': True, 'error_type': '', 'feedback_en': '', 'feedback_fr': ''}]
    for d in distractors:
        if isinstance(d, tuple):
            lbl = str(d[0]).strip()
            err = d[1] if len(d) > 1 else ''
            fb_fr = d[2] if len(d) > 2 else ''
            fb_en = d[3] if len(d) > 3 else ''
        else:
            lbl, err, fb_fr, fb_en = str(d).strip(), '', '', ''
        key = unicodedata.normalize('NFC', lbl)
        if not lbl or key in seen:
            continue
        seen.add(key)
        choices.append({
            'label': lbl, 'correct': False,
            'error_type': err, 'feedback_en': fb_en, 'feedback_fr': fb_fr,
        })
    random.shuffle(choices)
    return choices


def fr_mc(prompt_fr, correct_label, distractors, hint_fr, hint_en,
          explanation_fr, explanation_en, **extra):
    """Multiple choice question in French.

    distractors: list of (label, error_type, fb_fr, fb_en) or plain strings.
    """
    choices = _french_shuffle_mc(correct_label, distractors)
    q = {
        'q_type': 'multiple_choice',
        'content_lang': 'fr',
        'prompt_fr': prompt_fr,
        'prompt_en': prompt_fr,
        'choices': choices,
        'correct_answers': [str(correct_label)],
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'explanation_fr': explanation_fr,
        'explanation_en': explanation_en,
    }
    q.update(extra)
    return q


def fr_typed(prompt_fr, accepted_answers, hint_fr, hint_en,
             explanation_fr, explanation_en, answer_type='french_word', **extra):
    """Accent-preserving typed input question in French."""
    ans_list = [str(a) for a in (accepted_answers if isinstance(accepted_answers, (list, tuple)) else [accepted_answers])]
    q = {
        'q_type': 'text_input',
        'content_lang': 'fr',
        'prompt_fr': prompt_fr,
        'prompt_en': prompt_fr,
        'correct_answers': ans_list,
        'answer_type': answer_type,
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'explanation_fr': explanation_fr,
        'explanation_en': explanation_en,
    }
    q.update(extra)
    return q


def fr_tokens(prompt_fr, tokens, correct_token_ids, hint_fr, hint_en,
              explanation_fr, explanation_en, multi=None, error_type='class_confusion', **extra):
    """Tap-to-select tokens in an annotated French sentence."""
    if multi is None:
        multi = len(correct_token_ids) > 1
    q = {
        'q_type': 'select_tokens',
        'content_lang': 'fr',
        'prompt_fr': prompt_fr,
        'prompt_en': prompt_fr,
        'tokens': [{'id': str(t['id']), 'text': str(t['text'])} for t in tokens],
        'correct_token_ids': [str(x) for x in correct_token_ids],
        'multi': bool(multi),
        'error_type': error_type,
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'explanation_fr': explanation_fr,
        'explanation_en': explanation_en,
    }
    q.update(extra)
    return q


def fr_order(prompt_fr, ordered_labels, hint_fr, hint_en,
             explanation_fr, explanation_en, accepted_orders=None, **extra):
    """Drag-to-order question (supports multiple grammatical orders via accepted_orders)."""
    items = [{'label': str(lbl), 'order': i + 1} for i, lbl in enumerate(ordered_labels)]
    q = {
        'q_type': 'ordering',
        'content_lang': 'fr',
        'prompt_fr': prompt_fr,
        'prompt_en': prompt_fr,
        'items': items,
        'correct_answers': [str(lbl) for lbl in ordered_labels],
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'explanation_fr': explanation_fr,
        'explanation_en': explanation_en,
    }
    if accepted_orders:
        q['accepted_orders'] = [[str(x) for x in seq] for seq in accepted_orders]
    q.update(extra)
    return q


def fr_match(prompt_fr, pairs, hint_fr, hint_en, explanation_fr, explanation_en, **extra):
    """Mix & match dropdown question in French.

    pairs: list of {'left': str, 'right': str, 'options'?: [...], 'why'?: [...]}.
    """
    q = {
        'q_type': 'mix_match',
        'content_lang': 'fr',
        'prompt_fr': prompt_fr,
        'prompt_en': prompt_fr,
        'pairs': pairs,
        'correct_answers': [p['right'] for p in pairs],
        'hint_fr': hint_fr,
        'hint_en': hint_en,
        'explanation_fr': explanation_fr,
        'explanation_en': explanation_en,
    }
    q.update(extra)
    return q


def elide_je(verb_form: str) -> str:
    """Return 'j’' + verb_form before a vowel/mute h, else 'je ' + verb_form."""
    v = verb_form.strip()
    if v and v[0].lower() in 'aeiouéèêàâîôûh':
        # Note: none of our curated verbs start with aspirate h
        return f'j’{v}'
    return f'je {v}'


def pick_distinct(pool, k):
    """Sample k distinct items safely from pool."""
    pool = list(pool)
    if len(pool) <= k:
        random.shuffle(pool)
        return pool
    return random.sample(pool, k)
