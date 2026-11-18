from django.utils import translation

from .labels import resolve_lang


class ActivateUILanguage:
    """Activate the sticky UI language (quiz.labels.resolve_lang) for every request,
    so Django's own formatting (dates, month and day names) matches the page language."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = resolve_lang(request)
        with translation.override(lang):
            response = self.get_response(request)
        return response
