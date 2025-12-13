#!/bin/bash
# Script bash pour entraîner les modèles sur le nœud ML
# Utilise la configuration depuis nodes.yaml
# À exécuter directement sur le nœud ML ou via SSH

cd /opt/cryptocluster

# Configuration par défaut
EXCHANGE=${EXCHANGE:-binance}
SYMBOLS=${SYMBOLS:-"BTC/EUR ETH/EUR"}
TIMEFRAMES=${TIMEFRAMES:-"1m 5m"}
YEARS=${YEARS:-2}
OUTPUT_DIR=${OUTPUT_DIR:-/opt/cryptocluster/models}

echo "============================================================"
echo "ENTRAÎNEMENT MODÈLES ML"
echo "============================================================"
echo "Exchange: $EXCHANGE"
echo "Symboles: $SYMBOLS"
echo "Timeframes: $TIMEFRAMES"
echo "Années: $YEARS"
echo "Répertoire de sortie: $OUTPUT_DIR"
echo "============================================================"

python3 scripts/ml/train_models.py \
    --exchange "$EXCHANGE" \
    --symbols $SYMBOLS \
    --timeframes $TIMEFRAMES \
    --years "$YEARS" \
    --output-dir "$OUTPUT_DIR"

echo "============================================================"
echo "ENTRAÎNEMENT TERMINÉ"
echo "============================================================"

