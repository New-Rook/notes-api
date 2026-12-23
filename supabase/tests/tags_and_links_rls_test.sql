begin;
select plan(9);

insert into auth.users (id, email) values
  ('11111111-1111-1111-1111-111111111111', 'pgtap-alice@example.com'),
  ('22222222-2222-2222-2222-222222222222', 'pgtap-bob@example.com');
insert into profiles (id, display_name) values
  ('11111111-1111-1111-1111-111111111111', 'pgtap-alice'),
  ('22222222-2222-2222-2222-222222222222', 'pgtap-bob');
insert into notes (id, owner_id, title) values
  ('a1111111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 'Alice: secret plan'),
  ('b2222222-2222-2222-2222-222222222222', '22222222-2222-2222-2222-222222222222', 'Bob: shopping list');
insert into tags (id, owner_id, name) values
  ('a3333333-3333-3333-3333-333333333333', '11111111-1111-1111-1111-111111111111', 'work'),
  ('b4444444-4444-4444-4444-444444444444', '22222222-2222-2222-2222-222222222222', 'shopping'),
  ('b5555555-5555-5555-5555-555555555555', '22222222-2222-2222-2222-222222222222', 'urgent');
insert into note_tags (note_id, tag_id) values
  ('a1111111-1111-1111-1111-111111111111', 'a3333333-3333-3333-3333-333333333333'),
  ('b2222222-2222-2222-2222-222222222222', 'b4444444-4444-4444-4444-444444444444');

set local role authenticated;
set local request.jwt.claims = '{"sub": "22222222-2222-2222-2222-222222222222", "role": "authenticated"}';

select results_eq(
  'select name from tags order by name',
  array['shopping', 'urgent'],
  'Bob reads his own tags, and only his'
);
select throws_ok(
  $$insert into tags (owner_id, name) values ('11111111-1111-1111-1111-111111111111', 'spam')$$,
  '42501',
  'new row violates row-level security policy for table "tags"',
  'Bob can''t add a tag to Alice''s account'
);
select results_eq(
  'select display_name from profiles',
  array['pgtap-bob'],
  'Bob reads his own profile, and only his'
);
select results_eq(
  'select note_id from note_tags',
  array['b2222222-2222-2222-2222-222222222222'::uuid],
  'Bob reads the links on his own note, and only those'
);
select lives_ok(
  $$insert into note_tags (note_id, tag_id) values ('b2222222-2222-2222-2222-222222222222', 'b5555555-5555-5555-5555-555555555555')$$,
  'Bob tags his own note with his own tag'
);
select throws_ok(
  $$insert into note_tags (note_id, tag_id) values ('b2222222-2222-2222-2222-222222222222', 'a3333333-3333-3333-3333-333333333333')$$,
  '42501',
  'new row violates row-level security policy for table "note_tags"',
  'Bob can''t put Alice''s tag on his note'
);
select throws_ok(
  $$insert into note_tags (note_id, tag_id) values ('a1111111-1111-1111-1111-111111111111', 'b4444444-4444-4444-4444-444444444444')$$,
  '42501',
  'new row violates row-level security policy for table "note_tags"',
  'Bob can''t put his tag on Alice''s note'
);
select is_empty(
  $$delete from note_tags where note_id = 'a1111111-1111-1111-1111-111111111111' returning tag_id$$,
  'Bob can''t unlink Alice''s note'
);

reset role;
select results_eq(
  $$select tag_id from note_tags where note_id = 'a1111111-1111-1111-1111-111111111111'$$,
  array['a3333333-3333-3333-3333-333333333333'::uuid],
  'Alice''s link is still there'
);

select * from finish();
rollback;