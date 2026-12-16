# Shortcuts for trying your API by hand. Load them with: source scripts/api.sh
API=http://127.0.0.1:8000
as_alice() {
  curl -s -w '\nHTTP %{http_code}\n' -H "Authorization: Bearer $ALICE" \
    -H "Content-Type: application/json" "$@"
}
as_bob() {
  curl -s -H "Authorization: Bearer $BOB" -H "Content-Type: application/json" "$@"
}