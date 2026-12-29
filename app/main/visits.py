"""Public guided visits. Project content and media stay in their own blueprints."""
from flask import abort, g, render_template, request, url_for

from app.realizations import public_search
from app.realizations.content import case_sections, load_projects
from app.realizations.routes import PRO_FEATURED_IDS, search_is_enabled, semantic_search

from . import bp
from .routes import filter_visible_projects, load_cartes

STEPS = ("P067", "P061", "P064", "E006", "PP018")


def public_entries():
    return [entry for entry in load_projects(g.lang) if entry.get("published", True)]


def visit_context():
    entries = public_entries()
    by_id = {entry["id"]: entry for entry in entries}
    return dict(
        cases=[by_id.get(key) for key in STEPS],
        total=len(entries),
        lab_total=len(filter_visible_projects(load_cartes())),
    )


@bp.route("/decouverte")
def discovery():
    return render_template("visits/discovery.html")


@bp.route("/evaluation", defaults={"step": 1})
@bp.route("/evaluation/<int:step>")
def evaluation(step):
    if not 1 <= step <= len(STEPS):
        abort(404)
    return render_template("visits/evaluation.html", step=step, **visit_context())


@bp.route("/approfondissement")
def explore():
    return render_template("visits/explore.html", **visit_context())


@bp.route("/approfondissement/<int:step>")
def study(step):
    if not 1 <= step <= 3:
        abort(404)
    context = visit_context()
    project = context["cases"][step - 1]
    if not project or not project.get("detail"):
        abort(404)
    sections = case_sections(project)
    # P067 contains two consecutive versions of the same approach.
    if project["id"] == "P067":
        context_index = next((i for i, section in enumerate(sections)
                              if section["title"] in ("Contexte", "Context")), 0)
        sections = sections[context_index:]
    return render_template("visits/study.html", step=step, project=project,
                           sections=sections, **context)


@bp.route("/realisations")
def catalogue():
    entries = public_entries()
    order = {key: i for i, key in enumerate(PRO_FEATURED_IDS)}
    entries.sort(key=lambda project: order.get(project["id"], len(order)))
    return render_template("visits/catalogue.html", entries=entries)


@bp.route("/recherche", methods=["GET", "POST"])
def search():
    if request.method == "POST":
        return semantic_search(guided=True)
    enabled = search_is_enabled()
    return search_page(search_enabled=enabled, search_notice=None if enabled else "disabled")


def search_page(**context):
    entries = public_entries()
    if context.get("search_results"):
        destinations = {
            entry["id"]: (
                url_for("main.evaluation", step=5) if entry["id"] == "PP018"
                else url_for("realizations.case_study", slug=entry["slug"], lang=g.lang,
                             source="visits") if entry["detail"]
                else url_for("main.catalogue", q=entry["id"])
            )
            for entry in entries
        }
        context["search_results"] = [
            dict(result, url=destinations.get(result["project_id"], result["url"]))
            for result in context["search_results"]
        ]
    questions = [(labels[g.lang], ids) for labels, ids in public_search.PRO_QUESTIONS]
    example = request.args.get("example", type=int) if request.method == "GET" else None
    matches = []
    if example is not None and request.method == "GET":
        if not 1 <= example <= len(questions):
            abort(404)
        ids = questions[example - 1][1]
        matches = [entry for entry in entries if entry["id"] in ids]
    return render_template("visits/search.html", questions=questions, example=example,
                           matches=matches, total=len(entries), **context)
