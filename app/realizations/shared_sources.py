"""Published overrides for the bilingual realizations catalogue."""
import os

import nh3
import psycopg


def published_sources(language):
    url = os.environ.get("CATALOG_READER_DATABASE_URL")
    if not url:
        return {}
    with psycopg.connect(url, connect_timeout=3) as db:
        return {
            (slug, variant, source_language): (title, summary, body)
            for slug, variant, source_language, title, summary, body in db.execute(
                "SELECT slug, variant, language, title, summary, body "
                "FROM publication.published_realization_source "
                "WHERE language IN (%s, 'fr')",
                (language,),
            )
        }


def sanitize_rendered_markdown(html):
    return nh3.clean(html, url_schemes={"http", "https", "mailto"})
