# Configuration de Node.js pour CryptoCluster Mobile

## Problème

npm n'est pas reconnu dans PowerShell, ce qui signifie que Node.js n'est pas installé ou n'est pas dans le PATH.

## Solution 1 : Installer Node.js (recommandé)

### Option A : Installation via le site officiel

1. Télécharger Node.js depuis https://nodejs.org/
   - Choisir la version LTS (Long Term Support)
   - Version recommandée : Node.js 18.x ou 20.x (Expo SDK 54 nécessite Node.js 18+)

2. Exécuter l'installateur :
   - Cocher l'option "Add to PATH" pendant l'installation
   - Suivre les instructions de l'installateur

3. Redémarrer PowerShell après l'installation

4. Vérifier l'installation :
```powershell
node --version
npm --version
```

### Option B : Installation via Chocolatey (si installé)

```powershell
choco install nodejs-lts
```

### Option C : Installation via winget (Windows 10/11)

```powershell
winget install OpenJS.NodeJS.LTS
```

## Solution 2 : Ajouter Node.js au PATH manuellement

Si Node.js est déjà installé mais pas dans le PATH :

1. Trouver l'emplacement de Node.js (généralement `C:\Program Files\nodejs\`)

2. Ajouter au PATH système :
   - Ouvrir "Variables d'environnement" dans Windows
   - Ajouter `C:\Program Files\nodejs\` au PATH système
   - Redémarrer PowerShell

3. Ou temporairement dans PowerShell :
```powershell
$env:PATH += ";C:\Program Files\nodejs\"
```

## Solution 3 : Utiliser npx directement

Si Node.js est installé mais npm n'est pas accessible, essayer npx :

```powershell
# Trouver où npx est installé
Get-ChildItem "C:\Program Files\nodejs\" -Filter "npx*" -ErrorAction SilentlyContinue

# Utiliser le chemin complet
& "C:\Program Files\nodejs\npx.cmd" expo start
```

## Après l'installation

Une fois Node.js installé et configuré :

1. Naviguer dans le dossier mobile :
```powershell
cd mobile
```

2. Installer les dépendances :
```powershell
npm install
```

3. Démarrer l'application :
```powershell
npm start
```

## Vérification

Pour vérifier que tout fonctionne :

```powershell
# Vérifier Node.js
node --version
# Devrait afficher : v18.x.x ou v20.x.x

# Vérifier npm
npm --version
# Devrait afficher : 9.x.x ou 10.x.x

# Vérifier Expo CLI
npx expo --version
```

## Dépannage supplémentaire

Si les problèmes persistent après l'installation :

1. Redémarrer complètement PowerShell (fermer et rouvrir)

2. Vérifier les variables d'environnement :
```powershell
$env:PATH -split ';' | Select-String -Pattern 'node'
```

3. Vérifier l'installation de Node.js :
```powershell
Test-Path "C:\Program Files\nodejs\node.exe"
```

4. Si Node.js est installé mais npm ne fonctionne pas, réinstaller Node.js en cochant toutes les options

