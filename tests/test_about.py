import re

import pytest


@pytest.mark.parametrize(
    ("lang", "label"),
    [
        ("fr", "Découvrir mes réalisations professionnelles"),
        ("en", "Explore my professional projects"),
    ],
)
def test_about_links_to_pro_without_project_cards(client, lang, label):
    response = client.get(f"/about?lang={lang}")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    links = re.findall(r'<a href="(/pro)"[^>]*>\s*([^<]+?)\s*</a>', html)
    assert links.count(("/pro", label)) == 1
    assert 'href="/realizations/projects/' not in html

    pro = client.get("/pro", follow_redirects=True)
    assert pro.status_code == 200
    assert pro.request.path == "/pro"
    assert f'<html lang="{lang}">' in pro.get_data(as_text=True)
