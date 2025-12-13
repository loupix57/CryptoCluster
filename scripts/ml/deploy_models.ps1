# Script PowerShell pour déployer les modèles ML vers le nœud ML
# Utilise la configuration depuis nodes.yaml (ml_node)
# Note: Normalement les modèles sont entraînés directement sur le nœud ML

param(
    [string]$ModelsDir = "models",
    [string]$RemoteUser = "pi",
    [string]$RemotePath = "/opt/cryptocluster/models"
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
Write-Host "DÉPLOIEMENT DES MODÈLES ML VERS NŒUD ML"
Write-Host "============================================================"
Write-Host "Nœud ML (depuis nodes.yaml): $RemoteHost"
Write-Host "Répertoire local: $ModelsDir"
Write-Host "Hôte distant: ${RemoteUser}@${RemoteHost}"
Write-Host "Chemin distant: $RemotePath"
Write-Host "============================================================"

# Vérifier que le répertoire existe
if (-not (Test-Path $ModelsDir)) {
    Write-Host "ERREUR: Le répertoire $ModelsDir n'existe pas" -ForegroundColor Red
    exit 1
}

# Lister les fichiers .pkl
$modelFiles = Get-ChildItem -Path $ModelsDir -Filter "*.pkl" -Recurse
if ($modelFiles.Count -eq 0) {
    Write-Host "ERREUR: Aucun fichier .pkl trouvé dans $ModelsDir" -ForegroundColor Red
    Write-Host "Entraîne d'abord les modèles avec: python scripts/ml/train_models.py ..." -ForegroundColor Yellow
    exit 1
}

Write-Host "`nFichiers à déployer:"
foreach ($file in $modelFiles) {
    Write-Host "  - $($file.Name) ($([math]::Round($file.Length/1KB, 2)) KB)"
}

Write-Host "`nCréation du répertoire distant..."
ssh "${RemoteUser}@${RemoteHost}" "mkdir -p $RemotePath"

Write-Host "`nCopie des fichiers..."
foreach ($file in $modelFiles) {
    $relativePath = $file.FullName.Substring((Resolve-Path $ModelsDir).Path.Length + 1)
    $remoteFile = Join-Path $RemotePath $relativePath
    $remoteDir = Split-Path $remoteFile -Parent
    
    Write-Host "  Copie: $($file.Name) -> $remoteFile"
    ssh "${RemoteUser}@${RemoteHost}" "mkdir -p $remoteDir"
    scp $file.FullName "${RemoteUser}@${RemoteHost}:$remoteFile"
}

Write-Host "`nVérification des fichiers déployés..."
$remoteFiles = ssh "${RemoteUser}@${RemoteHost}" "find $RemotePath -name '*.pkl' | wc -l"
Write-Host "Fichiers .pkl sur ${RemoteHost}: $remoteFiles"

Write-Host "`n============================================================"
Write-Host "DÉPLOIEMENT TERMINÉ"
Write-Host "============================================================"

