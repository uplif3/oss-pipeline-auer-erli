# ===========================================================================
# CI/CD Demo Stack — Single Fat Container
# Gitea + Woodpecker CI (server + agent) + HashiCorp Vault + PostgreSQL + Demo App
#
# Build:  docker build -t cicd-demo .
# Run:    .\docker\run.ps1
# ===========================================================================

# ── Stage 1: Build Go demo-app ───────────────────────────────────────────────
FROM golang:1.22-alpine AS builder
WORKDIR /app
COPY demo-app/go.mod demo-app/go.sum ./
RUN go mod download
COPY demo-app/main.go .
RUN CGO_ENABLED=0 GOOS=linux go build -o /demo-app .

# ── Stage 2: Fat container ───────────────────────────────────────────────────
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV VAULT_ADDR=http://127.0.0.1:8200

# System packages
RUN apt-get update && apt-get install -y \
    postgresql-14 postgresql-client-14 \
    curl wget git jq unzip ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ── Gitea 1.22.6 ─────────────────────────────────────────────────────────────
RUN wget -q -O /usr/local/bin/gitea \
    "https://dl.gitea.com/gitea/1.22.6/gitea-1.22.6-linux-amd64" \
    && chmod +x /usr/local/bin/gitea

# ── HashiCorp Vault 1.15.6 ────────────────────────────────────────────────────
RUN wget -q -O /tmp/vault.zip \
    "https://releases.hashicorp.com/vault/1.15.6/vault_1.15.6_linux_amd64.zip" \
    && unzip -q /tmp/vault.zip -d /usr/local/bin/ \
    && rm /tmp/vault.zip

# ── Woodpecker CI v3.4.0 (server + agent) ────────────────────────────────────
RUN wget -q -O /tmp/wp-server.tar.gz \
    "https://github.com/woodpecker-ci/woodpecker/releases/download/v3.4.0/woodpecker-server_linux_amd64.tar.gz" \
    && tar -xzf /tmp/wp-server.tar.gz -C /usr/local/bin/ \
    && rm /tmp/wp-server.tar.gz

RUN wget -q -O /tmp/wp-agent.tar.gz \
    "https://github.com/woodpecker-ci/woodpecker/releases/download/v3.4.0/woodpecker-agent_linux_amd64.tar.gz" \
    && tar -xzf /tmp/wp-agent.tar.gz -C /usr/local/bin/ \
    && rm /tmp/wp-agent.tar.gz

# ── Demo App binary ────────────────────────────────────────────────────────────
COPY --from=builder /demo-app /usr/local/bin/demo-app

# ── Scripts & config ──────────────────────────────────────────────────────────
COPY vault/setup.sh          /setup.sh
COPY demo-app/init.sql       /init.sql
COPY docker/vault-config.hcl /vault/config/config.hcl
COPY docker/gitea-app.ini    /etc/gitea/app.ini
COPY docker/entrypoint.sh    /entrypoint.sh
RUN chmod +x /setup.sh /entrypoint.sh

# Directory skeleton (populated at runtime via /data volume)
RUN mkdir -p /data/gitea/conf /data/gitea/repositories /data/gitea/log \
             /data/vault /data/woodpecker /data/logs /run/postgresql \
    && chown postgres:postgres /run/postgresql

VOLUME ["/data"]

# Gitea | Woodpecker UI | Vault UI | Demo App | Woodpecker gRPC
EXPOSE 3000 8000 8200 5000 9000

ENTRYPOINT ["/entrypoint.sh"]
