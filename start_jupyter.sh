#!/bin/bash
# Script pour demarrer Jupyter Lab sur le Raspberry Pi

echo "Demarrage de Jupyter Lab..."
echo "Acces via: http://node15.lan:8888"
echo "Appuyez sur Ctrl+C pour arreter"
echo ""

# Demarrer Jupyter Lab
jupyter lab --ip=0.0.0.0 --port=8888 --no-browser --allow-root

