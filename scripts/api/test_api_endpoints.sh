#!/bin/bash
# Script de test des endpoints API avec curl
# Teste tous les endpoints de l'API CryptoCluster

# Configuration par défaut
BASE_URL="${BASE_URL:-http://localhost:8000}"
VERBOSE="${VERBOSE:-false}"

# Couleurs pour l'affichage
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Compteurs
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Fonction pour afficher un en-tête de section
print_header() {
    echo ""
    echo "========================================"
    echo -e "${CYAN}$1${NC}"
    echo "========================================"
}

# Fonction pour afficher le résultat d'un test
print_result() {
    local endpoint="$1"
    local status_code="$2"
    local success="$3"
    
    if [ "$success" = "true" ]; then
        echo -e "${GREEN}[OK]${NC} $endpoint"
        ((PASSED_TESTS++))
    else
        echo -e "${RED}[FAIL]${NC} $endpoint (Status: $status_code)"
        ((FAILED_TESTS++))
    fi
    ((TOTAL_TESTS++))
}

# Fonction pour tester un endpoint
test_endpoint() {
    local method="${1:-GET}"
    local endpoint="$2"
    local query_params="${3:-}"
    
    local url="${BASE_URL}${endpoint}"
    if [ -n "$query_params" ]; then
        url="${url}?${query_params}"
    fi
    
    # Encoder les paramètres pour curl
    url=$(echo "$url" | sed 's/ /%20/g')
    
    if [ "$method" = "GET" ]; then
        response=$(curl -s -w "\n%{http_code}" -X GET "$url" \
            -H "Accept: application/json" \
            -H "Content-Type: application/json" 2>&1)
    else
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$url" \
            -H "Accept: application/json" \
            -H "Content-Type: application/json" \
            -d "$4" 2>&1)
    fi
    
    # Extraire le code de statut (dernière ligne)
    status_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')
    
    # Vérifier le succès (2xx)
    if [ "$status_code" -ge 200 ] && [ "$status_code" -lt 300 ]; then
        print_result "$method $endpoint" "$status_code" "true"
        if [ "$VERBOSE" = "true" ]; then
            echo "  Response: ${body:0:200}..."
        fi
        return 0
    else
        print_result "$method $endpoint" "$status_code" "false"
        if [ "$VERBOSE" = "true" ]; then
            echo "  Error: $body"
        fi
        return 1
    fi
}

# Fonction pour tester un endpoint qui devrait échouer
test_endpoint_should_fail() {
    local method="${1:-GET}"
    local endpoint="$2"
    local query_params="${3:-}"
    
    local url="${BASE_URL}${endpoint}"
    if [ -n "$query_params" ]; then
        url="${url}?${query_params}"
    fi
    
    url=$(echo "$url" | sed 's/ /%20/g')
    
    response=$(curl -s -w "\n%{http_code}" -X GET "$url" \
        -H "Accept: application/json" \
        -H "Content-Type: application/json" 2>&1)
    
    status_code=$(echo "$response" | tail -n1)
    
    # Pour ce test, on veut que ça échoue (4xx ou 5xx)
    if [ "$status_code" -ge 400 ]; then
        print_result "$method $endpoint (should fail)" "$status_code" "true"
        return 0
    else
        print_result "$method $endpoint (should fail)" "$status_code" "false"
        return 1
    fi
}

echo ""
echo "========================================"
echo -e "${CYAN}Tests des endpoints API CryptoCluster${NC}"
echo "Base URL: $BASE_URL"
echo "========================================"

# ============================================================================
# 1. Health Check
# ============================================================================
print_header "1. Health Check"

test_endpoint "GET" "/api/health"

# ============================================================================
# 2. Root Endpoint
# ============================================================================
print_header "2. Root Endpoint"

test_endpoint "GET" "/"

# ============================================================================
# 3. Candles Endpoints
# ============================================================================
print_header "3. Candles Endpoints"

# 3.1 Liste des exchanges
test_endpoint "GET" "/api/exchanges"

# 3.2 Liste des symboles
test_endpoint "GET" "/api/symbols" "exchange=binance"

# 3.3 Récupérer des bougies
test_endpoint "GET" "/api/candles" "exchange=binance&symbol=BTC/USDT&timeframe=1h&limit=10"

# 3.4 Récupérer des bougies avec timeframe différent
test_endpoint "GET" "/api/candles" "exchange=binance&symbol=BTC/USDT&timeframe=1d&limit=5"

