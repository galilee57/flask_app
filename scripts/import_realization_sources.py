"""Seed shared drafts and published copies without replacing any existing edits."""
import os
import re
from pathlib import Path

import frontmatter
import psycopg
from psycopg.types.json import Jsonb


def main():
    directory = Path(__file__).resolve().parents[1] / "app/main/content/docs/realizations"
    canonical = {path.name.removesuffix(".fr.md"): frontmatter.load(path)
                 for path in directory.glob("*.fr.md") if ".short." not in path.name}
    rows = []
    for path in sorted(directory.glob("*.md")):
        name = re.fullmatch(r"([a-z0-9][a-z0-9_-]*)(\.short)?\.(fr|en)\.md", path.name)
        if not name or name[1] not in canonical:
            continue
        slug, short, language = name.groups()
        source = frontmatter.load(path)
        fields = Jsonb({
            "title": source.get("title", canonical[slug].get("title", slug)),
            "summary": source.get("summary", canonical[slug].get("summary")) or "",
            "body": source.content,
        })
        rows.append((slug, "short" if short else "long", language, fields, fields))
    with psycopg.connect(os.environ["CATALOG_MIGRATION_DATABASE_URL"]) as connection:
        with connection.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO publication.realization_source (slug, variant, language, draft, published) "
                "VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
                rows,
            )
    print(f"{len(rows)} versions examinées pour {len({row[0] for row in rows})} fiches.")


if __name__ == "__main__":
    main()
