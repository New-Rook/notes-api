begin;
select plan(5);

select policies_are(
  'public', 'notes',
  array[
    'Users can read their own notes', 'Users can add their own notes',
    'Users can change their own notes', 'Users can delete their own notes'
  ],
  'notes has exactly its four policies'
);
select policies_are(
  'public', 'tags',
  array[
    'Users can read their own tags', 'Users can add their own tags',
    'Users can change their own tags', 'Users can delete their own tags'
  ],
  'tags has exactly its four policies'
);
select policies_are(
  'public', 'profiles',
  array['Users can read their own profile', 'Users can add their own profile'],
  'profiles has exactly its two policies'
);
select policies_are(
  'public', 'note_tags',
  array[
    'Users can read the links on their own notes',
    'Users can link their own notes and tags',
    'Users can unlink their own notes'
  ],
  'note_tags has exactly its three policies'
);
select policies_are(
  'public', 'alembic_version', array[]::name[],
  'alembic_version has no policies'
);

select * from finish();
rollback;