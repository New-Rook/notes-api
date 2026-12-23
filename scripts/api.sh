# Shortcuts for trying your API by hand. Load them with: source scripts/api.sh
API=http://127.0.0.1:8000
as_alice() {
  curl -s -w '\nHTTP %{http_code}\n' -H "Authorization: Bearer $ALICE" \
    -H "Content-Type: application/json" "$@"
}
as_bob() {
  curl -s -H "Authorization: Bearer $BOB" -H "Content-Type: application/json" "$@"
}

fingerprint() {
  psql "$DB_URL" -tA -v email="$1" <<'SQL'
select md5(string_agg(n::text, ',' order by n.id))
from notes n join auth.users u on u.id = n.owner_id
where u.email = :'email';
SQL
}