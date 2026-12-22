begin;
select plan(3);

set local role anon;
set local request.jwt.claims = '{"role": "anon"}';

select throws_ok(
  'select title from notes',
  '42501',
  'permission denied for table notes',
  'Signed-out users can''t read notes'
);
select throws_ok(
  $$insert into notes (owner_id, title) values ('11111111-1111-1111-1111-111111111111', 'Spam')$$,
  '42501',
  'permission denied for table notes',
  'Signed-out users can''t add notes'
);
select throws_ok(
  'select display_name from profiles',
  '42501',
  'permission denied for table profiles',
  'Signed-out users can''t read profiles'
);

select * from finish();
rollback;