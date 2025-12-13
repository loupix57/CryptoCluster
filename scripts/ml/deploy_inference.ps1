# Script PowerShell pour déployer le système d'inference ML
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
Write-Host "DÉPLOIEMENT SYSTÈME D'INFERENCE ML"
Write-Host "============================================================"
Write-Host "Nœud ML (depuis nodes.yaml): $RemoteHost"
Write-Host "Hôte distant: ${RemoteUser}@${RemoteHost}"
Write-Host "Chemin distant: $RemotePath"
Write-Host "============================================================"

# 1. Créer le répertoire distant (avec sudo si nécessaire)
Write-Host "`n1. Création du répertoire distant..."
ssh "${RemoteUser}@${RemoteHost}" "sudo mkdir -p $RemotePath && sudo chown ${RemoteUser}:${RemoteUser} $RemotePath"

# 2. Copier le code du projet
Write-Host "`n2. Copie du code du projet..."
# Copier les répertoires nécessaires
$dirsToCopy = @(
    "config",
    "inventory",
    "scripts/ml",
    "ai"
)

foreach ($dir in $dirsToCopy) {
    if (Test-Path $dir) {
        Write-Host "  Copie: $dir"
        scp -r $dir "${RemoteUser}@${RemoteHost}:$RemotePath/"
    }
}

# 3. Créer le répertoire models (les modèles seront entraînés sur le nœud ML)
Write-Host "`n3. Création du répertoire models..."
ssh "${RemoteUser}@${RemoteHost}" "mkdir -p $RemotePath/models || sudo mkdir -p $RemotePath/models && sudo chown -R ${RemoteUser}:${RemoteUser} $RemotePath/models"
Write-Host "  Note: Les modèles seront entraînés directement sur ${RemoteHost}" -ForegroundColor Cyan

# 4. Copier le service systemd
Write-Host "`n4. Configuration du service systemd..."
scp "$PSScriptRoot/ml_inference.service" "${RemoteUser}@${RemoteHost}:/tmp/ml_inference.service"
ssh "${RemoteUser}@${RemoteHost}" "sudo mv /tmp/ml_inference.service /etc/systemd/system/"

# 5. Vérifier les dépendances Python
Write-Host "`n5. Vérification des dépendances Python..."
Write-Host "  Note: Utilisation de Python système (pas de venv/conda)" -ForegroundColor Cyan
ssh "${RemoteUser}@${RemoteHost}" @"
echo "Vérification des dépendances Python système..."
# Vérifier la version Python
python3 --version 2>/dev/null && echo "✓ Python détecté" || echo "✗ Python non trouvé"
# Vérifier les imports (les segmentation faults peuvent indiquer un problème de compatibilité)
# On essaie quand même pour voir ce qui fonctionne
python3 -c 'import redis' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ redis manquant' || echo '✓ redis (ou erreur autre)'
python3 -c 'import joblib' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ joblib manquant' || echo '✓ joblib (ou erreur autre)'
python3 -c 'import pandas' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ pandas manquant' || echo '✓ pandas (ou erreur autre)'
python3 -c 'import numpy' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ numpy manquant' || echo '✓ numpy (ou erreur autre)'
python3 -c 'import yaml' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ yaml manquant' || echo '✓ yaml (ou erreur autre)'
python3 -c 'import influxdb' 2>&1 | grep -q "ModuleNotFoundError" && echo '✗ influxdb manquant' || echo '✓ influxdb (ou erreur autre)'
"@
Write-Host "`n  Note: Les segmentation faults peuvent indiquer un problème de compatibilité" -ForegroundColor Yellow
Write-Host "  avec les bibliothèques optimisées. Vérifie que toutes les bibliothèques" -ForegroundColor Yellow
Write-Host "  sont compilées pour la même version de Python." -ForegroundColor Yellow

# 6. Recharger systemd et activer le service
Write-Host "`n6. Configuration du service..."
ssh "${RemoteUser}@${RemoteHost}" "sudo systemctl daemon-reload"
ssh "${RemoteUser}@${RemoteHost}" "sudo systemctl enable ml_inference.service"

Write-Host "`n============================================================"
Write-Host "DÉPLOIEMENT TERMINÉ"
Write-Host "============================================================"
Write-Host "`nPour démarrer le service:"
Write-Host "  ssh ${RemoteUser}@${RemoteHost} 'sudo systemctl start ml_inference.service'"
Write-Host "`nPour voir les logs:"
Write-Host "  ssh ${RemoteUser}@${RemoteHost} 'sudo journalctl -u ml_inference.service -f'"
Write-Host "`nPour arrêter le service:"
Write-Host "  ssh ${RemoteUser}@${RemoteHost} 'sudo systemctl stop ml_inference.service'"
Write-Host "============================================================"

