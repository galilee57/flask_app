import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


def test_search_disabled_and_limited(app, client, monkeypatch):
    from app.realizations import public_search

    monkeypatch.setattr(public_search, "time", SimpleNamespace(time=lambda: 1_800_000_005))

    search = Mock(return_value=[])
    monkeypatch.setattr(public_search, "search", search)
    url = "/realizations/search?lang=fr"
    assert client.post(url, data={"query": "Python"}).status_code == 503
    search.assert_not_called()
    public_search.set_enabled(True)
    for _ in range(5):
        assert client.post(url, data={"query": "Python"}).status_code == 200
    assert client.post(url, data={"query": "Python"}).status_code == 429
    assert search.call_count == 5


def test_quota_alert_and_manual_block(app, monkeypatch):
    from app.realizations import public_search

    monkeypatch.setattr(public_search, "time", SimpleNamespace(time=lambda: 1_800_000_005))

    public_search.set_enabled(True)
    for _ in range(5):
        assert public_search.admit("192.0.2.1") == "accepted"
    for _ in range(5):
        assert public_search.admit("192.0.2.1") == "quota"
    row, = public_search.activity()
    assert row.refused == 5
    assert row.first_refusal
    send = Mock()
    monkeypatch.setattr(public_search, "send_alert", send)
    assert public_search.deliver_alerts() == 1
    assert public_search.deliver_alerts() == 0
    send.assert_called_once()
    public_search.set_blocked("192.0.2.1", True)
    assert public_search.admit("192.0.2.1") == "blocked"


def test_public_search_returns_only_current_public_excerpts(app, monkeypatch, tmp_path):
    import numpy as np
    import pytest
    from app.core import rag
    from app.realizations import public_search

    def documents(language):
        common = {"project_id": "P1", "slug": "one", "title": "Python",
                  "language": language, "summary": "Python et maintenance",
                  "skills": {}, "kind": "project", "kind_label": "Project"}
        yield {**common, "source": "case", "body": "Python pour la maintenance industrielle."}
        yield {**common, "source": "catalogue", "project_id": "P2", "slug": "two",
               "body": "Récit non publié"}

    monkeypatch.setattr(rag, "realization_documents", documents)
    embed = Mock(side_effect=lambda texts: np.array([[1.0, 0.0] for _ in texts]))
    monkeypatch.setattr(rag, "embed", embed)
    generate = Mock(side_effect=AssertionError("Generation must stay private"))
    monkeypatch.setattr(rag, "complete_text", generate)
    app.config["PRO_SEARCH_INDEX_PATH"] = str(tmp_path / "public.json")

    result = app.test_cli_runner().invoke(args=["pro-search-index"])
    assert result.exit_code == 0, result.output
    assert "Récit non publié" not in (tmp_path / "public.json").read_text()
    embed.reset_mock()
    with app.test_request_context():
        assert public_search.search("Quelle est la capitale de la France ?", "fr") == []
        embed.assert_not_called()
        sources = public_search.search("Quels projets utilisent Python ?", "fr")
        assert sources and any("maintenance industrielle" in source["text"] for source in sources)
        assert any(source["url"].startswith("/realizations/projects/one") for source in sources)
        skills_sources = public_search.search("Quelles compétences en Python ont été développées ?", "fr")
        assert any("maintenance industrielle" in source["text"] for source in skills_sources)
        monkeypatch.setattr(rag, "realization_documents", lambda lang: iter(()))
        with pytest.raises(rag.RagError, match="index"):
            public_search.search("Python", "fr")
    generate.assert_not_called()


