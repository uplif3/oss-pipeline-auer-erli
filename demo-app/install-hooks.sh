#!/bin/sh
# =============================================================================
# Installiert den gitleaks Pre-Commit Hook (zwei Varianten)
# Ausführen: sh install-hooks.sh
# =============================================================================

echo ""
echo "=== gitleaks Pre-Commit Hook Setup ==="
echo ""

# Variante 1: pre-commit Framework (empfohlen)
if command -v pre-commit > /dev/null 2>&1; then
    echo ">>> pre-commit Framework gefunden — installiere Hook..."
    pre-commit install
    echo "    ✓ Hook installiert via pre-commit Framework"
    echo "    Testen: pre-commit run --all-files"

# Variante 2: Manueller Hook (Fallback wenn pre-commit nicht installiert)
else
    echo ">>> pre-commit nicht gefunden — installiere manuellen Hook..."

    cat > .git/hooks/pre-commit << 'HOOK'
#!/bin/sh
# gitleaks pre-commit hook — scannt staged Changes auf Secrets

if ! command -v gitleaks > /dev/null 2>&1; then
    echo "⚠️  gitleaks nicht installiert — Hook übersprungen."
    echo "   Installieren: https://github.com/gitleaks/gitleaks#installing"
    exit 0
fi

echo "🔍 gitleaks — scanne staged Changes..."
gitleaks protect --staged --verbose

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Secret gefunden! Commit abgebrochen."
    echo "   1. Secret aus dem File entfernen"
    echo "   2. Secret rotieren/invalidieren!"
    echo "   3. git add <file> && git commit"
    exit 1
fi

echo "✅ Kein Secret gefunden — Commit erlaubt."
HOOK

    chmod +x .git/hooks/pre-commit
    echo "    ✓ Manueller Hook installiert unter .git/hooks/pre-commit"
fi

echo ""
echo "=== Installation abgeschlossen ==="
echo ""
echo "Defense in Depth:"
echo "  Stufe 1 (lokal):  Pre-Commit Hook  → stoppt vor git commit"
echo "  Stufe 2 (CI/CD):  gitleaks in Pipeline → stoppt vor Merge"
echo "  Stufe 3 (Secrets): Vault Dynamic Creds → kein Secret zum Leaken"
echo ""
