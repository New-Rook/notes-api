# Access control in notes-api

Last checked: (today's date)

## The rules

1. Every route needs a valid Supabase access token, unless it's listed as public
   on purpose.
2. The user's id comes only from the verified token's `sub`. Never from the URL,
   the body, a query parameter or a header the app sets.
3. Every query that reads or changes user data filters by that id in the same
   query. Nothing is fetched first and checked afterwards.
4. Someone else's note gets exactly the same 404 as a note that doesn't exist.
5. Sensitive routes also ask Supabase whether the session is still live.

## Every route

| Route | How it finds its rows | Scoped to the signed-in user? | Test that proves it |
| --- | --- | --- | --- |
| GET /notes | list_notes: where(NoteRow.owner_id == owner_id), plus the search and cursor conditions| Yes, in the query| |
| POST /notes | 	The new row's owner_id comes from OwnerId; find_or_create_tags only selects this owner's tags| Yes; an owner_id in the body gets a 422| |
| GET /notes/{note_id} | get_note_or_404 in where(NoteRow.id == note_id, NoteRow.owner_id == owner_id)| Yes, in the query| |
| PATCH /notes/{note_id} | NoteDep, then find_or_create_tags for new tags| Yes| |
| DELETE /notes/{note_id} | NoteDep, then deletes that row| Yes| |
| GET /me | Only the token's own id; the profile insert uses that id too| Only ever the user's own data| |
| GET /me/session | Only this token's session, checked by Supabase| Only ever the user's own session| |
| GET /notes/{note_id}/tags | NoteDep| Yes| |