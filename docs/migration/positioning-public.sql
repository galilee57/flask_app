BEGIN;

CREATE TABLE publication.positioning_infographic (
    id varchar(36) PRIMARY KEY,
    payload jsonb NOT NULL
);
REVOKE ALL ON publication.positioning_infographic FROM PUBLIC;
INSERT INTO publication.positioning_infographic (id, payload)
SELECT id, payload::jsonb
FROM public.positioning_snapshots
WHERE published_at IS NOT NULL;
GRANT SELECT ON publication.positioning_infographic TO catalog_reader;
GRANT SELECT, INSERT, UPDATE, DELETE ON publication.positioning_infographic TO catalog_editor;

COMMIT;