def test_admin_controls_require_session_csrf_and_token(app, client, admin_headers):
    from werkzeug.security import generate_password_hash

    app.config["ADMIN_PASSWORD_HASH"] = generate_password_hash("local-test")
    url = "/admin/pro-search?lang=en"
    assert client.get(url).status_code == 302
    assert client.post(url, data={"action": "enable"}, headers=admin_headers).status_code == 403
    client.get("/admin")
    with client.session_transaction() as session:
        login_csrf = session["admin_csrf"]
    assert client.post("/admin", data={"username": app.config["ADMIN_USERNAME"],
                                      "password": "local-test", "csrf_token": login_csrf}).status_code == 302
    assert b"PRO search activity" in client.get(url).data
    with client.session_transaction() as session:
        csrf = session["admin_csrf"]

    assert client.post(url, data={"action": "enable"}, headers=admin_headers).status_code == 400
    assert client.post(url, data={"action": "enable", "csrf_token": csrf}).status_code == 403
    assert client.post(url, data={"action": "enable", "csrf_token": csrf},
                       headers=admin_headers).status_code == 303
    assert client.post(url, data={"action": "block", "address": "127.0.0.1", "csrf_token": csrf},
                       headers=admin_headers).status_code == 303
    assert client.post("/realizations/search", data={"query": "Python"}).status_code == 403
    assert client.post(url, data={"action": "unblock", "address": "127.0.0.1", "csrf_token": csrf},
                       headers=admin_headers).status_code == 303
    assert client.post(url, data={"action": "disable", "csrf_token": csrf},
                       headers=admin_headers).status_code == 303
    assert client.get("/realizations/?view=all").status_code == 200
    assert client.post("/realizations/search", data={"query": "Python"}).status_code == 503


def test_proxy_ip_is_opt_in_and_normalized(app):
    import pytest
    from app.realizations import public_search

    with app.test_request_context(headers={"X-Real-IP": "::ffff:192.0.2.1"},
                                  environ_base={"REMOTE_ADDR": "198.51.100.1"}):
        assert public_search.visitor_ip() == "198.51.100.1"
        app.config["PRO_SEARCH_TRUST_RAILWAY_PROXY"] = True
        assert public_search.visitor_ip() == "192.0.2.1"
    with app.test_request_context(headers={"X-Real-IP": "192.0.2.1, 198.51.100.1"}):
        with pytest.raises(ValueError):
            public_search.visitor_ip()


def test_mail_payload_excludes_ip_and_query(app, monkeypatch):
    from app.realizations import public_search

    post = Mock(return_value=SimpleNamespace(status_code=202))
    monkeypatch.setattr(public_search.requests, "post", post)
    app.config.update(PRO_SEARCH_MAIL_KEY="fake-key", PRO_SEARCH_MAIL_FROM="pro@example.test",
                      PRO_SEARCH_MAIL_TO="admin@example.test",
                      PRO_SEARCH_ADMIN_URL="https://example.test/admin/pro-search")
    public_search.send_alert("alert-id")

    _, outgoing = post.call_args
    assert outgoing["headers"]["Idempotency-Key"] == "pro-search-alert-id"
    assert outgoing["json"]["to"] == ["admin@example.test"]
    assert outgoing["json"]["text"].endswith(app.config["PRO_SEARCH_ADMIN_URL"])
    assert "192.0.2.1" not in outgoing["json"]["text"]
    assert outgoing["allow_redirects"] is False


def test_summary_precedes_references_and_stays_within_word_limit(app, client, monkeypatch):
    from app.realizations import public_search

    passage = "Python " + "maintenance " * 480 + "industrielle."
    results = [{"title": "Atelier", "text": passage, "url": "/realizations/projects/p001"},
               {"title": "Autre fiche", "text": passage, "url": "/realizations/projects/p002"}]
    monkeypatch.setattr(public_search, "search", Mock(return_value=results))
    public_search.set_enabled(True)

    response = client.post("/realizations/search?lang=fr", data={"query": "Python"})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert html.index('id="search-summary"') < html.index('id="search-references"')
    assert "Extraits pertinents" in html
    assert 'href="#search-reference-1"' in html

    summary = public_search.summarize_results("Python", results)
    assert len(summary) == 1
    assert 0 < len(summary[0]["text"].split()) <= 400


