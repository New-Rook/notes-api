begin;
select plan(10);

insert into auth.users (id, email) values
  ('11111111-1111-1111-1111-111111111111', 'pgtap-alice@example.com'),
  ('22222222-2222-2222-2222-222222222222', 'pgtap-bob@example.com');
insert into profiles (id, display_name) values
  ('11111111-1111-1111-1111-111111111111', 'pgtap-alice'),
  ('22222222-2222-2222-2222-222222222222', 'pgtap-bob');
insert into notes (id, owner_id, title) values
  ('a1111111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 'Alice: secret plan'),
  ('b2222222-2222-2222-2222-222222222222', '22222222-2222-2222-2222-222222222222', 'Bob: shopping list');

set local role authenticated;
set local request.jwt.claims = '{"sub": "22222222-2222-2222-2222-222222222222", "role": "authenticated"}';

select results_eq(
  'select title from notes',
  array['Bob: shopping list'],
  'Bob reads his own note, and only his'
);
select lives_ok(
  $$insert into notes (owner_id, title) values ('22222222-2222-2222-2222-222222222222', 'Bob: second note')$$,
  'Bob adds a note of his own'
);
select results_eq(
  $$update notes set title = 'Bob: renamed' where id = 'b2222222-2222-2222-2222-222222222222' returning title$$,
  array['Bob: renamed'],
  'Bob renames his own note'
);
select results_eq(
  $$delete from notes where title = 'Bob: second note' returning title$$,
  array['Bob: second note'],
  'Bob deletes his own note'
);

select throws_ok(
  $$insert into notes (owner_id, title) values ('11111111-1111-1111-1111-111111111111', 'Bob: sneaky note')$$,
  '42501',
  'new row violates row-level security policy for table "notes"',
  'Bob can''t add a note to Alice''s account'
);

select is_empty(
  $$update notes set title = 'Bob: renamed' where id = 'a1111111-1111-1111-1111-111111111111' returning title$$,
  'Bob can''t rename Alice''s note'
);

select throws_ok(
  $$update notes set owner_id = '11111111-1111-1111-1111-111111111111' where id = 'b2222222-2222-2222-2222-222222222222'$$,
  '42501',
  'new row violates row-level security policy for table "notes"',
  'Bob can''t hand his own note to Alice'
);

select is_empty(
  $$delete from notes where id = 'a1111111-1111-1111-1111-111111111111' returning title$$,
  'Bob can''t delete Alice''s note'
);

set local request.jwt.claims = '{"sub": "11111111-1111-1111-1111-111111111111", "role": "authenticated"}';
select results_eq(
  'select title from notes',
  array['Alice: secret plan'],
  'Alice reads her own note, and only hers'
);

reset role;
select results_eq(
  $$select title from notes where owner_id = '11111111-1111-1111-1111-111111111111'$$,
  array['Alice: secret plan'],
  'Alice''s note is still there, unchanged'
);

select * from finish();
rollback;