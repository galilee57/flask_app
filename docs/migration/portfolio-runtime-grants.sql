-- Run after creating the non-owner portfolio_runtime_app login.
BEGIN;
GRANT CONNECT ON DATABASE railway TO portfolio_runtime_app;
GRANT USAGE ON SCHEMA public TO portfolio_runtime_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON
    public.runtime_session,
    public.todo,
    public.saved_pattern,
    public.stations,
    public.trains,
    public.programmes,
    public.programme_exercices,
    public.snake_stats,
    public.snake_result,
    public.snow_stations,
    public.snow_sources,
    public.snow_imports,
    public.snow_daily_observations,
    public.snow_seed_runs,
    public.public_search_state,
    public.public_search_ip,
    public.public_search_alert
TO portfolio_runtime_app;

-- Grant only sequences owned by explicitly granted tables.
SELECT format('GRANT USAGE, SELECT ON SEQUENCE %I.%I TO portfolio_runtime_app;', n.nspname, s.relname)
FROM pg_class s
JOIN pg_namespace n ON n.oid = s.relnamespace
JOIN pg_depend d ON d.objid = s.oid AND d.deptype IN ('a', 'i') AND d.refclassid = 'pg_class'::regclass
JOIN pg_class t ON t.oid = d.refobjid
WHERE s.relkind = 'S' AND t.relnamespace = 'public'::regnamespace
  AND has_table_privilege('portfolio_runtime_app', t.oid, 'INSERT')
\gexec
COMMIT;
