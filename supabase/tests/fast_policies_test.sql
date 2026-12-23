begin;
select plan(1);

select is_empty(
  $$select tablename, policyname
    from pg_policies
    where schemaname = 'public'
    and replace(concat(qual, with_check), '( SELECT auth.uid() AS uid)', '')
      like '%auth.uid()%'$$,
  'Every policy calls auth.uid() once per query'
);

select * from finish();
rollback;