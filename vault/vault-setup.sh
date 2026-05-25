#!/bin/sh
# =============================================================================
# Vault Setup Script — einmalig nach dem ersten Start ausführen
# Konfiguriert: Database Secrets Engine + AppRole Auth für Woodpecker CI
#
# Ausführen mit:
#   docker exec vault sh /vault-setup.sh
# ODER von außen (wenn vault CLI installiert):
#   VAULT_ADDR=http://localhost:8200 VAULT_TOKEN=root sh vault/vault-setup.sh
# =============================================================================

export VAULT_ADDR=${VAULT_ADDR:-http://127.0.0.1:8200}
export VAULT_TOKEN=${VAULT_TOKEN:-root}

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  Vault Setup — CI/CD Demo                        ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# Wait for Vault to be ready
echo "▶ Waiting for Vault to be ready..."
until vault status > /dev/null 2>&1; do
  sleep 1
done
echo "  ✓ Vault is up"

# ── 1. Enable Database Secrets Engine ────────────────────────────────────────
echo ""
echo "▶ Enabling database secrets engine..."
vault secrets enable database 2>/dev/null || echo "  (already enabled)"

# ── 2. Configure PostgreSQL connection ───────────────────────────────────────
echo ""
echo "▶ Configuring PostgreSQL connection..."
vault write database/config/demo-db \
  plugin_name=postgresql-database-plugin \
  allowed_roles="ci-role" \
  connection_url="postgresql://{{username}}:{{password}}@demo-db:5432/appdb?sslmode=disable" \
  username="postgres" \
  password="postgres"
echo "  ✓ PostgreSQL configured"

# ── 3. Create Dynamic Secrets Role ───────────────────────────────────────────
# TTL=60s — so we can demonstrate auto-revocation live in the demo!
echo ""
echo "▶ Creating dynamic secrets role 'ci-role' (TTL=60s for demo)..."
vault write database/roles/ci-role \
  db_name=demo-db \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}'; \
    GRANT SELECT ON ALL TABLES IN SCHEMA public TO \"{{name}}\";" \
  revocation_statements="DROP ROLE IF EXISTS \"{{name}}\";" \
  default_ttl="60s" \
  max_ttl="120s"
echo "  ✓ Role 'ci-role' created (TTL: 60s)"

# ── 4. Enable AppRole Auth ────────────────────────────────────────────────────
echo ""
echo "▶ Enabling AppRole authentication..."
vault auth enable approle 2>/dev/null || echo "  (already enabled)"
echo "  ✓ AppRole enabled"

# ── 5. Create Policy for CI Pipeline ─────────────────────────────────────────
echo ""
echo "▶ Writing CI pipeline policy..."
vault policy write ci-policy - <<'EOF'
# CI/CD Pipeline Policy — least privilege
# Only allows reading dynamic DB credentials

path "database/creds/ci-role" {
  capabilities = ["read"]
}

path "sys/leases/renew" {
  capabilities = ["update"]
}

path "sys/leases/revoke" {
  capabilities = ["update"]
}
EOF
echo "  ✓ Policy 'ci-policy' written"

# ── 6. Create AppRole for Woodpecker ─────────────────────────────────────────
echo ""
echo "▶ Creating AppRole 'woodpecker-ci'..."
vault write auth/approle/role/woodpecker-ci \
  token_policies="ci-policy" \
  token_ttl="10m" \
  token_max_ttl="30m" \
  secret_id_ttl="0"   # Never expires (use rotating secret_id in production!)
echo "  ✓ AppRole 'woodpecker-ci' created"

# ── 7. Output credentials ─────────────────────────────────────────────────────
echo ""
echo "▶ Fetching AppRole credentials..."
ROLE_ID=$(vault read -field=role_id auth/approle/role/woodpecker-ci/role-id)
SECRET_ID=$(vault write -force -field=secret_id auth/approle/role/woodpecker-ci/secret-id)

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  Setup complete! Add these to your .env file:    ║"
echo "╠══════════════════════════════════════════════════╣"
echo "║  VAULT_ROLE_ID=$ROLE_ID"
echo "║  VAULT_SECRET_ID=$SECRET_ID"
echo "╚══════════════════════════════════════════════════╝"
echo ""
echo "▶ Then add them as secrets in Woodpecker UI:"
echo "  http://localhost:8000  → Secrets → vault_role_id / vault_secret_id"
echo ""
echo "▶ Test dynamic credentials manually:"
echo "  docker exec vault vault login -method=approle role_id=$ROLE_ID secret_id=$SECRET_ID"
echo "  docker exec vault vault read database/creds/ci-role"
echo ""
