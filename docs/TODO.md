# TODO

Liste simple des prochaines grosses étapes du projet.

## Décisions techniques (notées)
- Pub/Sub: Redis Streams pour la persistance légère + Redis Pub/Sub pour le fan-out.
- API Python: FastAPI (REST + docs auto).
- Sockets: WebSocket natif avec FastAPI pour pousser bougies/indicateurs en temps réel.
- Front web: Next.js avec ECharts pour les graphiques (migration depuis Lightweight Charts effectuée).
- Node: viser Node 18 LTS (ou 20), éviter les versions obsolètes type Node 6.
- Évolution possible: NATS JetStream si besoin de durabilité/scale plus stricts.

## NATS JetStream - intérêt et quand l'utiliser
- Durabilité des messages: stockage persistant avec politique de rétention configurable (time, taille, nombre de messages).
- At-least-once avec ack et redelivery: évite la perte de messages en cas de panne de workers.
- Replay facile: consumers peuvent rejouer l'historique par offset/sequence/timestamp (utile pour backfill d'indicateurs).
- Consumer groups et pull/push: backpressure propre, scalabilité horizontale naturelle.
- Filtrage par sujets: routing fin via subjects et wildcards, idéal pour symboles/timeframes.
- Latence faible et footprint léger: plus simple à opérer que Kafka, plus robuste que Redis Pub/Sub pour la persistance.
- Observabilité: métriques et introspection natives (streams, consumers, lag).

Quand préférer NATS JetStream à Redis Streams:
- Besoin fort de relecture fiable et d'anti-perte sur pannes multi-noeuds.
- Plusieurs services hétérogènes consomment le même flux à des rythmes différents.
- Tu veux du contrôle strict sur l'ack, le backpressure et la reprise.

Quand rester sur Redis Streams:
- Mise en place rapide, peu d'opérations, volumétrie modérée.
- Tolérance à une persistance plus simple et moins de contraintes de relecture.

## Pub/Sub pour bougies et indicateurs
- Définir un bus d'événements (ex: Redis Pub/Sub ou NATS). 
- Émettre des messages à chaque nouvelle bougie par marché et timeframe.
- Normaliser le format des messages (timestamp, symbole, timeframe, OHLCV, source).
- Calculer des indicateurs en workers et publier leurs mises à jour.
- Ajouter un mode relecture/replay pour tester les flux.

## Interface web
- ✅ Démarrer une app web minimaliste pour visualiser bougies et indicateurs en temps réel (fait)
- ✅ Afficher un graphe bougie + overlays d'indicateurs avec ECharts (fait)
- ✅ Pages: tableau de bord avec exemples, graphique plein écran, multi-charts (fait)
- ✅ Composant modulaire réutilisable FullScreenChart (fait)
- 🔄 Consommer le flux pub/sub en live et historiser via API (en cours)
- 🔄 Intégration WebSocket pour mises à jour en temps réel (à faire)
- 🔄 Auth simple, configuration de marchés/timeframes côté UI (à faire)
- 🔄 Page état du cluster (à faire)


