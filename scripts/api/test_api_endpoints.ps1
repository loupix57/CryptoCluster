# Script de test des endpoints API avec curl
# Teste tous les endpoints de l'API CryptoCluster

param(
    [string]$BaseUrl = "http://localhost:8000",
    [switch]$Verbose
)

# Couleurs pour l'affichage
$ErrorColor = "Red"
$SuccessColor = "Green"
$InfoColor = "Cyan"
$WarningColor = "Yellow"

function Write-TestHeader {
    param([string]$Title)
    Write-Host "`n========================================" -ForegroundColor $InfoColor
    Write-Host $Title -ForegroundColor $InfoColor
    Write-Host "========================================" -ForegroundColor $InfoColor
}

function Write-TestResult {
    param(
        [string]$Endpoint,
        [int]$StatusCode,
        [string]$Response,
        [bool]$Success = $true,
        [double]$ResponseTime = 0
    )
    
    $status = if ($Success) { "OK" } else { "FAIL" }
    $color = if ($Success) { $SuccessColor } else { $ErrorColor }
    
    # Formater le temps de réponse
    $timeStr = if ($ResponseTime -lt 1000) {
        "$([math]::Round($ResponseTime, 2))ms"
    } else {
        "$([math]::Round($ResponseTime / 1000, 2))s"
    }
    
    # Afficher le code de statut même pour les échecs
    if ($Success) {
        Write-Host "[$status] $Endpoint ($timeStr)" -ForegroundColor $color
    } else {
        Write-Host "[$status] $Endpoint ($timeStr) - Status: $StatusCode" -ForegroundColor $color
    }
    
    if ($Verbose -and $Response) {
        Write-Host "  Status: $StatusCode" -ForegroundColor $InfoColor
        $responsePreview = if ($Response.Length -gt 200) { 
            $Response.Substring(0, 200) + "..." 
        } else { 
            $Response 
        }
        Write-Host "  Response: $responsePreview" -ForegroundColor Gray
    }
}

