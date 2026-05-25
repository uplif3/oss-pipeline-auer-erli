#!/bin/sh
# Token aus Umgebungsvariable (kein hardcoded "root" mehr!)
export VAULT_ADDR=${VAULT_ADDR:-http://127.0.0.1:8200}

if [ -z "$VAULT_TOKEN" ]; then
  echo "ERROR: VAULT_TOKEN nicht gesetzt!"
  exit 1
fi

echo ">>> Vault Token: ${VAULT_TOKEN:0:12}..."
echo ">>> Vault Addr:  $VAULT_ADDR"
echo ""

echo ">>> Enabling secrets engines..."
vault secrets enable database 2>/dev/null || echo "  (database already enabled)"
vault secrets enable -version=2 kv 2>/dev/null || echo "  (kv already enabled)"

echo ">>> Configuring PostgreSQL connection..."
vault write database/config/demo-db \
  plugin_name=postgresql-database-plugin \
  allowed_roles="ci-role" \
  connection_url="postgresql://postgres:postgres@demo-db:5432/appdb?sslmode=disable"

echo ">>> Creating dynamic role ci-role (TTL=60s)..."
vault write database/roles/ci-role \
  db_name=demo-db \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}'; GRANT SELECT ON ALL TABLES IN SCHEMA public TO \"{{name}}\";" \
  revocation_statements="REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM \"{{name}}\"; REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM \"{{name}}\"; DROP ROLE IF EXISTS \"{{name}}\";" \
  default_ttl=60s \
  max_ttl=120s

echo ">>> Enabling AppRole auth..."
vault auth enable approle 2>/dev/null || echo "  (already enabled)"

echo ">>> Writing CI policy..."
vault policy write ci-policy - <<'EOF'
path "database/creds/ci-role"  { capabilities = ["read"] }
path "sys/leases/renew"        { capabilities = ["update"] }
path "sys/leases/revoke"       { capabilities = ["update"] }
path "secret/data/ci/gemini"   { capabilities = ["read"] }
EOF

echo ">>> Creating AppRole woodpecker-ci..."
vault write auth/approle/role/woodpecker-ci \
  token_policies="ci-policy" \
  token_ttl=10m \
  token_max_ttl=30m \
  secret_id_ttl=0

echo ">>> Storing Gemini API key..."
if [ -n "$GEMINI_API_KEY" ]; then
  vault kv put secret/ci/gemini api_key="$GEMINI_API_KEY"
  echo "  Gemini key stored!"
else
  echo "  GEMINI_API_KEY nicht gesetzt — übersprungen. Manuell nachholen:"
  echo "  vault kv put secret/ci/gemini api_key=<KEY>"
fi

echo ""
echo ">>> Testing dynamic credentials..."
vault read database/creds/ci-role

echo ""
echo "========================================="
echo "VAULT_ROLE_ID:"
vault read -field=role_id auth/approle/role/woodpecker-ci/role-id
echo ""
echo "VAULT_SECRET_ID:"
vault write -force -field=secret_id auth/approle/role/woodpecker-ci/secret-id
echo ""
echo "========================================="
