import re
from html import unescape

import pytest


@pytest.mark.parametrize(
    ("lang", "heading", "skill"),
    [
        ("fr", "J'aime résoudre des problèmes concrets en équipe.", "Qualité et procédés"),
        ("en", "I enjoy solving real problems with a team.", "Quality and process engineering"),
    ],
)
def test_about_links_to_four_localized_case_studies(client, lang, heading, skill):
    response = client.get(f"/about?lang={lang}")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert heading in unescape(html)
    assert "/static/images/about-parcours-anime.webp" in html
    assert "/static/images/about-parcours.webp" in html
    assert skill in html
    links = re.findall(r'href="(/realizations/projects/[^"]+)"', html)
    assert links == [
        f"/realizations/projects/{slug}?lang={lang}"
        for slug in ("p073", "p055", "p061", "p065")
    ]
    for link in links:
        case_study = client.get(link)
        assert case_study.status_code == 200
        assert f'<html lang="{lang}">' in case_study.get_data(as_text=True)
