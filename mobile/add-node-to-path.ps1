# Script pour ajouter Node.js au PATH de manière permanente

$nodePath = "C:\Program Files\nodejs"

if (-not (Test-Path $nodePath)) {
    Write-Host "Erreur: Node.js n'est pas trouvé à $nodePath" -ForegroundColor Red
    exit 1
}

Write-Host "Ajout de Node.js au PATH système..." -ForegroundColor Yellow

# Obtenir le PATH système actuel
$currentPath = [Environment]::GetEnvironmentVariable("Path", "Machine")

# Vérifier si Node.js est déjà dans le PATH
if ($currentPath -like "*$nodePath*") {
    Write-Host "Node.js est déjà dans le PATH système" -ForegroundColor Green
} else {
    # Ajouter Node.js au PATH système
    $newPath = $currentPath + ";$nodePath"
    [Environment]::SetEnvironmentVariable("Path", $newPath, "Machine")
    Write-Host "Node.js a été ajouté au PATH système" -ForegroundColor Green
    Write-Host "Redémarrez PowerShell pour que les changements prennent effet" -ForegroundColor Yellow
}

# Ajouter aussi au PATH utilisateur
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$nodePath*") {
    $newUserPath = if ($userPath) { "$userPath;$nodePath" } else { $nodePath }
    [Environment]::SetEnvironmentVariable("Path", $newUserPath, "User")
    Write-Host "Node.js a été ajouté au PATH utilisateur" -ForegroundColor Green
}

Write-Host ""
Write-Host "Pour utiliser Node.js immédiatement dans cette session:" -ForegroundColor Cyan
Write-Host '$env:PATH += ";C:\Program Files\nodejs\"' -ForegroundColor Gray