function Test-Endpoint {
    param(
        [string]$Method = "GET",
        [string]$Endpoint,
        [hashtable]$QueryParams = @{},
        [string]$Body = $null,
        [switch]$ShouldFail
    )
    
    $url = "$BaseUrl$Endpoint"
    
    # Ajouter les paramètres de requête
    if ($QueryParams.Count -gt 0) {
        $queryString = ($QueryParams.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" }) -join "&"
        $url = "$url?$queryString"
    }
    
    # Mesurer le temps de réponse
    $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
    
    try {
        $headers = @{
            "Accept" = "application/json"
            "Content-Type" = "application/json"
        }
        
        if ($Method -eq "GET") {
            $response = Invoke-WebRequest -Uri $url -Method $Method -Headers $headers -ErrorAction Stop
        } else {
            $response = Invoke-WebRequest -Uri $url -Method $Method -Headers $headers -Body $Body -ErrorAction Stop
        }
        
        $stopwatch.Stop()
        $responseTime = $stopwatch.Elapsed.TotalMilliseconds
        
        $statusCode = $response.StatusCode
        $success = $statusCode -ge 200 -and $statusCode -lt 300
        
        # Si on attend un échec, un code 2xx est un échec du test
        if ($ShouldFail) {
            $success = $false
            Write-TestResult -Endpoint "$Method $Endpoint (devrait échouer)" -StatusCode $statusCode -Response $response.Content -Success $false -ResponseTime $responseTime
        } else {
            Write-TestResult -Endpoint "$Method $Endpoint" -StatusCode $statusCode -Response $response.Content -Success $success -ResponseTime $responseTime
        }
        
        return @{
            Success = if ($ShouldFail) { -not $success } else { $success }
            StatusCode = $statusCode
            Content = $response.Content
            ResponseTime = $responseTime
        }
    } catch {
        $stopwatch.Stop()
        $responseTime = $stopwatch.Elapsed.TotalMilliseconds
        
        $statusCode = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
        
        # Si on attend un échec, un code 4xx ou 5xx est un succès du test
        if ($ShouldFail) {
            $success = $statusCode -ge 400
            Write-TestResult -Endpoint "$Method $Endpoint (devrait échouer)" -StatusCode $statusCode -Response $_.Exception.Message -Success $success -ResponseTime $responseTime
        } else {
            Write-TestResult -Endpoint "$Method $Endpoint" -StatusCode $statusCode -Response $_.Exception.Message -Success $false -ResponseTime $responseTime
        }
        
        return @{
            Success = if ($ShouldFail) { $statusCode -ge 400 } else { $false }
            StatusCode = $statusCode
            Content = $_.Exception.Message
            ResponseTime = $responseTime
        }
    }
}

# Compteurs de résultats (script scope pour être accessibles dans les fonctions)
$script:totalTests = 0
$script:passedTests = 0
$script:failedTests = 0
$script:responseTimes = @()  # Liste pour stocker tous les temps de réponse

# Fonction helper pour exécuter un test et enregistrer les résultats
function Run-Test {
    param(
        [scriptblock]$TestBlock
    )
    $result = & $TestBlock
    $script:totalTests++
    if ($result.Success) { 
        $script:passedTests++ 
    } else { 
        $script:failedTests++ 
    }
    if ($result.ResponseTime) { 
        $script:responseTimes += $result.ResponseTime 
    }
    return $result
}

Write-Host "`n========================================" -ForegroundColor $InfoColor
Write-Host "Tests des endpoints API CryptoCluster" -ForegroundColor $InfoColor
Write-Host "Base URL: $BaseUrl" -ForegroundColor $InfoColor
Write-Host "========================================" -ForegroundColor $InfoColor
Write-Host ""
Write-Host "Note: Certains tests peuvent échouer si InfluxDB ou Redis ne sont pas accessibles." -ForegroundColor $WarningColor
Write-Host "C'est normal si tu testes depuis Windows et que les services sont sur un Raspberry Pi." -ForegroundColor $WarningColor
Write-Host ""

# ============================================================================
# 1. Health Check
# ============================================================================
Write-TestHeader "1. Health Check"

$result = Run-Test { Test-Endpoint -Endpoint "/api/health" }

# ============================================================================
# 2. Root Endpoint
# ============================================================================
Write-TestHeader "2. Root Endpoint"

$result = Run-Test { Test-Endpoint -Endpoint "/" }

# ============================================================================
# 3. Candles Endpoints
# ============================================================================
Write-TestHeader "3. Candles Endpoints"

# 3.1 Liste des exchanges
$result = Run-Test { Test-Endpoint -Endpoint "/api/exchanges" }

# 3.2 Liste des symboles (nécessite un exchange)
# On teste avec binance par défaut
$result = Run-Test { Test-Endpoint -Endpoint "/api/symbols" -QueryParams @{exchange = "binance"} }

# 3.3 Récupérer des bougies
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles" -QueryParams @{
    exchange = "binance"
    symbol = "BTC/USDT"
    timeframe = "1h"
    limit = "10"
} }

# 3.4 Récupérer des bougies avec timeframe différent
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles" -QueryParams @{
    exchange = "binance"
    symbol = "BTC/USDT"
    timeframe = "1d"
    limit = "5"
} }

# 3.5 Dernière bougie
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles/latest" -QueryParams @{
    exchange = "binance"
    symbol = "BTC/USDT"
    timeframe = "1h"
} }

# 3.6 Test avec un autre symbole
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles/latest" -QueryParams @{
    exchange = "binance"
    symbol = "ETH/USDT"
    timeframe = "1h"
} }

# 3.7 Test avec limite maximale
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles" -QueryParams @{
    exchange = "binance"
    symbol = "BTC/USDT"
    timeframe = "1m"
    limit = "100"
} }

# 3.8 Test avec paramètres invalides (devrait échouer)
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles" -QueryParams @{
    exchange = "binance"
    symbol = "BTC/USDT"
    limit = "100000"
} -ShouldFail }

# ============================================================================
# 4. Strategies Endpoints
# ============================================================================
Write-TestHeader "4. Strategies Endpoints"

# 4.1 Liste des stratégies
$result = Run-Test { Test-Endpoint -Endpoint "/api/strategies" }

# 4.2 Détails d'une stratégie spécifique
$result = Run-Test { Test-Endpoint -Endpoint "/api/strategies/engulfing" }

# 4.3 Détails d'une autre stratégie
$result = Run-Test { Test-Endpoint -Endpoint "/api/strategies/hammer_shooting_star" }

# 4.4 Détails d'une troisième stratégie
$result = Run-Test { Test-Endpoint -Endpoint "/api/strategies/three_soldiers_crows" }

# 4.5 Test avec stratégie inexistante (devrait échouer)
$result = Run-Test { Test-Endpoint -Endpoint "/api/strategies/inexistante" -ShouldFail }

