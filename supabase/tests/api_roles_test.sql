begin;
select plan(2);

select is_empty(
  $$select rolname from pg_roles
    where rolname in ('anon', 'authenticated')
    and (rolsuper or rolbypassrls)$$,
  'The roles your users act as can''t skip row-level security'
);
select is_empty(
  $$select tablename from pg_tables
    where schemaname = 'public'
    and tableowner in ('anon', 'authenticated', 'service_role')$$,
  'No Data API role owns a table'
);

select * from finish();
rollback;