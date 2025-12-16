# Démarrage rapide - CryptoCluster Mobile

## Problème résolu

Node.js était installé mais n'était pas dans le PATH de PowerShell.

## Solution appliquée

1. ✅ Ajout de Node.js au PATH temporairement pour cette session
2. ✅ Installation des dépendances avec `npm install`
3. ✅ Démarrage du serveur Expo

## Pour les prochaines fois

### Option 1 : Ajouter Node.js au PATH de manière permanente

Exécuter le script PowerShell (en tant qu'administrateur) :

```powershell
.\add-node-to-path.ps1
```

Puis redémarrer PowerShell.

### Option 2 : Ajouter manuellement au PATH

1. Ouvrir "Variables d'environnement" dans Windows
2. Ajouter `C:\Program Files\nodejs\` au PATH système
3. Redémarrer PowerShell

### Option 3 : Ajouter temporairement dans chaque session

Au début de chaque session PowerShell :

```powershell
$env:PATH += ";C:\Program Files\nodejs\"
```

## Commandes utiles

### Vérifier l'installation
```powershell
.\check-node.ps1
```

### Installer les dépendances
```powershell
npm install
```

### Démarrer l'application
```powershell
npm start
```

### Démarrer avec options
```powershell
npm start -- --android    # Pour Android
npm start -- --ios        # Pour iOS
npm start -- --web        # Pour le web
```

## Notes

- Node.js version installée : v25.2.1
- npm version : 11.6.2
- Expo SDK : 54.0.29

L'application devrait maintenant démarrer correctement !

