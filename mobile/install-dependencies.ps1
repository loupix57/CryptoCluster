# Script PowerShell pour installer les dépendances de l'application mobile

Write-Host "Installation des dépendances pour CryptoCluster Mobile..." -ForegroundColor Green

# Vérifier si npm est disponible
$npmPath = Get-Command npm -ErrorAction SilentlyContinue

if (-not $npmPath) {
    Write-Host "Erreur: npm n'est pas trouvé dans le PATH." -ForegroundColor Red
    Write-Host "Veuillez installer Node.js depuis https://nodejs.org/" -ForegroundColor Yellow
    Write-Host "Ou ajouter npm au PATH de votre système." -ForegroundColor Yellow
    exit 1
}

Write-Host "npm trouvé: $($npmPath.Source)" -ForegroundColor Green

# Supprimer node_modules et package-lock.json s'ils existent
if (Test-Path "node_modules") {
    Write-Host "Suppression de node_modules..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force node_modules
}

if (Test-Path "package-lock.json") {
    Write-Host "Suppression de package-lock.json..." -ForegroundColor Yellow
    Remove-Item -Force package-lock.json
}

# Installer les dépendances
Write-Host "Installation des dépendances avec npm..." -ForegroundColor Green
npm install

if ($LASTEXITCODE -eq 0) {
    Write-Host "Installation terminée avec succès!" -ForegroundColor Green
    Write-Host "Vous pouvez maintenant lancer l'application avec: npm start" -ForegroundColor Cyan
} else {
    Write-Host "Erreur lors de l'installation." -ForegroundColor Red
    exit 1
}

