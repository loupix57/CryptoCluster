# Conversations Cursor

Ce dossier contient les conversations historiques avec Cursor AI qui ont aidé à développer le projet.

## Contenu

Ces fichiers documentent les discussions et solutions trouvées lors du développement :

### Architecture et Bases de Données
- **cursor_bases_de_donn_es_pour_donn_es_fi.md** : Bases de données pour données financières
- **cursor_database_cursor_bases_for_data.md** : Architecture des bases de données
- **cursor_d_velopper_une_architecture_pour.md** : Développement de l'architecture

### Frontend et Interface Web
- **cursor_d_veloppement_du_style_de_mise_e.md** : Développement du composant FullScreenChart et interface web
  - Création du composant graphique modulaire avec ECharts
  - Architecture avec hooks personnalisés (useChartData, useChartConfig)
  - Page multi-charts avec plusieurs graphiques simultanés
  - Design patterns (Custom Hooks, Builder Pattern, Separation of Concerns)
  - Migration de TradingView Lightweight Charts vers ECharts

- **Dashboard Modulaire avec Drag & Drop** (v0.8)
  - Création d'un système de dashboard modulaire permettant de combiner plusieurs composants
  - Système de grille responsive (12 colonnes) avec snap-to-grid
  - Drag & drop des widgets avec feedback visuel
  - Redimensionnement des widgets par poignée
  - Sauvegarde automatique du layout dans localStorage
  - Chargement automatique au démarrage avec spinner
  - Widgets disponibles : CandlestickChart, IndicatorsPanel, StrategiesManager
  - Menus interactifs intégrés (ajout de widgets, gestion des layouts)
  - Architecture modulaire avec séparation des responsabilités
  - Page d'accueil (`/`) : Dashboard modulaire
  - Page exemples (`/exemples`) : Exemples de graphiques ECharts

### Infrastructure et Déploiement
- **cursor_configure_dispy_worker_service.md** : Configuration du service Dispy worker
- **cursor_fix_dispy_timeout_and_deployment.md** : Correction du timeout Dispy et amélioration du déploiement
- **cursor_troubleshooting_dispy_worker_ser.md** : Dépannage du service Dispy worker

### Outils et Utilitaires
- **cursor_how_to_view_redis_key_values.md** : Visualisation des clés Redis
- **cursor_powershell_command_reference.md** : Référence des commandes PowerShell
- **cursor_powershell_script_section_discus.md** : Discussions sur les scripts PowerShell
- **cursor_affirmation_in_french.md** : Règles de communication en français

## Note

Ces fichiers sont des archives de conversations. Pour la documentation à jour, voir :
- `docs/README.md` - Documentation principale
- `docs/architecture_*.md` - Architecture du système
- `docs/scripts_*.md` - Guides des scripts

