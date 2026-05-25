# Vom geleakten Secret zur Zero-Trust Pipeline

Demo-Projekt für das CI/CD-Modul an der FH OOe.  
Zeigt den Weg von hartkodierten Secrets hin zu einer vollautomatischen, Zero-Trust-fähigen Pipeline mit HashiCorp Vault.

---

## Stack

```
Developer
    │  git push
    ▼
 Gitea (Self-hosted Git)          http://localhost:3000
    │  Webhook
    ▼
 Woodpecker CI (Pipeline Runner)  http://localhost:8000
    │  AppRole Auth
    ▼
 HashiCorp Vault                  http://localhost:8200
    │  Dynamic Credentials (TTL 60s)
    ▼
 PostgreSQL (demo-db)             localhost:5432
    ▲
    │  Vault Creds
 Demo App (Go)                    http://localhost:5000
```

| Service | URL | Login |
|---|---|---|
| Gitea | http://localhost:3000 | admin / admin123 |
| Woodpecker CI | http://localhost:8000 | via Gitea OAuth |
| Vault UI | http://localhost:8200 | Token: aus `.env` |
| Demo App | http://localhost:5000 | — |
| PostgreSQL | localhost:5432 | postgres / postgres |

---

## Schnellstart

```bash
git clone https://github.com/uplif3/oss-pipeline-auer-erli.git
cd oss-pipeline-auer-erli
cp .env.example .env
```

Detaillierte Einrichtung (Gitea OAuth, Vault Setup, Woodpecker Secrets): **→ [SETUP.md](SETUP.md)**

---

## Die Demo-Story

### Problem: Naive Pipeline

`demo-app/pipeline-naive.yml` zeigt wie es **nicht** gemacht werden soll — hartcodiertes Datenbankpasswort direkt in der Pipeline-Config:

```yaml
environment:
  DB_PASSWORD: supersecret123   # ← im Repo, in der History, in den Logs
```

### Lösung: Zero-Trust Pipeline

`demo-app/.woodpecker.yml` — drei Steps, jeder macht genau einen Job:

```
secret-scan   gitleaks scannt den Commit auf bekannte Secret-Muster
              → Pipeline bricht ab wenn etwas gefunden wird (Hard Gate)

ai-review     Gemini AI reviewt den Code-Diff
              → Findet Schwachstellen wie SQL Injection, Plaintext-Passwörter
              → Jeder Step holt sich eigenständig einen Vault-Token (Zero Trust)

build         Go-Binary kompilieren
              → Schlägt fehl wenn der Code nicht baut
```

### Zero Trust in der App

Die Demo-App selbst verbindet sich mit der Datenbank **nicht** über statische Credentials, sondern über dynamische Vault-Credentials mit 60 Sekunden TTL:

1. App startet → holt Vault-Credentials → Login funktioniert
2. Nach 60s revoked Vault den DB-User → Login schlägt fehl (`503`)
3. Klick auf **Refresh** → neue Vault-Credentials → Login funktioniert wieder

```
http://localhost:5000
```

---

## App-Endpoints

| Endpoint | Methode | Beschreibung |
|---|---|---|
| `/` | GET | Demo-UI |
| `/login` | POST | Login gegen `users`-Tabelle (nutzt Vault-Creds) |
| `/refresh` | POST | Neue Vault-Credentials für App holen |
| `/status` | GET | Aktueller Vault-Credential-Status (TTL, User, Mode) |
| `/users` | GET | Alle User ausgeben |
| `/search?name=` | GET | ⚠️ Intentional SQL Injection (für AI Review Demo) |
| `/health` | GET | Healthcheck |

---

## Intentionale Schwachstellen (für den Demo-Effekt)

| Datei | Schwachstelle | Zweck |
|---|---|---|
| `demo-app/main.go` `/search` | SQL Injection via String-Konkatenation | Gemini AI Review soll es finden |
| `demo-app/init.sql` | Plaintext-Passwörter in der DB | Gemini AI Review soll es flaggen |
| `demo-app/pipeline-naive.yml` | Hartcodiertes Secret | Ausgangspunkt der Demo-Story |

---

## Projektstruktur

```
.
├── docker-compose.yml          Stack-Definition (alle Services)
├── .env.example                Template für Secrets (→ .env kopieren)
├── SETUP.md                    Schritt-für-Schritt Einrichtung
├── vault/
│   ├── config.hcl              Vault Server-Konfiguration
│   └── setup.sh                AppRole + Dynamic DB Role + KV einrichten
└── demo-app/
    ├── main.go                 Go-Webapp
    ├── init.sql                Demo-Datenbankschema
    ├── Dockerfile              Multi-stage Build
    ├── .woodpecker.yml         CI/CD Pipeline (secret-scan → ai-review → build)
    ├── pipeline-naive.yml      Negativ-Beispiel mit hardcoded Secret
    └── review.py               Gemini AI Code Review Script
```

---

## Voraussetzungen

- Docker Desktop
- Git
