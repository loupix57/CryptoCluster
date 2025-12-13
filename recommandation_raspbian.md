# Recommandation pour reformater le Raspberry Pi 5

## Version recommandee : Raspberry Pi OS (Debian Bookworm)

### Pourquoi cette version ?
- **Stable** : Version LTS (Long Term Support) bien testee
- **Python 3.11** : Version stable et bien supportee par toutes les bibliotheques IA
- **Compatible Raspberry Pi 5** : Optimisee pour le materiel
- **Support communautaire** : Grande communaute, beaucoup de documentation

### Options de telechargement

1. **Raspberry Pi OS avec desktop** (recommandee si tu veux une interface graphique)
   - Taille : ~2.5 GB
   - Inclut : Desktop, navigateur, outils de base
   - Python 3.11 preinstalle

2. **Raspberry Pi OS Lite** (recommandee pour serveur/IA)
   - Taille : ~500 MB
   - Pas de desktop, juste la ligne de commande
   - Plus rapide, moins de ressources utilisees
   - Python 3.11 preinstalle

### Lien de telechargement
- Site officiel : https://www.raspberrypi.com/software/operating-systems/
- Choisir : "Raspberry Pi OS (64-bit)" avec "Bookworm" (pas "Trixie")

### Apres installation

1. **Mise a jour initiale**
   ```bash
   sudo apt update
   sudo apt upgrade -y
   ```

2. **Installation des outils de base**
   ```bash
   sudo apt install -y git curl wget build-essential python3-pip python3-venv
   ```

3. **Verification Python**
   ```bash
   python3 --version  # Devrait afficher Python 3.11.x
   ```

4. **Installation des bibliotheques IA**
   - Utiliser un environnement virtuel (recommandee)
   - Les packages pip seront compatibles avec Python 3.11

### Alternatives (si besoin)

- **Ubuntu Server 24.04 LTS** : Tres stable, Python 3.12, mais moins optimise pour Raspberry Pi
- **Debian 12 (Bookworm)** : Base de Raspberry Pi OS, mais sans optimisations specifiques

### A eviter

- **Raspberry Pi OS Trixie** : Version testing, trop recente (c'est ce que tu avais)
- **Python 3.13** : Trop recent, beaucoup de bibliotheques pas encore compatibles
