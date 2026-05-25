#!/bin/sh
export VAULT_ADDR=http://127.0.0.1:8200
export VAULT_TOKEN=root

echo ">>> Updating CI policy (adding Gemini KV access)..."
vault policy write ci-policy - <<'EOF'
path "database/creds/ci-role" { capabilities = ["read"] }
path "sys/leases/renew"       { capabilities = ["update"] }
path "sys/leases/revoke"      { capabilities = ["update"] }
path "secret/data/ci/gemini"  { capabilities = ["read"] }
EOF

echo ">>> Verifying Gemini secret is readable..."
vault kv get secret/ci/gemini

echo "Done!"
