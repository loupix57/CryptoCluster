# Script PowerShell pour ajouter les clés Twitter OAuth 2.0 dans .env

$envFile = ".env"
$clientId = "SDZxWTV2bjdNSm9OR1ZXbzQzbjU6MTpjaQ"
$clientSecret = "ZvAxhN05piiYwaevB_tJHLSxNwdrWHAnBygk66MYcUn6xACxJD"

Write-Host "Ajout des cles Twitter OAuth 2.0 dans .env..." -ForegroundColor Cyan

# Vérifier si le fichier existe
if (-not (Test-Path $envFile)) {
    Write-Host "Creation du fichier .env depuis env_example.txt..." -ForegroundColor Yellow
    if (Test-Path "env_example.txt") {
        Copy-Item "env_example.txt" $envFile
        Write-Host "Fichier .env cree" -ForegroundColor Green
    } else {
        Write-Host "env_example.txt non trouve" -ForegroundColor Red
        exit 1
    }
}

# Lire le contenu
$content = Get-Content $envFile -Raw

# Vérifier si les clés existent déjà
if ($content -match "TWITTER_CLIENT_ID=") {
    # Remplacer les valeurs existantes
    $content = $content -replace "TWITTER_CLIENT_ID=.*", "TWITTER_CLIENT_ID=$clientId"
    $content = $content -replace "TWITTER_CLIENT_SECRET=.*", "TWITTER_CLIENT_SECRET=$clientSecret"
    Write-Host "Cles Twitter mises a jour" -ForegroundColor Green
} else {
    # Ajouter les clés après la section Twitter
    if ($content -match "TWITTER_BEARER_TOKEN=") {
        $content = $content -replace "(TWITTER_BEARER_TOKEN=)", "`$1`nTWITTER_CLIENT_ID=$clientId`nTWITTER_CLIENT_SECRET=$clientSecret"
    } elseif ($content -match "# TWITTER") {
        $pattern = "(TWITTER_API_SECRET=)"
        if ($content -match $pattern) {
            $content = $content -replace $pattern, "`$1`nTWITTER_CLIENT_ID=$clientId`nTWITTER_CLIENT_SECRET=$clientSecret"
        } else {
            $content += "`nTWITTER_CLIENT_ID=$clientId`nTWITTER_CLIENT_SECRET=$clientSecret`n"
        }
    } else {
        # Ajouter à la fin
        $content += "`n# Twitter OAuth 2.0`nTWITTER_CLIENT_ID=$clientId`nTWITTER_CLIENT_SECRET=$clientSecret`n"
    }
    Write-Host "Cles Twitter ajoutees" -ForegroundColor Green
}

# Écrire le fichier
Set-Content -Path $envFile -Value $content -NoNewline

Write-Host ""
Write-Host "Configuration terminee !" -ForegroundColor Green
Write-Host ""
Write-Host "Tu peux maintenant tester avec :" -ForegroundColor Cyan
Write-Host "python social_data/examples/basic_usage.py" -ForegroundColor White
