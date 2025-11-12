#!/usr/bin/env bash

# Démarrage du collector CryptoCluster sur Raspberry Pi
# - Active un venv si présent
# - Crée le dossier logs si absent
# - Lance start_collector.py

set -e

# Se placer à la racine du projet (là où se trouve ce script)
BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$BASE_DIR"

# Créer le dossier de logs
LOG_DIR="$BASE_DIR/logs"
mkdir -p "$LOG_DIR"

# Activer le venv (par défaut: /opt/cryptocluster/venv)
# Tu peux surcharger en exportant VENV_DIR avant d'appeler ce script.
VENV_DIR="${VENV_DIR:-/opt/cryptocluster/venv}"
if [ -d "$VENV_DIR" ]; then
  # shellcheck source=/dev/null
  source "$VENV_DIR/bin/activate"
  echo "Venv activé: $VENV_DIR"
else
  echo "Avertissement: venv introuvable: $VENV_DIR - utilisation du Python système"
fi

# S'assurer que le projet est dans le PYTHONPATH (utile pour les imports)
export PYTHONPATH="${PYTHONPATH:-/opt/cryptocluster:/var/lib/dispy:$BASE_DIR}"

echo "Démarrage du collector..."
exec python start_collector.py


