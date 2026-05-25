#!/bin/bash
# =============================================================================
# CI/CD Demo Stack — Fat Container Entrypoint
# Startreihenfolge: PostgreSQL → Gitea → Vault → Woodpecker Server → Agent → Demo App
# =============================================================================

# PostgreSQL 14 tools liegen nicht in /usr/bin, sondern hier:
export PATH="/usr/lib/postgresql/14/bin:$PATH"

LOGS=/data/logs
PG_DATA=/data/postgres

mkdir -p "$LOGS" "$PG_DATA" /data/vault /data/woodpecker /data/gitea/conf \
         /data/gitea/repositories /data/gitea/log

# Alle Service-Hostnamen zeigen auf localhost im Container
echo "127.0.0.1 vault demo-db demo-app gitea woodpecker-server" >> /etc/hosts

# =============================================================================
# 1. POSTGRESQL
# =============================================================================
echo ""
echo "==> [1/6] PostgreSQL"

if [ ! -f "$PG_DATA/PG_VERSION" ]; then
    echo "    Initialisiere Datenbank..."
    su -s /bin/sh postgres -c "initdb -D $PG_DATA -U postgres --auth=trust" > "$LOGS/pg-init.log" 2>&1
    echo "listen_addresses = '*'"       >> "$PG_DATA/postgresql.conf"
    echo "host all all 0.0.0.0/0 trust" >> "$PG_DATA/pg_hba.conf"
fi

su -s /bin/sh postgres -c "pg_ctl -D $PG_DATA -l $LOGS/postgres.log start"

echo "    Warte auf PostgreSQL..."
for i in $(seq 1 30); do
    su -s /bin/sh postgres -c "pg_isready -q" 2>/dev/null && break
    sleep 1
done

# Datenbanken + User anlegen (idempotent)
su -s /bin/sh postgres -c "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='gitea'\" | grep -q 1 \
    || psql -c \"CREATE USER gitea WITH PASSWORD 'gitea';\""
su -s /bin/sh postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname='gitea'\" | grep -q 1 \
    || createdb -O gitea gitea"
su -s /bin/sh postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname='appdb'\" | grep -q 1 \
    || createdb appdb"

# Demo-DB Schema (users-Tabelle mit admin/admin)
su -s /bin/sh postgres -c "psql appdb < /init.sql" >> "$LOGS/pg-init.log" 2>&1 || true

echo "    PostgreSQL bereit."

# =============================================================================
# 2. GITEA
# =============================================================================
echo "==> [2/6] Gitea"

# app.ini in persistentes Verzeichnis kopieren (nur beim ersten Start)
if [ ! -f /data/gitea/conf/app.ini ]; then
    cp /etc/gitea/app.ini /data/gitea/conf/app.ini
fi

gitea web --config /data/gitea/conf/app.ini \
          --work-path /data/gitea \
    > "$LOGS/gitea.log" 2>&1 &

echo "    Warte auf Gitea API..."
for i in $(seq 1 90); do
    curl -sf http://localhost:3000/api/v1/version > /dev/null 2>&1 && break
    [ "$i" -eq 90 ] && echo "FEHLER: Gitea startet nicht — prüfe $LOGS/gitea.log" && exit 1
    sleep 2
done

# Admin-User anlegen (idempotent)
gitea admin user create \
    --config /data/gitea/conf/app.ini \
    --work-path /data/gitea \
    --admin --username admin --password admin123 \
    --email admin@demo.local \
    --must-change-password=false \
    2>/dev/null || echo "    (Admin-User existiert bereits)"

# OAuth-App für Woodpecker anlegen (einmalig, IDs in Datei speichern)
if [ ! -f /data/gitea/oauth-client-id ]; then
    echo "    Erstelle Woodpecker OAuth-App..."
    OAUTH=$(curl -sf -X POST http://localhost:3000/api/v1/user/applications/oauth2 \
        -u admin:admin123 \
        -H "Content-Type: application/json" \
        -d '{"name":"Woodpecker","redirect_uris":["http://localhost:8000/authorize"]}')
    echo "$OAUTH" | jq -r '.client_id'     > /data/gitea/oauth-client-id
    echo "$OAUTH" | jq -r '.client_secret' > /data/gitea/oauth-client-secret
fi

GITEA_CLIENT=$(cat /data/gitea/oauth-client-id)
GITEA_SECRET=$(cat /data/gitea/oauth-client-secret)
echo "    Gitea bereit. OAuth Client: $GITEA_CLIENT"

# =============================================================================
# 3. VAULT
# =============================================================================
echo "==> [3/6] Vault"

vault server -config=/vault/config/config.hcl > "$LOGS/vault.log" 2>&1 &
sleep 4

