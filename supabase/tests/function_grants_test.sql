begin;
select plan(1);

select is_empty(
  $$select p.proname
    from pg_proc p
    join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public'
    and has_function_privilege('anon', p.oid, 'execute')$$,
  'Signed-out users can''t run any function in public'
);

select * from finish();
rollback;