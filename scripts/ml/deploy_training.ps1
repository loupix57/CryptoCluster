# Script PowerShell pour déployer le code d'entraînement sur le nœud ML
# Utilise la configuration depuis nodes.yaml (ml_node)

param(
    [string]$RemoteUser = "pi",
    [string]$RemotePath = "/opt/cryptocluster"
)

# Charger la configuration depuis nodes.yaml
$nodesFile = "inventory/nodes.yaml"
if (-not (Test-Path $nodesFile)) {
    Write-Host "ERREUR: Fichier $nodesFile non trouvé" -ForegroundColor Red
    exit 1
}

# Parser le YAML (simple parsing)
$mlNode = $null
Get-Content $nodesFile | ForEach-Object {
    if ($_ -match "ml_node:\s*(.+)") {
        $mlNode = $matches[1].Trim()
    }
}

if (-not $mlNode) {
    Write-Host "ERREUR: ml_node non configuré dans nodes.yaml" -ForegroundColor Red
    exit 1
}

$RemoteHost = $mlNode

Write-Host "============================================================"
Write-Host "DÉPLOIEMENT CODE D'ENTRAÎNEMENT VERS NŒUD ML"
Write-Host "============================================================"
Write-Host "Nœud ML (depuis nodes.yaml): $RemoteHost"
Write-Host "Hôte distant: ${RemoteUser}@${RemoteHost}"
Write-Host "Chemin distant: $RemotePath"
Write-Host "============================================================"

# 1. Créer le répertoire distant (avec sudo si nécessaire)
Write-Host "`n1. Création du répertoire distant..."
ssh "${RemoteUser}@${RemoteHost}" "sudo mkdir -p $RemotePath && sudo chown ${RemoteUser}:${RemoteUser} $RemotePath"

# 2. Copier le code nécessaire pour l'entraînement
Write-Host "`n2. Copie du code..."
$dirsToCopy = @(
    "config",
    "inventory",
    "scripts/ml"
)

foreach ($dir in $dirsToCopy) {
    if (Test-Path $dir) {
        Write-Host "  Copie: $dir"
        # Créer le répertoire parent sur le serveur (avec sudo si nécessaire)
        $remoteDir = Join-Path $RemotePath (Split-Path $dir -Parent)
        ssh "${RemoteUser}@${RemoteHost}" "mkdir -p $remoteDir || sudo mkdir -p $remoteDir && sudo chown -R ${RemoteUser}:${RemoteUser} $remoteDir"
        scp -r $dir "${RemoteUser}@${RemoteHost}:$RemotePath/"
    }
}

# 3. Créer le répertoire models
Write-Host "`n3. Création du répertoire models..."
ssh "${RemoteUser}@${RemoteHost}" "mkdir -p $RemotePath/models || sudo mkdir -p $RemotePath/models && sudo chown -R ${RemoteUser}:${RemoteUser} $RemotePath/models"

# 4. Vérifier les dépendances Python
Write-Host "`n4. Vérification des dépendances Python..."
Write-Host "  Note: Utilisation de Python système (pas de venv/conda)" -ForegroundColor Cyan
ssh "${RemoteUser}@${RemoteHost}" @"
echo "Vérification des dépendances Python système..."
python3 --version 2>/dev/null && echo "✓ Python détecté" || echo "✗ Python non trouvé"
# Vérifier les imports (les segmentation faults peuvent indiquer un problème de compatibilité)
python3 -c 'import pandas' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ pandas manquant' || echo '✓ pandas (ou erreur autre)'
python3 -c 'import numpy' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ numpy manquant' || echo '✓ numpy (ou erreur autre)'
python3 -c 'import sklearn' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ sklearn manquant' || echo '✓ sklearn (ou erreur autre)'
python3 -c 'import joblib' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ joblib manquant' || echo '✓ joblib (ou erreur autre)'
python3 -c 'import influxdb' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ influxdb manquant' || echo '✓ influxdb (ou erreur autre)'
python3 -c 'import yaml' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ yaml manquant' || echo '✓ yaml (ou erreur autre)'
"@
Write-Host "`n  Note: Les segmentation faults peuvent indiquer un problème de compatibilité" -ForegroundColor Yellow
Write-Host "  avec les bibliothèques optimisées. Vérifie que toutes les bibliothèques" -ForegroundColor Yellow
Write-Host "  sont compilées pour la même version de Python." -ForegroundColor Yellow

Write-Host "`n============================================================"
Write-Host "DÉPLOIEMENT TERMINÉ"
Write-Host "============================================================"
Write-Host "`nPour entraîner les modèles sur ${RemoteHost}:"
Write-Host "  ssh ${RemoteUser}@${RemoteHost} 'cd $RemotePath && python3 scripts/ml/train_models.py --exchange binance --symbols BTC/EUR --timeframes 1m --years 2'"
Write-Host "============================================================"

