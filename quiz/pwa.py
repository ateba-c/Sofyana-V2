"""
pwa.py — what makes Sofyana an installable app: the web manifest, a service worker, an offline page, and the
Digital Asset Links file that lets the Android app (a Trusted Web Activity, see docs/android/README.md) open
sofyana.app full screen, without a browser address bar.

The service worker only caches static files and the offline page, never a page with a child's data.
"""
import json
import os

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_control

from .labels import resolve_lang

SW_VERSION = 'sofyana-sw-1'          # bump when the cached file list changes


@cache_control(max_age=3600, public=True)
def manifest(request):
    fr = resolve_lang(request) == 'fr'
    data = {
        'id': '/',
        'name': 'Sofyana',
        'short_name': 'Sofyana',
        'description': ('Des maths du primaire qui s’adaptent à ton enfant : exercices, jeux et compétitions.' if fr else
                        'Primary maths that adapts to your child: practice, games and competitions.'),
        'lang': 'fr' if fr else 'en',
        'start_url': '/?source=app',
        'scope': '/',
        'display': 'standalone',
        'orientation': 'any',
        'background_color': '#FFF7ED',
        'theme_color': '#F97316',
        'categories': ['education', 'kids'],
        'icons': [
            {'src': '/static/quiz/img/icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': '/static/quiz/img/icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
            {'src': '/static/quiz/img/icons/maskable-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'maskable'},
            {'src': '/static/quiz/img/icons/maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
        'shortcuts': [
            {'name': 'Jeux' if fr else 'Games', 'url': '/games/?source=app',
             'icons': [{'src': '/static/quiz/img/icons/icon-192.png', 'sizes': '192x192'}]},
            {'name': 'Progrès' if fr else 'Progress', 'url': '/progress/?source=app',
             'icons': [{'src': '/static/quiz/img/icons/icon-192.png', 'sizes': '192x192'}]},
        ],
    }
    return HttpResponse(json.dumps(data, ensure_ascii=False), content_type='application/manifest+json')


SERVICE_WORKER = """// Sofyana service worker (quiz/pwa.py). Static files: cache, then refresh. Pages: always the network,
// the offline page when there is none. Pages are never cached: they hold a child's data.
const CACHE = '%(version)s';
const PRECACHE = ['/offline/', '/static/quiz/img/icons/icon-192.png', '/static/quiz/img/favicon.svg'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.startsWith('/static/')) {
    e.respondWith(caches.open(CACHE).then(async (c) => {
      const hit = await c.match(req);
      const fresh = fetch(req).then((res) => { if (res.ok) c.put(req, res.clone()); return res; }).catch(() => hit);
      return hit || fresh;
    }));
  } else if (req.mode === 'navigate') {
    e.respondWith(fetch(req).catch(() => caches.match('/offline/')));
  }
});
"""


def service_worker(request):
    resp = HttpResponse(SERVICE_WORKER % {'version': SW_VERSION}, content_type='application/javascript')
    resp['Cache-Control'] = 'no-cache'
    resp['Service-Worker-Allowed'] = '/'
    return resp


def offline(request):
    return render(request, 'quiz/offline.html', {'lang': resolve_lang(request)})


def assetlinks(request):
    """Proves to Android that the Sofyana app may open this site full screen (Trusted Web Activity).
    Set SOFYANA_ANDROID_PACKAGE and SOFYANA_ANDROID_SHA256 (the app signing key fingerprints, comma separated,
    from Play Console → App integrity) in the server environment."""
    package = os.environ.get('SOFYANA_ANDROID_PACKAGE', 'app.sofyana.twa')
    prints = [p.strip() for p in os.environ.get('SOFYANA_ANDROID_SHA256', '').split(',') if p.strip()]
    data = [] if not prints else [{
        'relation': ['delegate_permission/common.handle_all_urls'],
        'target': {'namespace': 'android_app', 'package_name': package, 'sha256_cert_fingerprints': prints},
    }]
    return JsonResponse(data, safe=False)
