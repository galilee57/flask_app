"""Contracts for the editable catalogue, reviewed studies and legacy entry points."""
from html.parser import HTMLParser
import re

import frontmatter
import pytest

from app.realizations import content


@pytest.fixture
def admin_client(client, app):
    from werkzeug.security import generate_password_hash

    app.config['ADMIN_PASSWORD_HASH'] = generate_password_hash('test-password')
    client.get('/admin')
    with client.session_transaction() as session:
        csrf = session['admin_csrf']
    response = client.post('/admin', data={
        'csrf_token': csrf, 'username': app.config['ADMIN_USERNAME'],
        'password': 'test-password',
    })
    assert response.status_code == 302
    return client


class Projects(HTMLParser):
    def __init__(self):
        super().__init__()
        self.visible = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article' and 'data-project' in attrs and 'hidden' not in attrs:
            self.visible.append(attrs)


@pytest.mark.parametrize('language', ['fr', 'en'])
def test_public_catalogue_includes_reviewed_studies(client, language):
    response = client.get('/realizations/', query_string={'lang': language, 'view': 'selection'})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert '/experiences' not in html
    assert 'href="/pro"' in html
    parser = Projects()
    parser.feed(html)
    assert len(parser.visible) == 3
    assert all(card['data-featured'] == 'true' for card in parser.visible)
    assert '/realizations/projects/pp001' in html
    assert '/realizations/projects/pp002' in html
    assert '/realizations/projects/pp019' in html
    assert '[i18n]' not in html
    assert '"Pro", "en": "Skills"' not in html


@pytest.mark.parametrize('language, heading', [
    ('fr', 'Relier mes compétences à des réalisations concrètes'),
    ('en', 'Connecting my skills to real projects'),
])
def test_catalogue_info_preserves_markdown_structure(client, language, heading):
    response = client.get('/realizations/', query_string={'lang': language, 'view': 'all'})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    dialog = html.split('id="realizations-info-dialog"', 1)[1].split('</script>', 1)[0]
    headings = re.findall(r'<h2 id="[^"]+">(.*?)</h2>', dialog)
    assert len(headings) == 4
    assert headings[0] == heading
    assert len(re.findall(r'<p>', dialog)) >= 4
    assert re.search(r'<ol>\s*<li>.*?</ol>', dialog, re.DOTALL)
    assert '<em>pooling</em>' in dialog


@pytest.mark.parametrize('query,expected', [
    ({'view': 'personal'}, 34),
    ({'view': 'professional'}, 68),
    ({'view': 'all'}, 102),
    ({'view': 'all', 'q': 'PP001'}, 1),
    ({'kind': 'experience', 'q': 'E004'}, 1),
    ({'kind': 'project', 'q': 'E004'}, 0),
    ({'kind': 'hobby', 'q': 'PP001'}, 1),
    ({'view': 'all', 'q': 'refractaires'}, 1),
    ({'view': 'professional', 'theme': 'image'}, 2),
    ({'view': 'all', 'q': '<script>missing</script>'}, 0),
])
def test_filters_work_without_javascript(admin_client, query, expected):
    response = admin_client.get('/realizations/', query_string=query)
    html = response.get_data(as_text=True)
    parser = Projects()
    parser.feed(html)
    assert len(parser.visible) == expected
    assert '<script>missing</script>' not in html


@pytest.mark.parametrize('slug', ['pp001', 'pp002'])
@pytest.mark.parametrize('language', ['fr', 'en'])
def test_case_study_preserves_markdown_sections_and_serves_media(admin_client, slug, language):
    response = admin_client.get(f'/realizations/projects/{slug}', query_string={'lang': language})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    source = next(project for project in content.load_projects(language) if project['slug'] == slug)
    assert source['title'] in html
    assert source['summary'] in html
    for heading in re.findall(r'^## (.+)$', source['body'], flags=re.M):
        assert heading.replace('&', '&amp;') in html
    for image in source['images']:
        url = f'/realizations/static/images/{image["file"]}'
        rendered = ('ouverture' in image['emplacements'] or any(
            block.get('image', {}).get('id') == image['id']
            for section in content.case_sections(source) for block in section['blocks']))
        assert (url in html) is rendered
        with admin_client.get(url) as resource:
            assert resource.status_code == 200
        if rendered:
            assert image['legende'].replace('&', '&amp;') in html
    assert 'controle-prive' not in html
    assert 'prompt:' not in html
    assert '/Users/' not in html


