#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Corrige les problemes de connexions Redis sur node6 (version simplifiee)
#>

param(
    [string]$Node = "node6.lan",
    [string]$User = "pi"
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Correction des connexions Redis sur $Node" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Etape 1: Verifier l'etat actuel
Write-Host "1. Verification de l'etat actuel..." -ForegroundColor Yellow
ssh "${User}@${Node}" "redis-cli CONFIG GET maxclients"
ssh "${User}@${Node}" "redis-cli CONFIG GET timeout"
ssh "${User}@${Node}" "redis-cli INFO clients | grep connected_clients"

# Etape 2: Modifier la configuration a chaud
Write-Host "`n2. Modification de la configuration a chaud..." -ForegroundColor Yellow
ssh "${User}@${Node}" "redis-cli CONFIG SET maxclients 10000"
ssh "${User}@${Node}" "redis-cli CONFIG SET timeout 0"
ssh "${User}@${Node}" "redis-cli CONFIG SET tcp-keepalive 300"
ssh "${User}@${Node}" "redis-cli CONFIG SET protected-mode no"

# Etape 3: Sauvegarder la configuration
Write-Host "`n3. Sauvegarde de la configuration..." -ForegroundColor Yellow
ssh "${User}@${Node}" "redis-cli CONFIG REWRITE"

# Etape 4: Modifier le fichier de configuration directement
Write-Host "`n4. Modification du fichier de configuration..." -ForegroundColor Yellow

# Sauvegarder
ssh "${User}@${Node}" "sudo cp /etc/redis/redis.conf /etc/redis/redis.conf.backup.`$(date +%Y%m%d_%H%M%S)"

# Modifier avec sed
ssh "${User}@${Node}" "sudo sed -i 's/^#*maxclients.*/maxclients 10000/' /etc/redis/redis.conf"
ssh "${User}@${Node}" "sudo sed -i 's/^#*timeout.*/timeout 0/' /etc/redis/redis.conf"
ssh "${User}@${Node}" "sudo sed -i 's/^#*tcp-keepalive.*/tcp-keepalive 300/' /etc/redis/redis.conf"
ssh "${User}@${Node}" "sudo sed -i 's/^#*protected-mode.*/protected-mode no/' /etc/redis/redis.conf"
ssh "${User}@${Node}" "sudo sed -i 's/^#*bind.*/bind 0.0.0.0/' /etc/redis/redis.conf"

# S'assurer que les lignes existent meme si elles n'etaient pas la
ssh "${User}@${Node}" "grep -q '^maxclients' /etc/redis/redis.conf || echo 'maxclients 10000' | sudo tee -a /etc/redis/redis.conf > /dev/null"
ssh "${User}@${Node}" "grep -q '^timeout' /etc/redis/redis.conf || echo 'timeout 0' | sudo tee -a /etc/redis/redis.conf > /dev/null"
ssh "${User}@${Node}" "grep -q '^tcp-keepalive' /etc/redis/redis.conf || echo 'tcp-keepalive 300' | sudo tee -a /etc/redis/redis.conf > /dev/null"
ssh "${User}@${Node}" "grep -q '^protected-mode' /etc/redis/redis.conf || echo 'protected-mode no' | sudo tee -a /etc/redis/redis.conf > /dev/null"
ssh "${User}@${Node}" "grep -q '^bind' /etc/redis/redis.conf || echo 'bind 0.0.0.0' | sudo tee -a /etc/redis/redis.conf > /dev/null"

# Etape 5: Configurer les limites systeme
Write-Host "`n5. Configuration des limites systeme..." -ForegroundColor Yellow
ssh "${User}@${Node}" "sudo mkdir -p /etc/systemd/system/redis-server.service.d"
ssh "${User}@${Node}" "echo '[Service]' | sudo tee /etc/systemd/system/redis-server.service.d/limits.conf"
ssh "${User}@${Node}" "echo 'LimitNOFILE=65535' | sudo tee -a /etc/systemd/system/redis-server.service.d/limits.conf"
ssh "${User}@${Node}" "echo 'LimitNPROC=32768' | sudo tee -a /etc/systemd/system/redis-server.service.d/limits.conf"
ssh "${User}@${Node}" "sudo systemctl daemon-reload"

# Etape 6: Redemarrer Redis
Write-Host "`n6. Redemarrage de Redis..." -ForegroundColor Yellow
ssh "${User}@${Node}" "sudo systemctl restart redis-server"
Start-Sleep -Seconds 3

# Etape 7: Verifier
Write-Host "`n7. Verification..." -ForegroundColor Yellow
$pingResult = ssh "${User}@${Node}" "redis-cli ping"
if ($pingResult -eq "PONG") {
    Write-Host "Redis fonctionne!" -ForegroundColor Green
} else {
    Write-Host "Erreur: Redis ne repond pas" -ForegroundColor Red
    exit 1
}

# Etape 8: Afficher la nouvelle configuration
Write-Host "`n8. Nouvelle configuration:" -ForegroundColor Cyan
ssh "${User}@${Node}" "redis-cli CONFIG GET maxclients"
ssh "${User}@${Node}" "redis-cli CONFIG GET timeout"
ssh "${User}@${Node}" "redis-cli CONFIG GET tcp-keepalive"
ssh "${User}@${Node}" "redis-cli CONFIG GET protected-mode"
ssh "${User}@${Node}" "redis-cli INFO clients | grep connected_clients"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Correction terminee!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

