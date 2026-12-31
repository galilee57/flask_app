"""Public guided visits, shared content and search policy."""
import re
from html import unescape

import pytest

from app.realizations import public_search
from app.realizations.content import load_projects


@pytest.mark.parametrize('lang,video,lab', [
    ('fr', 'Voir la vidéo', 'Les projets du Lab'),
    ('en', 'Watch the video', 'Lab projects'),
])
def test_visits_and_assets(client, lang, video, lab):
    paths = ['/', '/decouverte', '/evaluation', '/approfondissement', '/lab',
             '/realisations', '/recherche', '/recherche?example=1']
    paths.extend(f'/evaluation/{n}' for n in range(2, 6))
    paths.extend(f'/approfondissement/{n}' for n in range(1, 4))
    client.get('/', query_string={'lang': lang})
    assets = set()
    for path in paths:
        response = client.get(path)
        assert response.status_code == 200, path
        html = response.get_data(as_text=True)
        assert f'<html lang="{lang}">' in html
        assert html.count('id="resume"') == 1
        assert html.count('role="tabpanel"') == 4
        assert '127.0.0.1' not in html
        assert '[i18n]' not in html
        if path == '/':
            assert video in html and '2 min' in html and '5 min' in html
        if path == '/lab':
            assert lab in html
        if path == '/decouverte':
            assert f'https://www.youtube-nocookie.com/embed/CJt6-u8rAiU?playsinline=1&amp;hl={lang}' in html
            assert 'href="https://youtu.be/CJt6-u8rAiU" target="_blank" rel="noopener"' in html
            assert ('Voir sur YouTube' if lang == 'fr' else 'Watch on YouTube') in html
            assert 'allowfullscreen' in html and 'href="/evaluation"' in html
            assert all(old not in html for old in ('voice.wav', 'discovery.js', '<canvas', 'video-text'))
        if path == '/evaluation/5':
            assert 'YouTube to Obsidian' in html and 'href="/approfondissement"' in html
        if path == '/approfondissement':
            choices = re.findall(r'class="visit-result block p-5" href="([^"]+)"', html)
            assert choices == ['/recherche', '/approfondissement/1', '/realisations', '/lab']
        assets.update(re.findall(r'(?:src|href)="(/(?:static|realizations/static)/[^"]+)"', html))
    for asset in assets:
        with client.head(unescape(asset)) as resource:
            assert resource.status_code == 200, asset


def test_catalogue_and_lab_destinations(client, app):
    catalogue = client.get('/realisations').get_data(as_text=True)
    public = [p for p in load_projects('fr') if p.get('published', True)]
    assert catalogue.count('data-keywords=') == len(public)
    assert 'href="/evaluation/5"' in catalogue
    lab = client.get('/lab').get_data(as_text=True)
    destinations = re.findall(r'class="visit-thumb" href="([^"]+)"', lab)
    assert len(destinations) == sum(bool(c.get('published')) for c in app.config['CARTES'])
    for path in destinations:
        page = client.get(path, follow_redirects=True)
        assert page.status_code == 200, path
        assert b'class="visit-bar"' in page.data, path
        assert b'id="openCV"' in page.data and b'id="theme"' in page.data, path
        assert b'Retour aux projets du Lab' in page.data, path
        assert b'mobileMenuBtn' not in page.data, path
    detail = client.get('/realizations/projects/p064?source=visits')
    assert b'href="/realisations"' in detail.data


@pytest.mark.parametrize('path', ['/evaluation/6', '/evaluation/0', '/approfondissement/4',
                                  '/recherche?example=999'])
def test_unknown_visit_steps(client, path):
    assert client.get(path).status_code == 404


def test_guided_search_uses_public_limits_and_all_origins(client, monkeypatch):
    assert client.post('/recherche', data={'query': 'Python'}).status_code == 503
    public_search.set_enabled(True)
    assert client.post('/recherche', data={'query': 'Python'},
                       headers={'Sec-Fetch-Site': 'cross-site'}).status_code == 403
    assert client.post('/recherche', data={'query': ' '}).status_code == 400
    calls = []
    monkeypatch.setattr(public_search, 'search', lambda query, lang: calls.append((query, lang)) or [])
    result = client.post('/recherche?lang=en', data={'query': 'industrial quality'})
    assert result.status_code == 200
    assert calls == [('industrial quality', 'en')]
    assert b'No relevant passage' in result.data
    assert 'no-store' in result.headers['Cache-Control']


@pytest.mark.parametrize('lang,back', [('fr', 'Retour aux réalisations'), ('en', 'Back to all work')])
def test_direct_pro_entry_shares_the_lab_layout(client, lang, back):
    html = client.get('/realizations/projects/e006', query_string={'lang': lang}).get_data(as_text=True)
    assert 'project-panel pro-project' in html
    assert 'class="visit-bar"' in html and 'mobileMenuBtn' not in html
    assert 'id="openCV"' in html and 'id="theme"' in html
    assert back in html and 'href="/realisations"' in html
    assert 'href="/recherche"' in html
    assert 'class="visit-thumb" href="/realizations/projects/p064' in html
    assert 'À relire' not in html and 'Awaiting review' not in html
