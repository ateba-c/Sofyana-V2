import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

# Children's browsers must not call other companies' servers: no CDN scripts, styles or fonts.
_EXTERNAL = re.compile(r'<(?:script|link|img|iframe)[^>]+(?:src|href)=["\']https?://', re.I)


class NoThirdPartyAssetsTests(SimpleTestCase):
    def test_templates_load_nothing_from_other_hosts(self):
        offenders = []
        for d in ('quiz/templates', 'qastudio/templates'):
            for f in Path(settings.BASE_DIR, d).rglob('*.html'):
                for m in _EXTERNAL.finditer(f.read_text(encoding='utf-8')):
                    offenders.append(f'{f.relative_to(settings.BASE_DIR)}: {m.group(0)[:80]}')
        self.assertEqual(offenders, [])

    def test_vendored_assets_exist(self):
        static = Path(settings.BASE_DIR, 'quiz/static/quiz')
        for rel in ('css/tw-app.css', 'css/tw-landing.css', 'css/tw-studio.css', 'vendor/fonts.css',
                    'vendor/alpine-3.17.5.min.js', 'vendor/htmx-1.9.12.min.js'):
            self.assertTrue((static / rel).stat().st_size > 1000, rel)
