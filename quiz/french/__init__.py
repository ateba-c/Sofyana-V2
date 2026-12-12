"""
Sofyana French subject package (français langue d’enseignement, Québec PFEQ Grades 3-6).

Exports FRENCH_GENERATORS, FRENCH_SKILL_MAP, and PHASE1_DOMAINS/PHASE1_SKILLS
(plus Phase 2/3 extensions as they are added). All French skills are gated behind
SOFYANA_FRENCH and the always-on French QA certification gate (upgrades.md §5).
"""
from . import accords, classes, conjugaison, orthographe

_L3 = ['easy', 'medium', 'hard']


def _sk(prereq=None, nxt=None, mastery=None, down=None):
    return {
        'prereq': prereq, 'next': nxt, 'mastery_next': mastery, 'downgrade': down,
        'level_sequence': _L3,
    }


# ── Phase 1 Domains (Grades 3-6) ──────────────────────────────────────────────
PHASE1_DOMAINS = [
    # Grade 3
    {'slug': 'fr-g3-conjugaison', 'subject': 'fr', 'grade': 3, 'icon': '⏱️', 'order': 1010,
     'name_fr': '3e année — Conjugaison', 'name_en': 'Grade 3 — Conjugation'},
    {'slug': 'fr-g3-accords', 'subject': 'fr', 'grade': 3, 'icon': '🔗', 'order': 1020,
     'name_fr': '3e année — Accords', 'name_en': 'Grade 3 — Agreements'},
    {'slug': 'fr-g3-classes', 'subject': 'fr', 'grade': 3, 'icon': '🏷️', 'order': 1030,
     'name_fr': '3e année — Classes de mots', 'name_en': 'Grade 3 — Word Classes'},
    {'slug': 'fr-g3-orthographe', 'subject': 'fr', 'grade': 3, 'icon': '✍️', 'order': 1040,
     'name_fr': '3e année — Orthographe', 'name_en': 'Grade 3 — Spelling'},
    # Grade 4
    {'slug': 'fr-g4-conjugaison', 'subject': 'fr', 'grade': 4, 'icon': '⏱️', 'order': 1110,
     'name_fr': '4e année — Conjugaison', 'name_en': 'Grade 4 — Conjugation'},
    {'slug': 'fr-g4-accords', 'subject': 'fr', 'grade': 4, 'icon': '🔗', 'order': 1120,
     'name_fr': '4e année — Accords', 'name_en': 'Grade 4 — Agreements'},
    {'slug': 'fr-g4-classes', 'subject': 'fr', 'grade': 4, 'icon': '🏷️', 'order': 1130,
     'name_fr': '4e année — Classes de mots', 'name_en': 'Grade 4 — Word Classes'},
    {'slug': 'fr-g4-orthographe', 'subject': 'fr', 'grade': 4, 'icon': '✍️', 'order': 1140,
     'name_fr': '4e année — Orthographe', 'name_en': 'Grade 4 — Spelling'},
    # Grade 5
    {'slug': 'fr-g5-conjugaison', 'subject': 'fr', 'grade': 5, 'icon': '⏱️', 'order': 1210,
     'name_fr': '5e année — Conjugaison', 'name_en': 'Grade 5 — Conjugation'},
    {'slug': 'fr-g5-accords', 'subject': 'fr', 'grade': 5, 'icon': '🔗', 'order': 1220,
     'name_fr': '5e année — Accords', 'name_en': 'Grade 5 — Agreements'},
    {'slug': 'fr-g5-classes', 'subject': 'fr', 'grade': 5, 'icon': '🏷️', 'order': 1230,
     'name_fr': '5e année — Classes de mots', 'name_en': 'Grade 5 — Word Classes'},
    {'slug': 'fr-g5-orthographe', 'subject': 'fr', 'grade': 5, 'icon': '✍️', 'order': 1240,
     'name_fr': '5e année — Orthographe', 'name_en': 'Grade 5 — Spelling'},
    # Grade 6
    {'slug': 'fr-g6-conjugaison', 'subject': 'fr', 'grade': 6, 'icon': '⏱️', 'order': 1310,
     'name_fr': '6e année — Conjugaison', 'name_en': 'Grade 6 — Conjugation'},
    {'slug': 'fr-g6-accords', 'subject': 'fr', 'grade': 6, 'icon': '🔗', 'order': 1320,
     'name_fr': '6e année — Accords', 'name_en': 'Grade 6 — Agreements'},
    {'slug': 'fr-g6-classes', 'subject': 'fr', 'grade': 6, 'icon': '🏷️', 'order': 1330,
     'name_fr': '6e année — Classes de mots', 'name_en': 'Grade 6 — Word Classes'},
    {'slug': 'fr-g6-orthographe', 'subject': 'fr', 'grade': 6, 'icon': '✍️', 'order': 1340,
     'name_fr': '6e année — Orthographe', 'name_en': 'Grade 6 — Spelling'},
]