# ============================================================================
# 5. Signals Endpoints
# ============================================================================
Write-TestHeader "5. Signals Endpoints"

# 5.1 Liste des signaux
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals" }

# 5.2 Liste des signaux avec limite
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals" -QueryParams @{limit = "10"} }

# 5.3 Filtrer par exchange
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals" -QueryParams @{exchange = "binance"} }

# 5.4 Filtrer par symbole
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals" -QueryParams @{symbol = "BTC/USDT"} }

# 5.5 Filtrer par type de signal
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals" -QueryParams @{signal_type = "BUY"} }

# 5.6 Filtrer par plusieurs critères
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals" -QueryParams @{
    exchange = "binance"
    symbol = "BTC/USDT"
    signal_type = "BUY"
    limit = "5"
} }

# 5.7 Dernier signal
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals/latest" }

# 5.8 Dernier signal avec filtre exchange
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals/latest" -QueryParams @{exchange = "binance"} }

# 5.9 Dernier signal avec filtre symbole
$result = Run-Test { Test-Endpoint -Endpoint "/api/signals/latest" -QueryParams @{symbol = "BTC/USDT"} }

# ============================================================================
# 6. Tests d'erreurs (endpoints invalides)
# ============================================================================
Write-TestHeader "6. Tests d'erreurs (endpoints invalides)"

# 6.1 Endpoint inexistant
$result = Run-Test { Test-Endpoint -Endpoint "/api/inexistant" -ShouldFail }

# 6.2 Candles sans paramètres requis
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles" -ShouldFail }

# 6.3 Candles latest sans paramètres requis
$result = Run-Test { Test-Endpoint -Endpoint "/api/candles/latest" -ShouldFail }

# ============================================================================
# Résumé
# ============================================================================
Write-Host "`n========================================" -ForegroundColor $InfoColor
Write-Host "Résumé des tests" -ForegroundColor $InfoColor
Write-Host "========================================" -ForegroundColor $InfoColor
Write-Host "Total de tests: $script:totalTests" -ForegroundColor $InfoColor
Write-Host "Tests réussis: $script:passedTests" -ForegroundColor $SuccessColor
Write-Host "Tests échoués: $script:failedTests" -ForegroundColor $(if ($script:failedTests -gt 0) { $ErrorColor } else { $SuccessColor })

$successRate = if ($script:totalTests -gt 0) { [math]::Round(($script:passedTests / $script:totalTests) * 100, 2) } else { 0 }
Write-Host "Taux de réussite: $successRate%" -ForegroundColor $(if ($successRate -ge 80) { $SuccessColor } elseif ($successRate -ge 50) { $WarningColor } else { $ErrorColor })

# Statistiques des temps de réponse
if ($script:responseTimes.Count -gt 0) {
    Write-Host ""
    Write-Host "Statistiques des temps de réponse:" -ForegroundColor $InfoColor
    $avgTime = ($script:responseTimes | Measure-Object -Average).Average
    $minTime = ($script:responseTimes | Measure-Object -Minimum).Minimum
    $maxTime = ($script:responseTimes | Measure-Object -Maximum).Maximum
    
    $avgTimeStr = if ($avgTime -lt 1000) { "$([math]::Round($avgTime, 2))ms" } else { "$([math]::Round($avgTime / 1000, 2))s" }
    $minTimeStr = if ($minTime -lt 1000) { "$([math]::Round($minTime, 2))ms" } else { "$([math]::Round($minTime / 1000, 2))s" }
    $maxTimeStr = if ($maxTime -lt 1000) { "$([math]::Round($maxTime, 2))ms" } else { "$([math]::Round($maxTime / 1000, 2))s" }
    
    Write-Host "  Temps moyen: $avgTimeStr" -ForegroundColor $InfoColor
    Write-Host "  Temps minimum: $minTimeStr" -ForegroundColor $SuccessColor
    Write-Host "  Temps maximum: $maxTimeStr" -ForegroundColor $(if ($maxTime -gt 5000) { $WarningColor } else { $InfoColor })
}

if ($script:failedTests -eq 0) {
    Write-Host "`nTous les tests sont passés !" -ForegroundColor $SuccessColor
    exit 0
} else {
    Write-Host "`nCertains tests ont échoué. Vérifie que l'API est démarrée et que les services (Redis, InfluxDB) sont accessibles." -ForegroundColor $WarningColor
    exit 1
}