# 3.5 Dernière bougie
test_endpoint "GET" "/api/candles/latest" "exchange=binance&symbol=BTC/USDT&timeframe=1h"

# 3.6 Test avec un autre symbole
test_endpoint "GET" "/api/candles/latest" "exchange=binance&symbol=ETH/USDT&timeframe=1h"

# 3.7 Test avec limite maximale
test_endpoint "GET" "/api/candles" "exchange=binance&symbol=BTC/USDT&timeframe=1m&limit=100"

# 3.8 Test avec paramètres invalides (devrait échouer)
test_endpoint_should_fail "GET" "/api/candles" "exchange=binance&symbol=BTC/USDT&limit=100000"

# ============================================================================
# 4. Strategies Endpoints
# ============================================================================
print_header "4. Strategies Endpoints"

# 4.1 Liste des stratégies
test_endpoint "GET" "/api/strategies"

# 4.2 Détails d'une stratégie spécifique
test_endpoint "GET" "/api/strategies/engulfing"

# 4.3 Détails d'une autre stratégie
test_endpoint "GET" "/api/strategies/hammer_shooting_star"

# 4.4 Détails d'une troisième stratégie
test_endpoint "GET" "/api/strategies/three_soldiers_crows"

# 4.5 Test avec stratégie inexistante (devrait échouer)
test_endpoint_should_fail "GET" "/api/strategies/inexistante"

# ============================================================================
# 5. Signals Endpoints
# ============================================================================
print_header "5. Signals Endpoints"

# 5.1 Liste des signaux
test_endpoint "GET" "/api/signals"

# 5.2 Liste des signaux avec limite
test_endpoint "GET" "/api/signals" "limit=10"

# 5.3 Filtrer par exchange
test_endpoint "GET" "/api/signals" "exchange=binance"

# 5.4 Filtrer par symbole
test_endpoint "GET" "/api/signals" "symbol=BTC/USDT"

# 5.5 Filtrer par type de signal
test_endpoint "GET" "/api/signals" "signal_type=BUY"

# 5.6 Filtrer par plusieurs critères
test_endpoint "GET" "/api/signals" "exchange=binance&symbol=BTC/USDT&signal_type=BUY&limit=5"

# 5.7 Dernier signal
test_endpoint "GET" "/api/signals/latest"

# 5.8 Dernier signal avec filtre exchange
test_endpoint "GET" "/api/signals/latest" "exchange=binance"

# 5.9 Dernier signal avec filtre symbole
test_endpoint "GET" "/api/signals/latest" "symbol=BTC/USDT"

# ============================================================================
# 6. Tests d'erreurs (endpoints invalides)
# ============================================================================
print_header "6. Tests d'erreurs (endpoints invalides)"

# 6.1 Endpoint inexistant
test_endpoint_should_fail "GET" "/api/inexistant"

# 6.2 Candles sans paramètres requis
test_endpoint_should_fail "GET" "/api/candles"

# 6.3 Candles latest sans paramètres requis
test_endpoint_should_fail "GET" "/api/candles/latest"

# ============================================================================
# Résumé
# ============================================================================
echo ""
echo "========================================"
echo -e "${CYAN}Résumé des tests${NC}"
echo "========================================"
echo "Total de tests: $TOTAL_TESTS"
echo -e "${GREEN}Tests réussis: $PASSED_TESTS${NC}"
if [ $FAILED_TESTS -gt 0 ]; then
    echo -e "${RED}Tests échoués: $FAILED_TESTS${NC}"
else
    echo -e "${GREEN}Tests échoués: $FAILED_TESTS${NC}"
fi

if [ $TOTAL_TESTS -gt 0 ]; then
    SUCCESS_RATE=$((PASSED_TESTS * 100 / TOTAL_TESTS))
    echo "Taux de réussite: ${SUCCESS_RATE}%"
    
    if [ $SUCCESS_RATE -ge 80 ]; then
        echo -e "${GREEN}Taux de réussite excellent !${NC}"
    elif [ $SUCCESS_RATE -ge 50 ]; then
        echo -e "${YELLOW}Taux de réussite moyen.${NC}"
    else
        echo -e "${RED}Taux de réussite faible.${NC}"
    fi
fi

if [ $FAILED_TESTS -eq 0 ]; then
    echo ""
    echo -e "${GREEN}Tous les tests sont passés !${NC}"
    exit 0
else
    echo ""
    echo -e "${YELLOW}Certains tests ont échoué. Vérifie que l'API est démarrée et que les services (Redis, InfluxDB) sont accessibles.${NC}"
    exit 1
fi