@pytest.mark.parametrize("provider,endpoint,model", [
    ("openai", "https://api.openai.com/v1/chat/completions", "summary-test-model"),
    ("local", "http://127.0.0.1:8081/v1/chat/completions", "lfm3-1.7b"),
])
def test_constructed_summary_requires_valid_references_and_bounded_output(
    app, monkeypatch, provider, endpoint, model,
):
    from app.realizations import public_search

    app.config.update(LLM_PROVIDER=provider, OPENAI_API_KEY="test-key",
                      OPENAI_MODEL="summary-test-model")
    answer = Mock()
    response = Mock(status_code=200)
    response.json.side_effect = lambda: {"choices": [{"message": {"content": answer()}}]}
    post = Mock(return_value=response)
    monkeypatch.setattr(public_search.requests, "post", post)
    sources = [{"title": "Atelier", "kind_label": "Projet", "text": "Python automatise les mesures."}]
    assert public_search.write_summary("Capitale", [], "fr") is None
    post.assert_not_called()
    answer.return_value = json.dumps({"paragraphs": [
        {"text": "Python sert à automatiser les mesures.", "references": [1, 1]},
    ]})
    assert public_search.write_summary("Python", sources, "fr") == [
        [("Python sert à automatiser les mesures. ", None), ("", 1)]
    ]
    assert post.call_args.args == (endpoint,)
    assert post.call_args.kwargs["json"]["model"] == model
    assert post.call_args.kwargs["json"]["max_completion_tokens"] == 650
    assert post.call_args.kwargs["headers"].get("Authorization") == (
        "Bearer test-key" if provider == "openai" else None
    )
    assert post.call_args.kwargs["json"]["response_format"]["type"] == "json_schema"
    for text, references in (("Long " * 401, [1]), ("Référence inconnue", [2]), ("Sans référence", [])):
        answer.return_value = json.dumps({"paragraphs": [{"text": text, "references": references}]})
        assert public_search.write_summary("Python", sources, "fr") is None


@pytest.mark.parametrize("language, reset_label, fold_label, unfold_label", [
    ("fr", "Réinitialiser la recherche", "Replier", "Déplier"),
    ("en", "Reset search", "Collapse", "Expand"),
])
def test_search_panel_can_be_folded_and_reset_without_a_new_search(
    app, client, monkeypatch, language, reset_label, fold_label, unfold_label,
):
    from app.realizations import public_search

    public_search.set_enabled(True)
    search = Mock(return_value=[{"title": "Atelier", "text": "Python automatise les mesures.",
                                 "url": "/realizations/projects/p001"}])
    monkeypatch.setattr(public_search, "search", search)
    response = client.post(f"/realizations/search?lang={language}", data={"query": "Python"})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert '<details id="semantic-search" open' in html
    assert fold_label in html and unfold_label in html
    reset_url = f"/realizations/?view=all&lang={language}#semantic-search"
    escaped_reset_url = reset_url.replace("&", "&amp;")
    assert f'href="{escaped_reset_url}"' in html
    assert reset_label in html
    assert 'id="search-summary"' in html

    cleared = client.get(reset_url).get_data(as_text=True)
    assert 'value="Python"' not in cleared
    assert 'id="search-summary"' not in cleared
    search.assert_called_once_with("Python", language)


@pytest.mark.parametrize("language, query, expected_kind", [
    ("fr", "Quels compétences sont développées ?", None),
    ("en", "What skills have been developed?", None),
    ("fr", "Quelles formations techniques ont été obtenues ?", "education"),
    ("en", "What technical training was completed?", "education"),
    ("fr", "Quelles expériences professionnelles a-t-il ?", "experience"),
    ("en", "What are his hobbies?", "hobby"),
])
def test_overview_uses_public_catalogue_metadata(app, language, query, expected_kind, monkeypatch):
    from app.core import rag
    from app.realizations import public_search

    embed = Mock(side_effect=AssertionError("An overview can use catalogue metadata directly"))
    monkeypatch.setattr(rag, "embed", embed)
    with app.test_request_context():
        sources = public_search.search(query, language)
    assert sources and all(row["url"].startswith("/realizations/") for row in sources)
    if expected_kind:
        assert all(row["kind"] == expected_kind for row in sources)
    if expected_kind == "education":
        assert {"F001", "F003", "F014"} <= {row["project_id"] for row in sources}
        assert not {"F004", "F006", "PP014"} & {row["project_id"] for row in sources}
    if expected_kind is None:
        assert len({row["kind"] for row in sources}) == 4
        assert all(row["skills"] for row in sources)
    embed.assert_not_called()


