# Exercice 2 — Suivi en quasi temps réel des paiements

## 1. Présentation

Cette preuve de concept met en place un système de collecte et de traitement des événements de paiement d'une plateforme de services administratifs en ligne.

Elle vise à suivre l'évolution des transactions, produire des indicateurs, détecter les dégradations et conserver les événements pour assurer leur traçabilité.

L'implémentation prend en compte deux versions du format des événements, les doublons, les événements désordonnés et les messages invalides.

## 2. Technologies utilisées

- Python : normalisation et traitement des événements.
- FastAPI : réception des événements.
- PostgreSQL 17 : stockage et exploitation des données.
- Docker Compose : orchestration des services.

## 3. Architecture générale

1. Le simulateur transmet les événements à l'API.
2. L'API enregistre les événements bruts dans PostgreSQL.
3. Le worker récupère les événements en attente.
4. Il normalise les formats v1 et v2.
5. Les événements valides sont enregistrés dans les tables canoniques.
6. Les transactions et indicateurs sont actualisés.
7. Les événements invalides sont isolés en quarantaine.


## 4. Démarrage

Depuis la racine du dépôt, démarrer les services :

```powershell
docker compose -f .\exercice2_paiements_temps_reel\docker-compose.yml up -d --build
```

Vérifier les conteneurs :

```powershell
docker compose -f .\exercice2_paiements_temps_reel\docker-compose.yml ps
```

Vérifier la disponibilité de l'API :

```powershell
Invoke-RestMethod http://localhost:8000/health
```

## 5. Simulation des événements

Depuis la racine du dépôt, lancer :

```powershell
python .\exercice2_paiements_temps_reel\scripts\simulateur.py --file .\exercice2_paiements_temps_reel\data\paiements_eservices_2026-11.jsonl --url http://localhost:8000/events
```

Le simulateur transmet les événements du fichier JSONL à l'API. Le débit réel dépend des ressources disponibles et des performances des composants. Le débit cible de 300 événements par seconde reste à mesurer et à valider.


## 6. Vérification des données

Consulter le nombre d'événements par statut :

```sql
SELECT processing_status, COUNT(*) FROM raw_events GROUP BY processing_status;
```

Consulter les événements normalisés :

```sql
SELECT event_type, COUNT(*) FROM canonical_events GROUP BY event_type;
```

## 7. Fiabilité et reprise

L API enregistre les événements bruts dans PostgreSQL avant leur traitement. Le worker récupère les événements en attente. Après un redémarrage, il peut reprendre le traitement des événements enregistrés.

La déduplication repose sur une contrainte d'unicité de l'identifiant event_id dans canonical_events.

Une démonstration est disponible dans reliability/demo_reprise.ps1. Elle vérifie la reprise après arrêt du worker et la déduplication : deux événements bruts reçus pour un seul événement canonique. Les messages invalides sont conservés dans une table de quarantaine avec leur motif de rejet.

## 8. Limites et perspectives

Cette réalisation est une preuve de concept. Avant une mise en production, plusieurs points devront être renforcés :

- Mesurer le délai réel de production des indicateurs et des alertes.
- Tester la capacité à soutenir 300 événements par seconde.
- Mettre en place une politique effective de sauvegarde et de conservation pendant cinq ans.
- Intégrer complètement le rapprochement TMoney au traitement.
- Renforcer la supervision opérationnelle.

## 9. Documentation complémentaire

- ARCHITECTURE.md : architecture, flux de traitement, fiabilité et dimensionnement.
- DECISIONS.md : justification des choix techniques et alternatives étudiées.