def test_unreviewed_or_unknown_case_has_no_detail_route(admin_client):
    for slug in ['d01', 'd02', 'pp018', 'missing', '..%2F..%2FREADME']:
        assert admin_client.get(f'/realizations/projects/{slug}').status_code == 404


def test_markdown_edits_update_cards_and_case_without_restart(admin_client, tmp_path, monkeypatch):
    source = content.CONTENT_DIR / 'pp002.fr.md'
    post = frontmatter.load(source)
    post['display_version'] = 'long'
    post['title'] = 'Titre relu depuis Markdown'
    post['summary'] = 'Résumé modifié sans changer un template.'
    post['skills'] = ['agentic_ai']
    post['year'] = 2030
    post.content += '\n\n## Une section ajoutée\n\nUn nouveau paragraphe éditorial.\n'
    (tmp_path / source.name).write_text(frontmatter.dumps(post), encoding='utf-8')
    (tmp_path / 'skills.yml').write_text((content.CONTENT_DIR / 'skills.yml').read_text(), encoding='utf-8')
    monkeypatch.setattr(content, 'CONTENT_DIR', tmp_path)
    for path in ['/realizations/?view=all', '/realizations/projects/pp002']:
        html = admin_client.get(path).get_data(as_text=True)
        assert post['title'] in html
        assert post['summary'] in html
    catalogue = admin_client.get('/realizations/?view=all').get_data(as_text=True)
    assert 'data-skills="agentic_ai"' in catalogue
    assert 'data-year="2030"' in catalogue
    assert 'IA agentique' in catalogue
    html = admin_client.get('/realizations/projects/pp002').get_data(as_text=True)
    assert 'Une section ajoutée' in html
    assert 'Un nouveau paragraphe éditorial.' in html


def test_every_project_is_available_in_both_interfaces():
    for language in ['fr', 'en']:
        projects = content.load_projects(language)
        assert len(projects) == 102
        assert len({project['id'] for project in projects}) == 102
        for project in projects:
            assert project['title']
            assert isinstance(project['summary'], str)
            assert set(project['themes']) <= set(content.THEMES)
            assert project['origin'] in {'personal', 'professional'}


def test_shared_theme_fonts_are_available(admin_client):
    for font in ['EBGaramond-VariableFont_wght.ttf',
                 'EBGaramond-Italic-VariableFont_wght.ttf',
                 'Roboto-VariableFont_wght.ttf',
                 'Roboto-Italic-VariableFont_wght.ttf']:
        with admin_client.get('/static/fonts/' + font) as response:
            assert response.status_code == 200
            assert len(response.data) > 10000


@pytest.mark.parametrize('language,label', [('fr', 'réalisations'), ('en', 'entries')])
def test_pro_navigation_opens_public_catalogue(client, language, label):
    html = client.get('/', query_string={'lang': language}).get_data(as_text=True)
    assert re.search(r'<a href="/realisations"[^>]*>\s*\d+ ' + label + r'\s*</a>', html)

    response = client.get('/experiences_menu', query_string={'lang': language}, follow_redirects=True)
    assert response.request.path == '/pro'
    assert response.status_code == 200
    assert f'<html lang="{language}">' in response.get_data(as_text=True)
    assert b'id="pro-search"' in response.data


@pytest.mark.parametrize('path', [
    '/experiences_menu', '/experiences', '/experiences/', '/experiences/big_data',
    '/experiences/machine_learning', '/experiences/power_platform',
    '/experiences/web_design', '/experiences/deep_learning', '/experiences/fablab',
    '/experiences/fablab/',
])
@pytest.mark.parametrize('language', [None, 'fr', 'en'])
def test_legacy_experiences_redirect_to_pro(client, path, language):
    query = {'lang': language} if language else {}
    response = client.get(path, query_string=query)
    assert response.status_code == 301
    assert response.location == (f'/pro?lang={language}' if language else '/pro')


