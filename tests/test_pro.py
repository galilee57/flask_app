from types import SimpleNamespace

import re

import pytest


@pytest.mark.parametrize("language", ["fr", "en"])
def test_pro_shows_only_featured_projects_until_search(client, language):
    idle = client.get("/pro", query_string={"lang": language})
    assert idle.status_code == 200
    legacy = client.get("/realizations/", query_string={"lang": language}, follow_redirects=True)
    assert legacy.request.path == "/pro"
    assert b'id="semantic-query"' in legacy.data
    assert b'id="semantic-query"' in idle.data
    title = "Recherche augmentée par IA" if language == "fr" else "AI-augmented search"
    assert title in idle.get_data(as_text=True)
    assert idle.data.index(b'id="semantic-search"') < idle.data.index(b'id="pro-search"')
    assert b'id="pro-search-results"' not in idle.data
    assert idle.data.index(b'id="pro-search"') < idle.data.index(b'id="pro-featured"')
    links = re.findall(rb'href="/realizations/projects/([^"?]+)', idle.data)
    assert links == [b"p073", b"p055", b"p061", b"p065", b"p064", b"p067"]

    results = client.get("/pro", query_string={"lang": language, "q": "P073"})
    assert results.status_code == 200
    assert b'id="pro-search-results"' in results.data
    assert b'/realizations/projects/p073' in results.data
    rows = results.data.split(b'id="pro-search-results"', 1)[1].split(b'id="pro-featured"', 1)[0]
    assert b'<img' in rows
    assert b'loading="lazy"' in rows
    assert b'<p class="mt-1 text-sm leading-relaxed">' not in rows

    personal = client.get("/pro", query_string={"lang": language, "q": "PP015"})
    assert b'/realizations/projects/pp015' not in personal.data


def test_pro_rag_is_scoped_to_professional_entries(client, monkeypatch):
    from app.realizations import public_search

    public_search.set_enabled(True)
    seen = []

    def search(query, language, *, project_ids):
        seen.append((query, language, project_ids))
        return []

    monkeypatch.setattr(public_search, "search", search)
    response = client.post("/pro?lang=en", data={"query": "How did you use Flask?"})
    assert response.status_code == 200
    assert b'id="semantic-query"' in response.data
    assert len(seen) == 1
    assert "P073" in seen[0][2]
    assert "PP015" not in seen[0][2]


@pytest.mark.parametrize("language", ["fr", "en"])
def test_all_dropdown_questions_have_a_cited_answer(client, monkeypatch, language):
    from app.realizations import public_search

    public_search.set_enabled(True)
    monkeypatch.setattr(public_search, "time", SimpleNamespace(
        time=lambda: 1_800_000_005, monotonic=lambda: 100.0,
    ))
    monkeypatch.setattr(public_search, "search", lambda *args, **kwargs: [])
    monkeypatch.setattr(public_search, "write_summary", lambda *args: None)
    for _ in range(5):
        assert client.post("/pro", data={"query": "Flask"}).status_code == 200
    assert client.post("/pro", data={"query": "Flask"}).status_code == 429
    before = public_search.activity()[0].admitted

    def unexpected_call(*args, **kwargs):
        pytest.fail("A suggested question used the free-search quota or generation")

    monkeypatch.setattr(public_search, "admit", unexpected_call)
    monkeypatch.setattr(public_search, "write_summary", unexpected_call)
    response = client.get("/pro", query_string={"lang": language})
    html = response.get_data(as_text=True)
    dropdown = html.split('<select id="suggested-question"', 1)[1].split("</select>", 1)[0]
    assert dropdown.count("<option") == 11

    for labels, ids in public_search.PRO_QUESTIONS:
        response = client.post("/pro", query_string={"lang": language}, data={"query": labels[language]})
        assert response.status_code == 200
        assert b'id="search-summary"' in response.data
        assert b'id="search-reference-1"' in response.data
        for project_id in ids:
            assert (
                f"/realizations/projects/{project_id.lower()}".encode() in response.data
                or f"/pro?q={project_id}".encode() in response.data
            ), (language, project_id)

    assert public_search.activity()[0].admitted == before


def test_suggestions_cache_refreshes_and_respects_scope(app, monkeypatch):
    from app.realizations import public_search

    now = 100.0
    calls = []
    monkeypatch.setattr(public_search, "time", SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr(public_search, "public_documents", lambda: calls.append(now) or [])
    with app.test_request_context():
        public_search.suggested_sources("fr", {"P064"})
        now += 60
        public_search.suggested_sources("fr", {"P064"})
        assert calls == [100.0]
        public_search.suggested_sources("fr", set())
        assert calls == [100.0, 160.0]
        now += 240
        public_search.suggested_sources("fr", {"P064"})
        assert calls == [100.0, 160.0, 400.0]
