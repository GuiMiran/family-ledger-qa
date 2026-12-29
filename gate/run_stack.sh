#!/usr/bin/env bash
# Evaluate one product checkout on its own Docker image with PostgreSQL 16.
# Usage: gate/run_stack.sh PRODUCT_DIR RESULTS_DIR   (needs Docker, Chrome and gate/requirements.txt)
set -euo pipefail
product=$(realpath "$1"); mkdir -p "$2"; results=$(realpath "$2")
here=$(cd "$(dirname "$0")" && pwd)
target=$(git -C "$product" rev-parse HEAD)
test -z "$(git -C "$product" status --porcelain --untracked-files=no)"
version=$(python3 -c 'import sys,tomllib;print(tomllib.load(open(sys.argv[1],"rb"))["project"]["version"])' "$product/pyproject.toml")
name="ledger-gate-$$"
export QA_JWT_SECRET=$(openssl rand -hex 32) QA_INVITATION=$(openssl rand -hex 24)
database_password=$(openssl rand -hex 24)
family_a=11111111-1111-4111-8111-111111111111
family_b=22222222-2222-4222-8222-222222222222
finish() {
  docker logs "$name-api" > "$results/api.log" 2>&1 || true
  docker rm -f "$name-api" "$name-db" >/dev/null 2>&1 || true
  docker network rm "$name" >/dev/null 2>&1 || true
}
trap finish EXIT

docker build --quiet --tag "$name" "$product"
docker network create "$name" >/dev/null
docker run -d --name "$name-db" --network "$name" -e POSTGRES_USER=ledger -e POSTGRES_DB=family_ledger \
  -e POSTGRES_PASSWORD="$database_password" postgres:16-alpine >/dev/null
for _ in $(seq 60); do
  docker exec "$name-db" pg_isready -h 127.0.0.1 -U ledger -d family_ledger >/dev/null 2>&1 && break; sleep 1
done
settings=(--network "$name" -e DATABASE_URL="postgresql+psycopg://ledger:$database_password@$name-db:5432/family_ledger"
  -e JWT_SECRET="$QA_JWT_SECRET" -e FAMILY_BOOTSTRAP_ID="$family_a"
  -e FAMILY_INVITE_SHA256="$(printf %s "$QA_INVITATION" | sha256sum | cut -d' ' -f1)" -e FAMILY_INVITE_EXPIRES_AT=4102444800)
docker run --rm "${settings[@]}" "$name" python -m app.admin init-db
docker exec "$name-db" psql -q -v ON_ERROR_STOP=1 -U ledger family_ledger -c \
  "insert into families (id,name,members_count,created_at,updated_at) values ('$family_a','Synthetic A',1,now(),now()),('$family_b','Synthetic B',1,now(),now())"
docker run -d --name "$name-api" "${settings[@]}" -p 127.0.0.1::8000 "$name" >/dev/null
export QA_BASE_URL="http://$(docker port "$name-api" 8000/tcp | head -1)" QA_FAMILY_A=$family_a QA_SCREENSHOTS="$results/screens"

python "$here/journey.py" --base-url "$QA_BASE_URL" --family-a "$family_a" --family-b "$family_b" \
  --version "$version" --target "$target" --scope 'docker image + PostgreSQL 16' --report "$results/journey.json"
python "$here/browser.py"
echo "GATE PASS $target"