# (slug, domain_slug, name_fr, name_en, ref, answer_type, desc_fr, desc_en, kw_fr, kw_en, gen_fn)
PHASE1_SKILLS = [
    # ── Grade 3 — Conjugaison
    ('fr-g3-infinitif', 'fr-g3-conjugaison', 'Identifier l’infinitif', 'Identify the Infinitive',
     'FR-CONJ-001', 'french_word',
     'Trouver l’infinitif d’un verbe conjugué dans une phrase.', 'Find the infinitive of a conjugated verb.',
     'infinitif, verbe, conjugaison', 'infinitive, verb, conjugation', conjugaison.fr_g3_infinitif_gen),
    ('fr-g3-verbe-conjugue', 'fr-g3-conjugaison', 'Repérer le verbe conjugué', 'Spot the Conjugated Verb',
     'FR-CONJ-002', 'french_word',
     'Toucher le verbe conjugué dans une phrase.', 'Tap the conjugated verb in a sentence.',
     'verbe conjugué, repérer, phrase', 'conjugated verb, spot verb', conjugaison.fr_g3_verbe_conjugue_gen),
    ('fr-g3-personne-pronom', 'fr-g3-conjugaison', 'Associer sujet et pronom', 'Match Subject and Pronoun',
     'FR-CONJ-003, FR-CONJ-004', 'french_word',
     'Remplacer un groupe sujet par le bon pronom (je, tu, il, elle, nous, vous, ils, elles).',
     'Replace a subject noun phrase with the right pronoun.',
     'pronom, sujet, personne, conjugaison', 'pronoun, subject, person', conjugaison.fr_g3_personne_pronom_gen),
    ('fr-g3-temps-passe-present-futur', 'fr-g3-conjugaison', 'Passé, présent ou futur', 'Past, Present or Future',
     'FR-CONJ-007', 'french_word',
     'Reconnaître si une phrase se déroule au passé, au présent ou au futur.',
     'Tell whether a sentence takes place in the past, present or future.',
     'passé, présent, futur, temps de verbe', 'past, present, future, tense', conjugaison.fr_g3_temps_ppf_gen),
    ('fr-g3-etre-avoir-present', 'fr-g3-conjugaison', 'Être et avoir au présent', 'Être and Avoir (Present)',
     'FR-CONJ-008, FR-CONJ-009', 'french_word',
     'Conjuguer les verbes être et avoir au présent de l’indicatif.',
     'Conjugate être and avoir in the present tense.',
     'être, avoir, présent, auxiliaire', 'etre, avoir, present tense', conjugaison.fr_g3_etre_avoir_present_gen),
    ('fr-g3-present-reguliers', 'fr-g3-conjugaison', 'Présent des verbes réguliers (-er, -ir)', 'Regular Verbs in Present (-er, -ir)',
     'FR-CONJ-010', 'french_word',
     'Conjuguer les verbes réguliers en -er et -ir au présent de l’indicatif.',
     'Conjugate regular -er and -ir verbs in the present tense.',
     'présent, verbes réguliers, aimer, finir', 'present tense, regular verbs', conjugaison.fr_g3_present_reguliers_gen),

    # ── Grade 3 — Accords
    ('fr-g3-genre-nombre-nom', 'fr-g3-accords', 'Genre et nombre du nom', 'Noun Gender and Number',
     'FR-AGR-001, FR-AGR-002', 'french_word',
     'Reconnaître si un nom est masculin ou féminin, singulier ou pluriel.',
     'Identify whether a noun is masculine/feminine and singular/plural.',
     'genre, nombre, masculin, féminin, singulier, pluriel', 'gender, number, noun', accords.fr_g3_genre_nombre_nom_gen),
    ('fr-g3-feminin-regulier', 'fr-g3-accords', 'Féminin régulier (+e)', 'Regular Feminine (+e)',
     'FR-AGR-003', 'french_word',
     'Former le féminin régulier des adjectifs en ajoutant -e.',
     'Form the regular feminine of adjectives by adding -e.',
     'féminin, accord, adjectif', 'feminine, agreement, adjective', accords.fr_g3_feminin_regulier_gen),
    ('fr-g3-pluriel-regulier', 'fr-g3-accords', 'Pluriel régulier (+s)', 'Regular Plural (+s)',
     'FR-AGR-005', 'french_word',
     'Former le pluriel régulier des noms en ajoutant -s.',
     'Form the regular plural of nouns by adding -s.',
     'pluriel, nom, accord', 'plural, noun, agreement', accords.fr_g3_pluriel_regulier_gen),
    ('fr-g3-accord-determinant', 'fr-g3-accords', 'Accorder le déterminant', 'Determiner Agreement',
     'FR-AGR-007', 'french_word',
     'Choisir le déterminant qui s’accorde avec le nom en genre et en nombre.',
     'Choose the determiner that agrees with the noun in gender and number.',
     'déterminant, accord, groupe du nom', 'determiner, agreement', accords.fr_g3_accord_determinant_gen),

    # ── Grade 3 — Classes de mots
    ('fr-g3-nom-commun-propre', 'fr-g3-classes', 'Nom commun et nom propre', 'Common and Proper Nouns',
     'FR-CLASS-001, FR-CLASS-002', 'french_word',
     'Distinguer le nom commun du nom propre.', 'Distinguish common nouns from proper nouns.',
     'nom commun, nom propre, classes de mots', 'common noun, proper noun', classes.fr_g3_nom_commun_propre_gen),
    ('fr-g3-determinant', 'fr-g3-classes', 'Reconnaître le déterminant', 'Identify Determiners',
     'FR-CLASS-003', 'french_word',
     'Repérer les déterminants dans une phrase.', 'Tap the determiners in a sentence.',
     'déterminant, classe de mots', 'determiner, word class', classes.fr_g3_determinant_gen),
    ('fr-g3-adjectif', 'fr-g3-classes', 'Reconnaître l’adjectif', 'Identify Adjectives',
     'FR-CLASS-004', 'french_word',
     'Repérer les adjectifs qui qualifient un nom dans une phrase.', 'Tap the adjectives in a sentence.',
     'adjectif, classe de mots', 'adjective, word class', classes.fr_g3_adjectif_gen),
    ('fr-g3-verbe-classe', 'fr-g3-classes', 'Reconnaître le verbe', 'Identify Verbs',
     'FR-CLASS-005', 'french_word',
     'Repérer les verbes dans une phrase.', 'Tap the verbs in a sentence.',
     'verbe, classe de mots', 'verb, word class', classes.fr_g3_verbe_classe_gen),

    # ── Grade 3 — Orthographe
    ('fr-g3-accents', 'fr-g3-orthographe', 'Utiliser les accents (é, è, ê)', 'French Accents (é, è, ê)',
     'FR-ORTH-005', 'french_word',
     'Orthographier des mots fréquents avec l’accent aigu, grave ou circonflexe.',
     'Spell frequent French words with acute, grave or circumflex accents.',
     'accent, aigu, grave, circonflexe, orthographe', 'accents, spelling', orthographe.fr_g3_accents_gen),
    ('fr-g3-cedille-trema', 'fr-g3-orthographe', 'Cédille (ç) et tréma (ë, ï)', 'Cedilla (ç) and Diaeresis (ë, ï)',
     'FR-ORTH-006, FR-ORTH-007', 'french_word',
     'Utiliser la cédille et le tréma dans des mots courants.',
     'Use cedilla and diaeresis accurately in common words.',
     'cédille, tréma, garçon, maïs, Noël', 'cedilla, trema, diaeresis', orthographe.fr_g3_cedille_trema_gen),
    ('fr-g3-lettres-muettes', 'fr-g3-orthographe', 'Lettres muettes et familles de mots', 'Silent Letters via Word Families',
     'FR-ORTH-008, FR-ORTH-011', 'french_word',
     'Trouver la lettre muette finale grâce à un mot de la même famille.',
     'Find the silent final letter using a related word in the same family.',
     'lettre muette, famille de mots, orthographe', 'silent letter, word family', orthographe.fr_g3_lettres_muettes_gen),

    # ── Grade 4 — Conjugaison
    ('fr-g4-present-irreguliers', 'fr-g4-conjugaison', 'Présent des verbes fréquents (irréguliers)', 'Irregular Verbs in Present',
     'FR-CONJ-011', 'french_word',
     'Conjuguer aller, faire, dire, venir, voir, pouvoir, vouloir et prendre au présent.',
     'Conjugate common irregular verbs in the present tense.',
     'présent, aller, faire, dire, venir, pouvoir, vouloir, prendre', 'irregular verbs, present', conjugaison.fr_g4_present_irreguliers_gen),
    ('fr-g4-imparfait', 'fr-g4-conjugaison', 'Conjuguer à l’imparfait', 'Imperfect Tense (Imparfait)',
     'FR-CONJ-012', 'french_word',
     'Conjuguer les verbes réguliers et fréquents à l’imparfait.',
     'Conjugate regular and frequent verbs in the imperfect tense.',
     'imparfait, terminaisons, ais, ait, ions, iez, aient', 'imperfect tense, imparfait', conjugaison.fr_g4_imparfait_gen),
    ('fr-g4-futur-simple', 'fr-g4-conjugaison', 'Conjuguer au futur simple', 'Simple Future (Futur simple)',
     'FR-CONJ-013', 'french_word',
     'Conjuguer les verbes réguliers et fréquents au futur simple.',
     'Conjugate regular and frequent verbs in the simple future.',
     'futur simple, rai, ras, ra, rons, rez, ront', 'future tense, futur simple', conjugaison.fr_g4_futur_simple_gen),

    # ── Grade 4 — Accords
    ('fr-g4-feminin-particulier', 'fr-g4-accords', 'Féminin particulier (-eux, -if, -er…)', 'Irregular Feminine Forms',
     'FR-AGR-004', 'french_word',
     'Former le féminin particulier des adjectifs (-euse, -ive, -ère, consonne double).',
     'Form irregular feminine adjectives (-euse, -ive, -ère, doubled consonant).',
     'féminin particulier, heureux, sportif, léger, blanc', 'irregular feminine', accords.fr_g4_feminin_particulier_gen),
    ('fr-g4-pluriel-particulier', 'fr-g4-accords', 'Pluriel particulier (-eau, -al, -ou, invariables)', 'Irregular Plural Forms',
     'FR-AGR-006', 'french_word',
     'Former le pluriel des noms en -eau, -al, -ou et des noms invariables (-s, -x, -z).',
     'Form irregular plurals (-eaux, -aux, -oux, invariable -s/-x/-z).',
     'pluriel particulier, chevaux, oiseaux, hiboux', 'irregular plural', accords.fr_g4_pluriel_particulier_gen),
    ('fr-g4-accord-adjectif', 'fr-g4-accords', 'Accorder l’adjectif en genre et en nombre', 'Adjective Agreement',
     'FR-AGR-008, FR-AGR-009', 'french_word',
     'Accorder l’adjectif selon le genre et le nombre du nom donneur.',
     'Agree the adjective in gender and number with the noun.',
     'accord adjectif, genre, nombre', 'adjective agreement', accords.fr_g4_accord_adjectif_gen),
    ('fr-g4-accord-gn', 'fr-g4-accords', 'Accords dans le groupe du nom', 'Noun Phrase Agreement (GN)',
     'FR-AGR-010, FR-AGR-011, FR-AGR-012', 'french_word',
     'Accorder les receveurs avec le nom donneur dans le groupe du nom.',
     'Agree determiners and adjectives with the head noun in a noun phrase.',
     'groupe du nom, donneur, receveur, accord', 'noun phrase agreement', accords.fr_g4_accord_gn_gen),

    # ── Grade 4 — Classes de mots
    ('fr-g4-pronom', 'fr-g4-classes', 'Reconnaître le pronom', 'Identify Pronouns',
     'FR-CLASS-006', 'french_word',
     'Repérer les pronoms dans une phrase.', 'Tap the pronouns in a sentence.',
     'pronom, je, tu, il, elle, nous, vous, ils, elles', 'pronoun, word class', classes.fr_g4_pronom_gen),
    ('fr-g4-noyau-gn', 'fr-g4-classes', 'Noyau du groupe du nom', 'Head of the Noun Phrase',
     'FR-CLASS-011', 'french_word',
     'Identifier le nom noyau dans un groupe du nom enrichi.', 'Tap the head noun inside a noun phrase.',
     'noyau, groupe du nom, GN', 'noun phrase head', classes.fr_g4_noyau_gn_gen),

    # ── Grade 4 — Orthographe
    ('fr-g4-homophones-a-et', 'fr-g4-orthographe', 'Homophones : a/à et et/est', 'Homophones: a/à and et/est',
     'FR-ORTH-014, FR-ORTH-015', 'french_word',
     'Distinguer a et à, ainsi que et et est dans une phrase.', 'Distinguish a/à and et/est in context.',
     'homophones, a, à, et, est', 'homophones, a vs à, et vs est', orthographe.fr_g4_homophones_a_et_gen),
    ('fr-g4-consonnes-doubles', 'fr-g4-orthographe', 'Consonnes doubles et graphies', 'Double Consonants & Spelling Patterns',
     'FR-ORTH-009, FR-ORTH-010', 'french_word',
     'Choisir la bonne graphie avec consonnes simples ou doubles.', 'Choose the right spelling with single or double consonants.',
     'consonne double, poisson, classe, orthographe', 'double consonants, spelling', orthographe.fr_g4_consonnes_doubles_gen),

    # ── Grade 5 — Conjugaison
    ('fr-g5-passe-compose', 'fr-g5-conjugaison', 'Conjuguer au passé composé', 'Passé composé',
     'FR-CONJ-014, FR-CONJ-015, FR-CONJ-016', 'french_word',
     'Conjuguer au passé composé en choisissant le bon auxiliaire et le participe passé.',
     'Conjugate in passé composé with the right auxiliary and past participle.',
     'passé composé, auxiliaire, avoir, être, participe passé', 'passe compose, past tense', conjugaison.fr_g5_passe_compose_gen),
    ('fr-g5-imperatif', 'fr-g5-conjugaison', 'Conjuguer à l’impératif présent', 'Present Imperative (Impératif)',
     'FR-CONJ-017', 'french_word',
     'Conjuguer les verbes courants à l’impératif présent (2e sg, 1re pl, 2e pl).',
     'Conjugate common verbs in the present imperative.',
     'impératif, conseil, ordre, conjugaison', 'imperative mood', conjugaison.fr_g5_imperatif_gen),

    # ── Grade 5 — Accords
    ('fr-g5-accord-sujet-verbe', 'fr-g5-accords', 'Accord du verbe avec son sujet', 'Subject-Verb Agreement',
     'FR-AGR-013, FR-AGR-014, FR-AGR-015', 'french_word',
     'Accorder le verbe avec un sujet simple, développé ou coordonné.',
     'Agree the verb with a simple, expanded, or compound subject.',
     'accord sujet verbe, sujet développé, sujets coordonnés', 'subject verb agreement', accords.fr_g5_accord_sujet_verbe_gen),

    # ── Grade 5 — Classes de mots
    ('fr-g5-adverbe-preposition', 'fr-g5-classes', 'Adverbe et préposition', 'Adverbs and Prepositions',
     'FR-CLASS-007, FR-CLASS-008', 'french_word',
     'Repérer les adverbes et les prépositions dans une phrase.', 'Tap adverbs and prepositions in context.',
     'adverbe, préposition, mots invariables', 'adverb, preposition', classes.fr_g5_adverbe_preposition_gen),
    ('fr-g5-conjonction-invariables', 'fr-g5-classes', 'Conjonctions et mots invariables', 'Conjunctions & Invariable Words',
     'FR-CLASS-009, FR-CLASS-012, FR-CLASS-013', 'french_word',
     'Reconnaître les conjonctions et distinguer mots variables et invariables.',
     'Identify conjunctions and distinguish variable vs invariable words.',
     'conjonction, variable, invariable', 'conjunction, invariable words', classes.fr_g5_conjonction_invariables_gen),

    # ── Grade 5 — Orthographe
    ('fr-g5-homophones-son-on', 'fr-g5-orthographe', 'Homophones : son/sont et on/ont', 'Homophones: son/sont and on/ont',
     'FR-ORTH-016, FR-ORTH-017', 'french_word',
     'Distinguer son/sont et on/ont en contexte.', 'Distinguish son/sont and on/ont in context.',
     'homophones, son, sont, on, ont', 'homophones, son vs sont, on vs ont', orthographe.fr_g5_homophones_son_on_gen),
    ('fr-g5-apostrophe-trait-union', 'fr-g5-orthographe', 'Apostrophe et trait d’union', 'Apostrophe and Hyphen',
     'FR-ORTH-012, FR-ORTH-013', 'french_word',
     'Utiliser l’apostrophe (élision) et le trait d’union dans les mots composés.',
     'Use apostrophes (elision) and hyphens in compound words.',
     'apostrophe, élision, trait d’union, mots composés', 'apostrophe, hyphen', orthographe.fr_g5_apostrophe_trait_union_gen),

    # ── Grade 6 — Conjugaison
    ('fr-g6-conditionnel', 'fr-g6-conjugaison', 'Conjuguer au conditionnel présent', 'Present Conditional',
     'FR-CONJ-018', 'french_word',
     'Conjuguer les verbes courants au conditionnel présent.',
     'Conjugate common verbs in the present conditional.',
     'conditionnel présent, rais, rait, rions, riez, raient', 'conditional tense', conjugaison.fr_g6_conditionnel_gen),
    ('fr-g6-infinitif-participe', 'fr-g6-conjugaison', 'Infinitif (-er) ou participe passé (-é)', 'Infinitive (-er) vs Past Participle (-é)',
     'FR-CONJ-019', 'french_word',
     'Distinguer les terminaisons -er et -é à l’aide du remplacement (vendre / vendu).',
     'Distinguish -er infinitives from -é past participles in context.',
     'infinitif, participe passé, er, é, vendre, vendu', 'infinitive vs past participle', conjugaison.fr_g6_infinitif_participe_gen),

    # ── Grade 6 — Accords
    ('fr-g6-accord-attribut-pp', 'fr-g6-accords', 'Attribut du sujet et participe passé avec être', 'Subject Complement & Past Participle with Être',
     'FR-AGR-016, FR-AGR-017', 'french_word',
     'Accorder l’attribut du sujet et le participe passé employé avec l’auxiliaire être.',
     'Agree subject complements and past participles used with être.',
     'attribut du sujet, participe passé, auxiliaire être, accord', 'past participle with etre, agreement', accords.fr_g6_accord_attribut_pp_gen),

    # ── Grade 6 — Classes de mots
    ('fr-g6-classer-mots-contexte', 'fr-g6-classes', 'Classer les mots en contexte', 'Classify Words in Context',
     'FR-CLASS-010, FR-CLASS-014', 'french_word',
     'Associer plusieurs mots d’une phrase à leur classe grammaticale.',
     'Match words in a sentence to their grammatical class.',
     'classes de mots, analyse, contexte', 'word classes in context', classes.fr_g6_classer_mots_contexte_gen),

    # ── Grade 6 — Orthographe
    ('fr-g6-homophones-avances', 'fr-g6-orthographe', 'Homophones : ou/où, ce/se, ces/ses, mais/mes, ça/sa', 'Advanced Homophones',
     'FR-ORTH-014, FR-ORTH-015, FR-ORTH-016, FR-ORTH-017', 'french_word',
     'Choisir le bon homophone en contexte (ou/où, ce/se, ces/ses, mais/mes, ça/sa).',
     'Choose the right advanced French homophone in context.',
     'homophones, ou, où, ce, se, ces, ses, mais, mes, ça, sa', 'advanced homophones', orthographe.fr_g6_homophones_avances_gen),
    ('fr-g6-reviser-orthographe', 'fr-g6-orthographe', 'Réviser et repérer une erreur', 'Spot the Spelling or Agreement Error',
     'FR-ORTH-018, FR-AGR-018', 'french_word',
     'Repérer dans une phrase le mot qui contient une erreur d’accord ou d’orthographe.',
     'Tap the word containing a spelling or agreement error in a sentence.',
     'révision, correction, erreur, orthographe, accord', 'proofreading, spot error', orthographe.fr_g6_reviser_orthographe_gen),
]

