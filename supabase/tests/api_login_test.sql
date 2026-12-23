begin;
select plan(3);

select ok(
  not has_table_privilege('notes_api', 'public.notes', 'select'),
  'The API login can''t read notes as itself'
);
select ok(
  pg_has_role('notes_api', 'authenticated', 'set'),
  'The API login can switch to authenticated'
);
select is_empty(
  $$select rolname from pg_roles
    where rolname = 'notes_api'
    and (rolsuper or rolbypassrls or rolinherit)$$,
  'The API login skips nothing and inherits nothing'
);

select * from finish();
rollback;