def test_unknown_experience_is_not_redirected(client):
    assert client.get('/experiences/unknown').status_code == 404


@pytest.mark.parametrize('path', [
    '/realizations/projects/pp001',
    '/realizations/projects/pp002',
    '/realizations/static/images/imported/pp001-lobservation-images-planetaires/jupiter.png',
    '/realizations/static/js/realizations.js',
])
def test_projects_and_assets_are_public(client, path):
    with client.get(path) as response:
        assert response.status_code == 200
        assert 'X-Robots-Tag' not in response.headers


def test_catalogue_works_after_admin_session_expires(admin_client):
    import time

    response = admin_client.get('/realizations/?view=all')
    assert response.headers['Cache-Control'] == 'private, no-store'
    assert response.headers['X-Robots-Tag'] == 'noindex, nofollow'
    assert b'/admin/llm' in response.data
    assert 'Aperçu projets' not in response.get_data(as_text=True)
    with admin_client.session_transaction() as session:
        session['admin_until'] = time.time() - 1
    response = admin_client.get('/realizations/?view=all')
    assert response.status_code == 200
    assert b'/admin/llm' not in response.data


def test_imported_case_uses_translated_english_source(admin_client):
    response = admin_client.get('/realizations/projects/p035', query_string={'lang': 'en'})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    source = next(project for project in content.load_projects('en') if project['slug'] == 'p035')
    assert 'French source text.' not in html
    assert 'data-kind="project">Project</span>' in html
    assert 'Professional background' not in html
    assert source['title'] in html


def test_imported_studies_have_visible_sections_and_local_media():
    projects = [p for p in content.load_projects('fr') if p['detail']]
    assert len(projects) == 99
    for project in projects:
        sections = content.case_sections(project)
        assert any(block.get('html') for section in sections for block in section['blocks'])
        placed = {block['image']['id'] for section in sections for block in section['blocks']
                  if 'image' in block}
        for image in project['images']:
            assert ('ouverture' in image['emplacements'] or image['id'] in placed
                    or ('galerie' in image['emplacements'] and image['file'].endswith('.svg')))
            assert (content.CONTENT_DIR.parents[3] / 'realizations/static/images' / image['file']).is_file()


def test_skill_metadata_and_years_support_the_future_map():
    import yaml

    registry = yaml.safe_load((content.CONTENT_DIR / 'skills.yml').read_text())
    for language in ('fr', 'en'):
        projects = content.load_projects(language)
        assert projects[-1]['id'] == 'PP020'
        for project in projects:
            assert 'tools' not in project
            assert project['skills']
            assert len(project['skills']) == len(set(project['skills']))
            assert set(project['skills']) <= set(registry)
            assert project['skill_labels'] == [registry[key][language] for key in project['skills']]
            assert project['year'] is None or type(project['year']) is int


@pytest.mark.parametrize('language,heading', [
    ('fr', 'Compétences mobilisées'), ('en', 'Skills used'),
])
def test_rust_case_has_translated_skills(admin_client, language, heading):
    projects = content.load_projects(language)
    project = next(item for item in projects if item['id'] == 'PP020')
    assert project['year'] == 2026
    response = admin_client.get('/realizations/projects/pp020', query_string={'lang': language})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert heading in html
    source = frontmatter.load(content.CONTENT_DIR / f'pp020.{language}.md')
    assert all(term in source.content for term in ('Rust', 'Codex', 'Ollama', 'OpenAI'))
    assert all(label in html for label in project['skill_labels'])