FRENCH_GENERATORS = {row[0]: row[10] for row in PHASE1_SKILLS}

FRENCH_SKILL_MAP = {
    # Conjugaison progression
    'fr-g3-infinitif':                 _sk(None, 'fr-g3-verbe-conjugue', 'fr-g3-present-reguliers', None),
    'fr-g3-verbe-conjugue':            _sk('fr-g3-infinitif', 'fr-g3-personne-pronom', 'fr-g3-present-reguliers', 'fr-g3-infinitif'),
    'fr-g3-personne-pronom':           _sk('fr-g3-verbe-conjugue', 'fr-g3-etre-avoir-present', 'fr-g3-present-reguliers', 'fr-g3-verbe-conjugue'),
    'fr-g3-temps-passe-present-futur': _sk('fr-g3-verbe-conjugue', 'fr-g3-present-reguliers', 'fr-g4-imparfait', 'fr-g3-verbe-conjugue'),
    'fr-g3-etre-avoir-present':        _sk('fr-g3-personne-pronom', 'fr-g3-present-reguliers', 'fr-g4-present-irreguliers', 'fr-g3-personne-pronom'),
    'fr-g3-present-reguliers':         _sk('fr-g3-etre-avoir-present', 'fr-g4-present-irreguliers', 'fr-g4-imparfait', 'fr-g3-etre-avoir-present'),
    'fr-g4-present-irreguliers':       _sk('fr-g3-present-reguliers', 'fr-g4-imparfait', 'fr-g4-futur-simple', 'fr-g3-present-reguliers'),
    'fr-g4-imparfait':                 _sk('fr-g3-present-reguliers', 'fr-g4-futur-simple', 'fr-g5-passe-compose', 'fr-g3-temps-passe-present-futur'),
    'fr-g4-futur-simple':              _sk('fr-g4-imparfait', 'fr-g5-passe-compose', 'fr-g6-conditionnel', 'fr-g4-imparfait'),
    'fr-g5-passe-compose':             _sk('fr-g3-etre-avoir-present', 'fr-g5-imperatif', 'fr-g6-infinitif-participe', 'fr-g4-imparfait'),
    'fr-g5-imperatif':                 _sk('fr-g4-present-irreguliers', 'fr-g6-conditionnel', 'fr-g6-infinitif-participe', 'fr-g4-present-irreguliers'),
    'fr-g6-conditionnel':              _sk('fr-g4-futur-simple', 'fr-g6-infinitif-participe', None, 'fr-g4-futur-simple'),
    'fr-g6-infinitif-participe':       _sk('fr-g5-passe-compose', None, None, 'fr-g5-passe-compose'),
    # Accords progression
    'fr-g3-genre-nombre-nom':          _sk(None, 'fr-g3-feminin-regulier', 'fr-g3-accord-determinant', None),
    'fr-g3-feminin-regulier':          _sk('fr-g3-genre-nombre-nom', 'fr-g3-pluriel-regulier', 'fr-g4-feminin-particulier', 'fr-g3-genre-nombre-nom'),
    'fr-g3-pluriel-regulier':          _sk('fr-g3-genre-nombre-nom', 'fr-g3-accord-determinant', 'fr-g4-pluriel-particulier', 'fr-g3-genre-nombre-nom'),
    'fr-g3-accord-determinant':        _sk('fr-g3-genre-nombre-nom', 'fr-g4-accord-adjectif', 'fr-g4-accord-gn', 'fr-g3-genre-nombre-nom'),
    'fr-g4-feminin-particulier':       _sk('fr-g3-feminin-regulier', 'fr-g4-accord-adjectif', 'fr-g4-accord-gn', 'fr-g3-feminin-regulier'),
    'fr-g4-pluriel-particulier':       _sk('fr-g3-pluriel-regulier', 'fr-g4-accord-gn', 'fr-g5-accord-sujet-verbe', 'fr-g3-pluriel-regulier'),
    'fr-g4-accord-adjectif':           _sk('fr-g3-feminin-regulier', 'fr-g4-accord-gn', 'fr-g5-accord-sujet-verbe', 'fr-g3-feminin-regulier'),
    'fr-g4-accord-gn':                 _sk('fr-g4-accord-adjectif', 'fr-g5-accord-sujet-verbe', 'fr-g6-accord-attribut-pp', 'fr-g4-accord-adjectif'),
    'fr-g5-accord-sujet-verbe':        _sk('fr-g4-accord-gn', 'fr-g6-accord-attribut-pp', None, 'fr-g3-personne-pronom'),
    'fr-g6-accord-attribut-pp':        _sk('fr-g5-accord-sujet-verbe', None, None, 'fr-g4-accord-adjectif'),
    # Classes progression
    'fr-g3-nom-commun-propre':         _sk(None, 'fr-g3-determinant', 'fr-g3-adjectif', None),
    'fr-g3-determinant':               _sk('fr-g3-nom-commun-propre', 'fr-g3-adjectif', 'fr-g4-noyau-gn', 'fr-g3-nom-commun-propre'),
    'fr-g3-adjectif':                  _sk('fr-g3-determinant', 'fr-g3-verbe-classe', 'fr-g4-noyau-gn', 'fr-g3-determinant'),
    'fr-g3-verbe-classe':              _sk('fr-g3-adjectif', 'fr-g4-pronom', 'fr-g5-adverbe-preposition', 'fr-g3-adjectif'),
    'fr-g4-pronom':                    _sk('fr-g3-verbe-classe', 'fr-g4-noyau-gn', 'fr-g5-adverbe-preposition', 'fr-g3-personne-pronom'),
    'fr-g4-noyau-gn':                  _sk('fr-g3-adjectif', 'fr-g5-adverbe-preposition', 'fr-g6-classer-mots-contexte', 'fr-g3-determinant'),
    'fr-g5-adverbe-preposition':       _sk('fr-g4-noyau-gn', 'fr-g5-conjonction-invariables', 'fr-g6-classer-mots-contexte', 'fr-g4-pronom'),
    'fr-g5-conjonction-invariables':   _sk('fr-g5-adverbe-preposition', 'fr-g6-classer-mots-contexte', None, 'fr-g5-adverbe-preposition'),
    'fr-g6-classer-mots-contexte':     _sk('fr-g5-conjonction-invariables', None, None, 'fr-g5-adverbe-preposition'),
    # Orthographe progression
    'fr-g3-accents':                   _sk(None, 'fr-g3-cedille-trema', 'fr-g4-homophones-a-et', None),
    'fr-g3-cedille-trema':             _sk('fr-g3-accents', 'fr-g3-lettres-muettes', 'fr-g4-consonnes-doubles', 'fr-g3-accents'),
    'fr-g3-lettres-muettes':           _sk('fr-g3-cedille-trema', 'fr-g4-consonnes-doubles', 'fr-g4-homophones-a-et', 'fr-g3-accents'),
    'fr-g4-homophones-a-et':           _sk('fr-g3-accents', 'fr-g5-homophones-son-on', 'fr-g6-homophones-avances', 'fr-g3-etre-avoir-present'),
    'fr-g4-consonnes-doubles':         _sk('fr-g3-lettres-muettes', 'fr-g5-apostrophe-trait-union', 'fr-g6-reviser-orthographe', 'fr-g3-lettres-muettes'),
    'fr-g5-homophones-son-on':         _sk('fr-g4-homophones-a-et', 'fr-g6-homophones-avances', 'fr-g6-reviser-orthographe', 'fr-g4-homophones-a-et'),
    'fr-g5-apostrophe-trait-union':    _sk('fr-g4-consonnes-doubles', 'fr-g6-reviser-orthographe', None, 'fr-g4-consonnes-doubles'),
    'fr-g6-homophones-avances':        _sk('fr-g5-homophones-son-on', 'fr-g6-reviser-orthographe', None, 'fr-g5-homophones-son-on'),
    'fr-g6-reviser-orthographe':       _sk('fr-g6-homophones-avances', None, None, 'fr-g5-homophones-son-on'),
}