if [ ! -f /data/vault/initialized ]; then
    echo "    Initialisiere Vault..."
    INIT=$(vault operator init -key-shares=1 -key-threshold=1 -format=json)
    echo "$INIT" | jq -r '.unseal_keys_b64[0]' > /data/vault/unseal-key
    echo "$INIT" | jq -r '.root_token'          > /data/vault/root-token
    touch /data/vault/initialized
fi

vault operator unseal "$(cat /data/vault/unseal-key)" > /dev/null
export VAULT_TOKEN=$(cat /data/vault/root-token)
echo "    Vault entsperrt. Root Token: $VAULT_TOKEN"

# Vault setup einmalig ausführen
if [ ! -f /data/vault/setup-done ]; then
    echo "    Vault Setup (AppRole, DB Creds, KV)..."
    VAULT_TOKEN=$VAULT_TOKEN /setup.sh > "$LOGS/vault-setup.log" 2>&1

    vault read -field=role_id auth/approle/role/woodpecker-ci/role-id \
        > /data/vault/woodpecker-role-id
    vault write -force -field=secret_id auth/approle/role/woodpecker-ci/secret-id \
        > /data/vault/woodpecker-secret-id
    touch /data/vault/setup-done
fi

VAULT_ROLE_ID=$(cat /data/vault/woodpecker-role-id)
VAULT_SECRET_ID=$(cat /data/vault/woodpecker-secret-id)
echo "    Vault bereit."

# =============================================================================
# 4. WOODPECKER SERVER
# =============================================================================
echo "==> [4/6] Woodpecker CI Server"

WOODPECKER_HOST=http://localhost:8000 \
WOODPECKER_WEBHOOK_HOST=http://woodpecker-server:8000 \
WOODPECKER_GITEA=true \
WOODPECKER_GITEA_URL=http://gitea:3000 \
WOODPECKER_GITEA_CLIENT=$GITEA_CLIENT \
WOODPECKER_GITEA_SECRET=$GITEA_SECRET \
WOODPECKER_AGENT_SECRET=demo-agent-secret \
WOODPECKER_SECRET=woodpecker-demo-jwt-secret-2026 \
WOODPECKER_DATABASE_DRIVER=sqlite3 \
WOODPECKER_DATABASE_DATASOURCE=/data/woodpecker/woodpecker.sqlite \
WOODPECKER_OPEN=true \
WOODPECKER_LOG_LEVEL=info \
woodpecker-server > "$LOGS/woodpecker-server.log" 2>&1 &

echo "    Warte auf Woodpecker Server..."
for i in $(seq 1 30); do
    curl -sf http://localhost:8000/healthz > /dev/null 2>&1 && break
    sleep 2
done
echo "    Woodpecker Server bereit."

# =============================================================================
# 5. WOODPECKER AGENT
# =============================================================================
echo "==> [5/6] Woodpecker CI Agent"

WOODPECKER_SERVER=localhost:9000 \
WOODPECKER_AGENT_SECRET=demo-agent-secret \
WOODPECKER_BACKEND=docker \
WOODPECKER_BACKEND_DOCKER_NETWORK=cicd-net \
WOODPECKER_LOG_LEVEL=info \
woodpecker-agent > "$LOGS/woodpecker-agent.log" 2>&1 &

echo "    Agent gestartet."

# =============================================================================
# 6. DEMO APP
# =============================================================================
echo "==> [6/6] Demo App (Go)"

DB_HOST=localhost DB_NAME=appdb DB_USER=postgres DB_PASSWORD=postgres \
    demo-app > "$LOGS/demo-app.log" 2>&1 &

sleep 2
echo "    Demo App bereit."

# =============================================================================
# FERTIG
# =============================================================================
echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║         CI/CD Demo Stack — bereit!                            ║"
echo "╠════════════════════════════════════════════════════════════════╣"
echo "║  Gitea       http://localhost:3000  (admin / admin123)        ║"
echo "║  Woodpecker  http://localhost:8000                            ║"
echo "║  Vault UI    http://localhost:8200                            ║"
echo "║  Demo App    http://localhost:5000                            ║"
echo "╠════════════════════════════════════════════════════════════════╣"
echo "  Vault Root Token:  $VAULT_TOKEN"
echo "╠════════════════════════════════════════════════════════════════╣"
echo "  WOODPECKER SECRETS (einmalig in UI eintragen):                "
echo "  vault_role_id   = $VAULT_ROLE_ID"
echo "  vault_secret_id = $VAULT_SECRET_ID"
echo "╠════════════════════════════════════════════════════════════════╣"
echo "  Gemini Key nachholen (falls noch nicht gesetzt):              "
echo "  docker exec cicd-demo vault kv put secret/ci/gemini api_key=<KEY>"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Container am Laufen halten
exec tail -f /dev/null
