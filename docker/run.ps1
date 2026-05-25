# =============================================================================
# CI/CD Demo Stack — Single Container Start Script
# =============================================================================

# Netzwerk erstellen (Pipeline-Container können den Stack über Service-Namen erreichen)
docker network create cicd-net 2>$null
if (-not $?) { Write-Host "Network 'cicd-net' already exists — OK" -ForegroundColor Gray }

# Container stoppen + entfernen falls noch laufend
docker stop cicd-demo 2>$null
docker rm   cicd-demo 2>$null

Write-Host ""
Write-Host "==> Starte CI/CD Demo Stack..." -ForegroundColor Cyan

docker run -d `
    --name cicd-demo `
    --network cicd-net `
    --network-alias vault `
    --network-alias demo-db `
    --network-alias demo-app `
    --network-alias gitea `
    --network-alias woodpecker-server `
    -v /var/run/docker.sock:/var/run/docker.sock `
    -v cicd-demo-data:/data `
    -p 3000:3000 `
    -p 8000:8000 `
    -p 8200:8200 `
    -p 5000:5000 `
    --cap-add IPC_LOCK `
    cicd-demo

if ($?) {
    Write-Host ""
    Write-Host "Container gestartet! Warte auf Initialisierung (~30s)..." -ForegroundColor Green
    Write-Host ""
    Write-Host "Logs verfolgen:" -ForegroundColor Yellow
    Write-Host "  docker logs -f cicd-demo"
    Write-Host ""
    Write-Host "Wenn bereit:" -ForegroundColor Yellow
    Write-Host "  Gitea:      http://localhost:3000  (admin / admin123)"
    Write-Host "  Woodpecker: http://localhost:8000"
    Write-Host "  Vault:      http://localhost:8200"
    Write-Host "  Demo App:   http://localhost:5000"
} else {
    Write-Host "Fehler beim Starten!" -ForegroundColor Red
}
