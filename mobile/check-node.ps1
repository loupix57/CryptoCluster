# Script de vérification de Node.js et npm

Write-Host "=== Vérification de Node.js et npm ===" -ForegroundColor Cyan
Write-Host ""

# Vérifier Node.js
Write-Host "1. Vérification de Node.js..." -ForegroundColor Yellow
$nodePath = Get-Command node -ErrorAction SilentlyContinue

if ($nodePath) {
    Write-Host "   ✓ Node.js trouvé : $($nodePath.Source)" -ForegroundColor Green
    $nodeVersion = node --version 2>&1
    Write-Host "   Version : $nodeVersion" -ForegroundColor Green
} else {
    Write-Host "   ✗ Node.js non trouvé" -ForegroundColor Red
    
    # Vérifier les emplacements communs
    $commonPaths = @(
        "C:\Program Files\nodejs\node.exe",
        "C:\Program Files (x86)\nodejs\node.exe",
        "$env:LOCALAPPDATA\Programs\nodejs\node.exe"
    )
    
    Write-Host "   Recherche dans les emplacements communs..." -ForegroundColor Yellow
    $found = $false
    foreach ($path in $commonPaths) {
        if (Test-Path $path) {
            Write-Host "   → Trouvé à : $path" -ForegroundColor Yellow
            Write-Host "   Ajoutez ce chemin au PATH pour l'utiliser" -ForegroundColor Yellow
            $found = $true
        }
    }
    
    if (-not $found) {
        Write-Host "   Node.js n'est pas installé" -ForegroundColor Red
        Write-Host "   Téléchargez-le depuis : https://nodejs.org/" -ForegroundColor Cyan
    }
}

Write-Host ""

# Vérifier npm
Write-Host "2. Vérification de npm..." -ForegroundColor Yellow
$npmPath = Get-Command npm -ErrorAction SilentlyContinue

if ($npmPath) {
    Write-Host "   ✓ npm trouvé : $($npmPath.Source)" -ForegroundColor Green
    $npmVersion = npm --version 2>&1
    Write-Host "   Version : $npmVersion" -ForegroundColor Green
} else {
    Write-Host "   ✗ npm non trouvé" -ForegroundColor Red
    
    if ($nodePath) {
        Write-Host "   npm devrait être installé avec Node.js" -ForegroundColor Yellow
        Write-Host "   Vérifiez : $($nodePath.Source | Split-Path -Parent)\npm.cmd" -ForegroundColor Yellow
    }
}

Write-Host ""

# Vérifier npx
Write-Host "3. Vérification de npx..." -ForegroundColor Yellow
$npxPath = Get-Command npx -ErrorAction SilentlyContinue

if ($npxPath) {
    Write-Host "   ✓ npx trouvé : $($npxPath.Source)" -ForegroundColor Green
} else {
    Write-Host "   ✗ npx non trouvé" -ForegroundColor Yellow
    Write-Host "   (npx est optionnel, peut être utilisé avec npx expo)" -ForegroundColor Gray
}

Write-Host ""

# Vérifier Expo
Write-Host "4. Vérification d'Expo..." -ForegroundColor Yellow
if ($npmPath) {
    try {
        $expoVersion = npx expo --version 2>&1
        Write-Host "   ✓ Expo CLI disponible" -ForegroundColor Green
        Write-Host "   Version : $expoVersion" -ForegroundColor Green
    } catch {
        Write-Host "   ⚠ Expo CLI non installé (sera installé automatiquement avec npx)" -ForegroundColor Yellow
    }
} else {
    Write-Host "   ✗ Impossible de vérifier Expo (npm requis)" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Fin de la vérification ===" -ForegroundColor Cyan

