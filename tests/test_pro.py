import pytest


@pytest.mark.parametrize("language", ["fr", "en"])
def test_pro_shows_questions_but_no_projects_until_search(client, language):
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
    assert b'href="/realizations/projects/' not in idle.data

    results = client.get("/pro", query_string={"lang": language, "q": "P073"})
    assert results.status_code == 200
    assert b'id="pro-search-results"' in results.data
    assert b'/realizations/projects/p073' in results.data
    rows = results.data.split(b'id="pro-search-results"', 1)[1]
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
    response = client.post("/pro?lang=en", data={"query": "What AI solutions have you designed?"})
    assert response.status_code == 200
    assert b'id="semantic-query"' in response.data
    assert len(seen) == 1
    assert "P073" in seen[0][2]
    assert "PP015" not in seen[0][2]
