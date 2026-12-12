-- Additive migration on the shared database. Run as the publication owner.
BEGIN;
CREATE TABLE publication.realization_source (
    slug text NOT NULL CHECK (slug ~ '^[a-z0-9][a-z0-9_-]*$'),
    variant text NOT NULL CHECK (variant IN ('long', 'short')),
    language text NOT NULL CHECK (language IN ('fr', 'en')),
    draft jsonb NOT NULL,
    published jsonb NOT NULL,
    version bigint NOT NULL DEFAULT 0,
    PRIMARY KEY (slug, variant, language)
);
REVOKE ALL ON publication.realization_source FROM PUBLIC;
CREATE VIEW publication.published_realization_source AS
SELECT slug, variant, language, published ->> 'title' AS title,
       published ->> 'summary' AS summary, published ->> 'body' AS body
FROM publication.realization_source;
REVOKE ALL ON publication.published_realization_source FROM PUBLIC;
GRANT SELECT ON publication.published_realization_source TO catalog_reader;
GRANT SELECT ON publication.realization_source TO catalog_editor;
GRANT UPDATE (draft, published, version) ON publication.realization_source TO catalog_editor;
COMMIT;