@pytest.mark.parametrize('language', ['fr', 'en'])
def test_display_tag_selects_short_content_without_long_text_or_images(admin_client, tmp_path, monkeypatch, language):
    import yaml

    (tmp_path / 'skills.yml').write_text((content.CONTENT_DIR / 'skills.yml').read_text())
    canonical = dict(id='PP900', title='PRIVATE LONG TITLE', summary='PRIVATE LONG SUMMARY',
                     origin='personal', themes=['apps'], skills=['software_development'],
                     year=2026, featured=False, detail=True, display_version='short',
                     related_ids=['PP901'], images=[{
                         'id': 'private', 'file': 'private-image.jpg',
                         'alt': 'PRIVATE ALT', 'legende': 'PRIVATE CAPTION',
                         'emplacements': ['ouverture'],
                     }])
    for lang in ['fr', 'en']:
        (tmp_path / f'case.{lang}.md').write_text(frontmatter.dumps(
            frontmatter.Post('# PRIVATE LONG TITLE\n\n## Private details\n\nPRIVATE LONG BODY', **canonical)))
        short = dict(id='PP900', title='Short title '+lang, summary='Short summary '+lang,
                     images=[], related_ids=[])
        (tmp_path / f'case.short.{lang}.md').write_text(frontmatter.dumps(
            frontmatter.Post('## Brief overview\n\nSelected short text '+lang, **short)))
    monkeypatch.setattr(content, 'CONTENT_DIR', tmp_path)
    for route in ['/realizations/', '/realizations/projects/case']:
        response = admin_client.get(route, query_string={'lang': language, 'version': 'long', 'view': 'all'})
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert 'Short title '+language in html
        assert 'PRIVATE' not in html
        assert 'private-image.jpg' not in html
        assert 'data-display-version="short"' in html
    french = frontmatter.load(tmp_path / 'case.fr.md')
    french['display_version'] = 'long'
    (tmp_path / 'case.fr.md').write_text(frontmatter.dumps(french))
    html = admin_client.get('/realizations/projects/case', query_string={'lang': language}).get_data(as_text=True)
    assert 'PRIVATE LONG BODY' in html
    assert 'Selected short text' not in html


def test_missing_short_content_does_not_reveal_the_long_version(tmp_path, monkeypatch):
    (tmp_path / 'skills.yml').write_text('{}')
    post = frontmatter.Post('PRIVATE BODY', id='PP900', title='PRIVATE TITLE',
                            summary='', origin='personal', themes=['apps'], skills=[],
                            year=None, featured=False, detail=True, images=[],
                            display_version='short')
    (tmp_path / 'case.fr.md').write_text(frontmatter.dumps(post))
    monkeypatch.setattr(content, 'CONTENT_DIR', tmp_path)
    with pytest.raises(ValueError, match='missing short source'):
        content.load_projects('fr')


def test_all_projects_have_complete_long_and_short_language_sources():
    paths = [path for path in content.CONTENT_DIR.glob('*.fr.md') if '.short.' not in path.name]
    assert len(paths) == 102
    for path in paths:
        french = frontmatter.load(path)
        slug = path.name.removesuffix('.fr.md')
        english = frontmatter.load(content.CONTENT_DIR / (slug + '.en.md'))
        assert english['id'] == french['id']
        assert french['display_version'] in {'long', 'short'}
        assert len(english['images']) == len(french['images'])
        assert {image['file'] for image in english['images']} == {image['file'] for image in french['images']}
        for language in ('fr', 'en'):
            short = frontmatter.load(content.CONTENT_DIR / (slug + '.short.' + language + '.md'))
            assert short['title'] and short['summary']
            assert isinstance(short['images'], list)
            assert isinstance(short['related_ids'], list)
            assert len(short.content.split()) <= 300
        if french.content:
            assert len(english.content.split()) >= .72 * len(french.content.split())
            assert re.findall(r'^#{1,6}(?= )', english.content, flags=re.M) == re.findall(r'^#{1,6}(?= )', french.content, flags=re.M)



def test_introductory_paragraphs_before_first_section_are_preserved():
    project = dict(body="# Project\n\nIntroductory paragraph.\n\n## Results\n\nA result.",
                   images=[], language="en")
    sections = content.case_sections(project)
    assert "Introductory paragraph." in sections[0]["blocks"][0]["html"]
    assert sections[1]["title"] == "Results"


