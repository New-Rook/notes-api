# Shortcuts for trying your API by hand. Load them with: source scripts/api.sh
API=http://127.0.0.1:8000
as_alice() {
  curl -s -w '\nHTTP %{http_code}\n' -H "Authorization: Bearer $ALICE" \
    -H "Content-Type: application/json" "$@"
}
as_bob() {
  curl -s -H "Authorization: Bearer $BOB" -H "Content-Type: application/json" "$@"
}

# Supabase's Data API, for checking row-level security
REST=http://127.0.0.1:54321/rest/v1
PUBLISHABLE_KEY=$(supabase status -o env | grep '^PUBLISHABLE_KEY=' | cut -d= -f2- | tr -d '"')
data_api() {
  curl -s -w '\nHTTP %{http_code}\n' -H "apikey: $PUBLISHABLE_KEY" \
    -H "Content-Type: application/json" "$@"
}
data_as_bob() {
  data_api -H "Authorization: Bearer $BOB" "$@"
}

# IMPORTANT: This DB_URL is a mistake I made since it has the password for the database.
# It's fine here since it is a local practice project but I should never do this in the future.
DB_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres
fingerprint() {
  psql "$DB_URL" -tA -v email="$1" <<'SQL'
select md5(string_agg(n::text, ',' order by n.id))
from notes n join auth.users u on u.id = n.owner_id
where u.email = :'email';
SQL
}