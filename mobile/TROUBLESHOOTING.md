# Dépannage - Erreur metro-resolver

## Problème

L'erreur `Cannot find module 'metro-resolver'` indique que les dépendances Metro d'Expo ne sont pas correctement installées.

## Solution

### Option 1 : Réinstallation complète (recommandé)

1. Supprimer les dossiers et fichiers suivants :
```powershell
Remove-Item -Recurse -Force node_modules
Remove-Item -Force package-lock.json
```

2. Réinstaller les dépendances :
```powershell
npm install
```

3. Si l'erreur persiste, nettoyer le cache npm :
```powershell
npm cache clean --force
npm install
```

### Option 2 : Utiliser npx pour Expo

Si npm n'est pas dans le PATH, vous pouvez utiliser npx directement :

```powershell
npx expo start
```

### Option 3 : Vérifier l'installation de Node.js

1. Vérifier que Node.js est installé :
```powershell
node --version
npm --version
```

2. Si Node.js n'est pas installé, télécharger depuis https://nodejs.org/

3. Redémarrer le terminal après l'installation

### Option 4 : Utiliser le script d'installation

Exécuter le script PowerShell fourni :

```powershell
.\install-dependencies.ps1
```

## Notes

- `metro-resolver` est une dépendance transitive d'Expo et devrait être installée automatiquement
- Si le problème persiste, vérifier que vous utilisez une version récente de Node.js (18+)
- Expo SDK 54 nécessite Node.js 18 ou supérieur

## Vérification

Après l'installation, vérifier que les dépendances sont présentes :

```powershell
Test-Path "node_modules\metro-resolver"
```

Si le chemin existe, les dépendances sont installées correctement.

