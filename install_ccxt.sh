#!/bin/bash
# Script d'installation pour CCXT et dépendances
# À exécuter sur chaque nœud du cluster Raspberry Pi

echo "Installation de CCXT et dépendances pour DispyCluster..."

# Activer l'environnement conda si disponible
if command -v conda &> /dev/null; then
    echo "Activation de l'environnement conda dispycluster..."
    conda activate dispycluster
fi

# Installer les dépendances
echo "Installation des dépendances Python..."
pip install ccxt>=4.0.0
pip install python-dotenv>=1.0.0
pip install requests>=2.31.0

# Vérifier l'installation
echo "Vérification de l'installation..."
python -c "import ccxt; print(f'CCXT version: {ccxt.__version__}')"

echo "Installation terminée!"

