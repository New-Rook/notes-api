#!/usr/bin/env bash
# Prints an access token for one of your local Supabase users.
# Usage: ALICE=$(scripts/sign_in.sh alice@example.com)
set -euo pipefail

key=$(supabase status -o env | grep '^PUBLISHABLE_KEY=' | cut -d= -f2- | tr -d '"')
read -rs -p "Password for $1: " password
echo >&2
printf '%s' "$password" \
  | jq -Rs --arg email "$1" '{email: $email, password: .}' \
  | curl -s -X POST "http://127.0.0.1:54321/auth/v1/token?grant_type=password" \
      -H "apikey: $key" -H "Content-Type: application/json" -d @- \
  | jq -r '.access_token // empty'