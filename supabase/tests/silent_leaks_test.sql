begin;
select plan(3);

select is_empty(
  $$select c.relname
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
    where n.nspname = 'public' and c.relkind = 'v'
    and not coalesce((
      select option_value::boolean
      from pg_options_to_table(c.reloptions)
      where option_name = 'security_invoker'
    ), false)$$,
  'Every view in public runs as the caller'
);

select is_empty(
  $$select p.proname
    from pg_proc p
    join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and p.prosecdef$$,
  'No function in public runs as its owner'
);

select is_empty(
  $$select tablename from pg_tables
    where schemaname = 'public' and not rowsecurity$$,
  'Every table in public has row-level security on'
);


select * from finish();
rollback;