@pytest.mark.parametrize("query,language", [
    ("Quelles sont les compétences nécessaires pour coloniser Mars ?", "fr"),
    ("What is the capital of Germany?", "en"),
])
def test_overview_vocabulary_does_not_admit_unrelated_questions(app, query, language, monkeypatch):
    from app.core import rag
    from app.realizations import public_search

    monkeypatch.setattr(rag, "load_passage_index", Mock(return_value=([], None)))
    embed = Mock(side_effect=AssertionError("No matching public source"))
    monkeypatch.setattr(rag, "embed", embed)
    assert public_search.search(query, language) == []
    embed.assert_not_called()


@pytest.mark.parametrize("language, query", [
    ("fr", "Quelles sont les compétences en rapport avec la psychologie ?"),
    ("en", "What skills are related to psychology?"),
])
def test_psychology_questions_find_the_public_degree(app, language, query, monkeypatch):
    import numpy as np

    from app.core import rag
    from app.realizations import public_search

    degree = next(document for document in public_search.public_documents()
                  if document["project_id"] == "PP014" and document["language"] == language)
    chunks = list(rag.project_passages(degree))
    vectors = np.ones((len(chunks), 1))
    monkeypatch.setattr(rag, "load_passage_index", Mock(return_value=(chunks, vectors)))
    monkeypatch.setattr(rag, "embed", Mock(return_value=np.ones((1, 1))))

    with app.test_request_context():
        sources = public_search.search(query, language)
    assert any(source["project_id"] == "PP014" and source["kind"] == "education" for source in sources)


@pytest.mark.parametrize("language, query", [
    ("fr", "combien de projets de nettoyage ?"),
    ("en", "how many cleaning projects?"),
])
def test_count_question_counts_distinct_public_entries(app, client, language, query, monkeypatch):
    from app.core import rag
    from app.realizations import public_search

    public_search.set_enabled(True)
    embed = Mock(side_effect=AssertionError("Exact counts do not need embeddings"))
    monkeypatch.setattr(rag, "embed", embed)
    response = client.post(f"/realizations/search?lang={language}", data={"query": query})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'id="search-match-count"' in html
    assert "/realizations/projects/p015" in html
    assert "/realizations/projects/p060" in html
    embed.assert_not_called()


@pytest.mark.parametrize(("language", "question", "title"), [
    ("fr", "Quelles solutions d’IA as-tu conçues ?", "Documenter un système avec des agents IA"),
    ("en", "What AI solutions have you designed?", "Documenting a legacy system with AI agents"),
    ("fr", "Quelle est ton expérience en data engineering ?", "Ingénierie des données avec PySpark"),
    ("en", "What is your experience in data engineering?", "Data engineering with PySpark"),
    ("fr", "Comment as-tu piloté des transformations digitales ?", "Transformation numérique multisite"),
    ("en", "How have you led digital transformation?", "Leading digital transformations across sites"),
])
def test_suggestion_retrieves_relevant_professional_source(app, monkeypatch, tmp_path, language, question, title):
    import numpy as np
    from app.core import rag
    from app.realizations import public_search

    def documents(lang):
        if lang == language:
            entry = {
                "project_id": "P065", "slug": "p065", "title": title,
                "language": lang, "summary": title, "body": "",
                "source": "case", "kind": "project", "kind_label": "Project",
                "skills": {},
            }
            yield entry
            yield {**entry, "project_id": "PP015", "slug": "pp015"}
            yield {**entry, "project_id": "P001", "slug": "p001",
                   "title": "Maintenance", "summary": "Industrial maintenance"}

    monkeypatch.setattr(rag, "realization_documents", documents)
    monkeypatch.setattr(rag, "embed", lambda texts: np.array([[1.0, 0.0] for _ in texts]))
    app.config["PRO_SEARCH_INDEX_PATH"] = str(tmp_path / "public.json")

    result = app.test_cli_runner().invoke(args=["pro-search-index"])
    assert result.exit_code == 0, result.output
    with app.test_request_context():
        sources = public_search.search(question, language, project_ids={"P065", "P001"})
    assert [source["project_id"] for source in sources] == ["P065"]