@pytest.mark.parametrize('language,title', [('fr', 'Galerie du projet'), ('en', 'Project gallery')])
@pytest.mark.parametrize('extra_file,visible', [
    (None, False), ('cover.jpg', False), ('references.svg', False), ('photo.jpg', True),
    ('illustration.webp', True),
])
def test_gallery_requires_a_distinct_additional_raster_image(language, title, extra_file, visible):
    images = [dict(id='cover', file='cover.jpg', emplacements=['ouverture'])]
    if extra_file:
        images.append(dict(id='extra', file=extra_file, emplacements=['galerie']))
    project = dict(language=language, images=images,
                   body=f'## Context\n\nProject context.\n\n## {title}\n\nGallery introduction.')
    sections = content.case_sections(project)
    assert any(section['title'] == title for section in sections) is visible
    assert sections[0]['title'] == 'Context'


@pytest.mark.parametrize('language', ['fr', 'en'])
def test_responsive_images_are_public(client, language):
    import json

    manifest = json.loads(content.IMAGE_MANIFEST.read_text())
    project = next(p for p in content.load_projects(language) if p['id'] == 'PP020')
    image = project['images'][0]
    variants = manifest[image['file']]['variants']
    assert [variant['width'] for variant in variants] == [320, 640, 960, 1440]
    url = '/realizations/static/images/' + variants[1]['file']
    with client.get(url) as response:
        assert response.status_code == 200
        assert response.mimetype == 'image/webp'
    html = client.get('/realizations/', query_string={'lang': language, 'view': 'all'}).get_data(as_text=True)
    assert 'type="image/webp"' in html
    assert url in html
    assert 'decoding="async"' in html
    assert '960w' in html
    assert '1440w' not in html  # Cards never request full-size detail variants.


@pytest.mark.parametrize('lang,label', [('fr', 'Formation'), ('en', 'Education')])
def test_education_filter_and_detail(admin_client, lang, label):
    page = admin_client.get('/realizations/', query_string={'kind': 'education', 'lang': lang})
    parser = Projects()
    parser.feed(page.get_data(as_text=True))
    assert len(parser.visible) == 17
    assert all(row['data-kind'] == 'education' for row in parser.visible)
    expected = ['F001', 'F002', 'PP014', 'F003', 'F012', 'F014', 'F015', 'F004', 'F005',
                'F007', 'F008', 'F011', 'F016', 'F009', 'F010', 'F013', 'F006']
    assert [row['data-search'].split()[0] for row in parser.visible] == expected
    for slug in ('f001', 'f002'):
        html = admin_client.get('/realizations/projects/' + slug, query_string={'lang': lang}).get_data(as_text=True)
        assert label in html
        assert 'Arts et Métiers' in html or 'Maintenance' in html


@pytest.mark.parametrize('old,new', [
    ('formation-arts-et-metiers', 'f001'),
    ('formation-management-maintenance', 'f002'),
    ('p017', 'e001'), ('p021', 'e002'), ('p025', 'e003'), ('p030', 'e004'),
])
def test_renamed_education_links_redirect_for_admin(admin_client, old, new):
    response = admin_client.get('/realizations/projects/' + old, query_string={'lang': 'en'})
    assert response.status_code == 302
    assert response.location == '/realizations/projects/' + new + '?lang=en'


@pytest.mark.parametrize('slug,period,related', [
    ('e005', '2016–2021', ('p035', 'p037', 'p039')),
    ('e006', 'Depuis 2022', ('p052', 'p063', 'p064')),
])
def test_manager_experiences_link_to_related_projects(admin_client, slug, period, related):
    page = admin_client.get('/realizations/projects/' + slug, query_string={'lang': 'fr'})
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert 'data-kind="experience">Expérience</span>' in html
    assert 'Parcours professionnel' not in html
    assert period in html
    for project in related:
        assert '/realizations/projects/' + project in html
