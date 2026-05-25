# Setup Guide — CI/CD Demo Stack

Demo-Story: **„Vom geleakten Secret zur Zero-Trust Pipeline"**

```
Developer → Gitea → Woodpecker CI → Vault → Database
```

---

## Voraussetzungen

- Docker Desktop (running)
- Git

---

## Schritt 1 — Vorbereitung

```powershell
# .env Datei anlegen
Copy-Item .env.example .env
```

Im `.env` den `WOODPECKER_AGENT_SECRET` auf einen zufälligen Wert setzen (irgendetwas reicht für die Demo):
```
WOODPECKER_AGENT_SECRET=mein-geheimer-agent-string-123
```

---

## Schritt 2 — Infrastruktur starten (ohne Woodpecker)

```powershell
docker compose up -d gitea gitea-db vault demo-db
```

Warten bis alles läuft (~30 Sekunden):
```powershell
docker compose ps
```

---

## Schritt 3 — Gitea einrichten

1. Browser: **http://localhost:3000**
2. Auf "Register" klicken → Admin-Account anlegen (z.B. `admin` / `admin123`)
3. Nach dem Login: **Settings → Applications → OAuth2 Applications**
4. "Create OAuth2 Application":
   - **Application Name:** `Woodpecker CI`
   - **Redirect URI:** `http://localhost:8000/authorize`
   - → **Create Application**
5. **Client ID** und **Client Secret** kopieren

Im `.env` eintragen:
```
WOODPECKER_GITEA_CLIENT=<Client ID>
WOODPECKER_GITEA_SECRET=<Client Secret>
```

---

## Schritt 4 — Woodpecker starten

```powershell
docker compose up -d woodpecker-server woodpecker-agent
```

Browser: **http://localhost:8000** → mit Gitea-Account einloggen

---

## Schritt 5 — Vault konfigurieren

```powershell
# Vault Setup Script ausführen (konfiguriert DB Secrets + AppRole)
docker exec -e VAULT_TOKEN=root vault sh -c "$(Get-Content vault/vault-setup.sh -Raw)"
```

Alternativ — wenn vault CLI lokal installiert ist:
```powershell
$env:VAULT_ADDR = "http://localhost:8200"
$env:VAULT_TOKEN = "root"
sh vault/vault-setup.sh   # in Git Bash / WSL
```

Das Script gibt am Ende `VAULT_ROLE_ID` und `VAULT_SECRET_ID` aus → in `.env` eintragen.

**Vault UI:** http://localhost:8200 (Token: `root`)

---

## Schritt 6 — Demo-App als Git-Repo nach Gitea pushen

```powershell
cd demo-app

git init
git add .
git commit -m "Initial commit: demo Go app with SQL injection vuln"

# In Gitea: New Repository anlegen (z.B. "demo-app")
git remote add origin http://localhost:3000/admin/demo-app.git
git push -u origin main
```

Woodpecker erkennt das Repo automatisch und zeigt es in der UI.

---

## Schritt 7 — Woodpecker Secrets setzen

In der Woodpecker UI: **http://localhost:8000** → Repository `demo-app` → **Settings → Secrets**

| Name | Wert |
|------|------|
| `vault_role_id` | (aus vault-setup.sh Output) |
| `vault_secret_id` | (aus vault-setup.sh Output) |
| `claude_api_key` | (von https://console.anthropic.com/) |

---

## Schritt 8 — Pipeline triggern

Einen Commit pushen → Pipeline startet automatisch:

```powershell
# Kleinen Commit machen
echo "# trigger" >> README.md
git add README.md
git commit -m "Trigger pipeline"
git push
```

Woodpecker UI zeigt die laufende Pipeline.

---

## Demo-Story (Reihenfolge für die Präsentation)

### 1. Naive Pipeline zeigen (das Problem)
- Datei `pipeline-naive.yml` öffnen
- Hardcoded `DB_PASSWORD: supersecret123` zeigen
- Sagen: „Dieses Secret ist jetzt im Repo, in den Logs, in der Git-History"

### 2. gitleaks — Regex-Scanner

Pipeline läuft: Step `secret-scan` zeigt was geleaks findet / nicht findet.

Zeige die Schwäche: `password = "summer2025!"` wird NICHT erkannt (kein bekanntes Muster).

### 3. Claude AI Review — kontextbewusstes Scanning

Step `ai-review` schickt den Diff an Claude API.

Claude erkennt die SQL Injection in `main.go`:
```go
query := "SELECT * FROM users WHERE name = '" + name + "'"
```
→ Ausgabe: *"Potential SQL Injection vulnerability detected"*

### 4. Vault Integration — die richtige Lösung

Step `vault-deploy`:
- AppRole Auth → temporärer Vault Token
- Vault liest `database/creds/ci-role` → erstellt dynamischen DB-User
- Ausgabe zeigt Username + TTL (60s)
- DB-Verbindung mit dynamischen Credentials → **erfolgreich**

### 5. Vault UI live zeigen

http://localhost:8200 → **Secrets → database → leases**:
- Aktive Lease sichtbar
- Lease Duration: 60s
- Automatisch verfällt der User nach 60s

### 6. Angriff simulieren (optionaler Bonus-Step)

```powershell
# Credentials aus den Logs kopieren und manuell testen
docker exec -it demo-db psql -U <dynamic_user> -d appdb   # → funktioniert!

# 60 Sekunden warten...
Start-Sleep -Seconds 65

# Nochmal versuchen:
docker exec -it demo-db psql -U <dynamic_user> -d appdb
# → FATAL: password authentication failed
```

**Boom.** Short-lived credentials, reduced blast radius, Zero Trust.

---

## Ports Übersicht

| Service | URL | Credentials |
|---------|-----|-------------|
| Gitea | http://localhost:3000 | admin / admin123 |
| Woodpecker | http://localhost:8000 | Gitea OAuth |
| Vault | http://localhost:8200 | Token: `root` |
| Demo DB | localhost:5432 | postgres / postgres |

---

## Stack stoppen

```powershell
docker compose down

# Alles inkl. Volumes löschen (clean start):
docker compose down -v
```
