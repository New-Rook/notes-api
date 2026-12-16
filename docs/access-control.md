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
| GET /notes | list_notes: where(NoteRow.owner_id == owner_id), plus the search and cursor conditions| Yes, in the query | `test_intruders_list_search_and_cursor_find_nothing` |
| POST /notes | 	The new row's owner_id comes from OwnerId; find_or_create_tags only selects this owner's tags| Yes; an owner_id in the body gets a 422| Week 2's tag tests |
| GET /notes/{note_id} | get_note_or_404 in where(NoteRow.id == note_id, NoteRow.owner_id == owner_id)| Yes, in the query |`test_intruders_get_404_and_change_nothing[GET-None]`, `test_someone_elses_note_looks_like_a_missing_one` |
| PATCH /notes/{note_id} | NoteDep, then find_or_create_tags for new tags| Yes| `test_intruders_get_404_and_change_nothing[PATCH-body1]`, `test_patch_cannot_change_owner` |
| DELETE /notes/{note_id} | NoteDep, then deletes that row| Yes |`test_intruders_get_404_and_change_nothing[DELETE-None]` |
| GET /me | Only the token's own id; the profile insert uses that id too| Only ever the user's own data | `test_no_token_gets_401` and the bad-token tests |
| GET /me/session | Only this token's session, checked by Supabase| Only ever the user's own session | `test_live_session_passes`, `test_ended_session_gets_401`, `test_supabase_unreachable_gets_503` |
| GET /notes/{note_id}/tags | NoteDep | Yes |

| OWASP's advice | How this API follows it, or when it will |
| --- | --- |
| Enforce access control on the server only | Every check runs in the API, and from Week 4 in Postgres too. The Expo app (Week 5) may hide buttons, but it never decides. |
| Deny by default, except for public resources | Every route depends on the token chain, and `test_every_route_needs_a_token` fails if a new one doesn't. `PUBLIC_ROUTES` lists the deliberate exceptions, and it's empty. |
| Build access control once and reuse it; keep CORS to a minimum | One chain (`bearer_token`, `verified_user`, `current_user`, `get_owner_id`) and one `NoteDep`, reused by every route. CORS allows a single origin (Week 1, Session 4). |
| Enforce record ownership | The owner comes only from the token, every query filters on it, and an `owner_id` in a body gets a 422. |
| Enforce business limits in the domain model | Pydantic limits on titles, bodies and tags, matched by check constraints in Postgres. Session 4 tightens them. |
| No directory listing; keep `.git` and backups out of reach | The API serves no files, so there's nothing to list. When it's packaged in Week 5, `.git` and `.env` must stay out of the image. |
| Log access control failures, and alert on repeats | Rejected tokens are logged with the reason (Session 2a). Someone else's note can't be told from a missing one without fetching it, so that 404 isn't logged as an attack. Alerts wait until the API is deployed. |
| Rate-limit the API | Not yet: Session 4. |
| End sessions at sign-out; keep tokens short-lived | Supabase ends the session at sign-out, access tokens last an hour, and `LiveUser` checks the session on sensitive routes (Session 2b). |
| Use established, declarative patterns | FastAPI dependencies, declared in each route's signature. Week 4 adds row-level security, so Postgres enforces ownership as well. |
| Test access control in unit and integration tests | The intruder tests, the missing-note test, the route test, and Session 2b's token tests. |
| Server-side request forgery (SSRF), now part of A01 | The API only calls Supabase (its public keys and `/auth/v1/user`), at addresses from its own settings. No user input ever becomes a URL the server fetches. |