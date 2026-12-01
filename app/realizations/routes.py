"""Public catalogue and case-study pages."""
from flask import abort, g, make_response, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from app.core.rag import RagError
from app.extensions import db

from . import bp, public_search
from .content import THEMES, case_sections, catalogue_context, load_projects


LEGACY_SLUGS = {
    "formation-arts-et-metiers": "f001",
    "formation-management-maintenance": "f002",
    "p017": "e001",
    "p021": "e002",
    "p025": "e003",
    "p030": "e004",
    "p020": "e007",
}


@bp.route("/")
def preview():
    try:
        search_enabled = public_search.enabled()
    except SQLAlchemyError:
        db.session.rollback()
        search_enabled = False
    return render_catalogue(search_enabled=search_enabled)


def render_catalogue(**search_context):
    return render_template("realizations/catalogue.html",
                           **catalogue_context(g.lang, request.args), **search_context)


@bp.post("/search")
def semantic_search():
    if request.headers.get("Sec-Fetch-Site") == "cross-site":
        abort(403)
    request.max_content_length = 4096
    query = request.form.get("query", "").strip()
    results = []
    match_count = None
    notice = None
    status = 200
    if not 1 <= len(query) <= public_search.MAX_QUERY:
        notice, status = "invalid", 400
    else:
        try:
            decision = public_search.admit(public_search.visitor_ip())
            if decision == "accepted":
                counted = public_search.count_question_sources(query, g.lang)
                if counted is None:
                    results = public_search.search(query, g.lang)
                else:
                    results, match_count = counted, len(counted)
            else:
                notice = decision
                status = {"blocked": 403, "quota": 429, "daily_quota": 429, "budget": 429, "disabled": 503}[decision]
        except (ValueError, RagError, SQLAlchemyError):
            db.session.rollback()
            notice, status = "unavailable", 503
    constructed = public_search.write_summary(query, results[:12], g.lang)
    response = make_response(render_catalogue(
        search_enabled=True, search_query=query[:public_search.MAX_QUERY],
        search_results=results, search_notice=notice, search_match_count=match_count,
        constructed_summary=constructed,
        cited_projects=sum(result.get("kind") == "project" for result in results),
        search_summary=None if constructed else public_search.summarize_results(query, results),
    ), status)
    response.headers["Cache-Control"] = "private, no-store"
    if status == 429:
        response.headers["Retry-After"] = str(public_search.retry_after(notice))
    return response


@bp.route("/projects/<slug>")
def case_study(slug):
    if slug in LEGACY_SLUGS:
        return redirect(url_for("realizations.case_study", slug=LEGACY_SLUGS[slug], lang=g.lang))
    projects = load_projects(g.lang)
    project = next((item for item in projects
                    if item["slug"] == slug and item.get("detail")), None)
    if project is None:
        abort(404)
    return render_template("realizations/case_study.html", project=project,
                           sections=case_sections(project), themes=THEMES,
                           related=[item for item in projects
                                    if item.get("detail") and item["slug"] != slug
                                    and item["id"] in project.get("related_ids", [])][:3])
