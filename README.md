# Togo AI Lab 2026 — Test pratique Data Engineer

## Présentation

Ce dépôt regroupe les réalisations du test pratique de recrutement Data Engineer organisé dans le cadre du programme Togo AI Lab 2026.

Le test comporte deux exercices indépendants portant sur l'ingestion, le traitement, la validation, le stockage et l'exploitation des données.

## Organisation du dépôt

```text
togo-data-engineer-test/
├── exercice1_pipeline_batch/
│   ├── data/
│   ├── scripts/
│   ├── sql/
│   ├── tests/
│   ├── .dockerignore
│   ├── .env.example
│   ├── DECISIONS.md
│   ├── docker-compose.yml
│   ├── Dockerfile
│   ├── requirements.txt
│   └── README.md
│
├── exercice2_paiements_temps_reel/
│
├── .gitignore
└── README.md
```

## Exercice 1 — Pipeline Batch de traitement des prix des marchés

**Objectif :** concevoir un pipeline batch capable de traiter plusieurs fichiers CSV contenant des relevés de prix de marchés.

Principales fonctionnalités :

- Ingestion et conservation des données brutes.
- Profilage et analyse de la qualité des données.
- Déduplication des observations.
- Normalisation des produits, unités et marchés.
- Validation des prix, devises et dates.
- Conversion des prix en XOF et en unités de référence.
- Détection des valeurs aberrantes.
- Mise en quarantaine des enregistrements rejetés.
- Stockage dans PostgreSQL.

**Technologies :** Python, Pandas, PostgreSQL 17, Docker Compose et pytest.

**Tests automatisés :** 22 tests réussis.

Le lancement du pipeline est effectué depuis son dossier avec :

```powershell
cd exercice1_pipeline_batch
docker compose up
```

Les choix techniques, les résultats détaillés et les instructions d'exécution sont documentés dans :

- `exercice1_pipeline_batch/README.md`
- `exercice1_pipeline_batch/DECISIONS.md`

## Exercice 2 — Traitement des paiements en temps réel

**Objectif :** développer une solution de traitement de données de paiements en temps réel à partir des fichiers et des spécifications fournis.

La réalisation de cet exercice et sa documentation sont en cours.

Les détails techniques, les choix d'architecture, les tests et les procédures de lancement seront documentés dans `exercice2_paiements_temps_reel/`.

## Environnement d'exécution

Les deux exercices sont organisés indépendamment afin de permettre leur installation et leur exécution séparées.

Chaque exercice dispose de sa propre configuration et de sa documentation.

## Reproductibilité et sécurité

Les fichiers de configuration contenant des informations sensibles, notamment les mots de passe, ne doivent pas être publiés dans le dépôt.

Les fichiers `.env` sont locaux. Des fichiers `.env.example` servent de modèles de configuration.

Les données persistantes PostgreSQL sont conservées dans un volume Docker.

## Auteur

Projet réalisé dans le cadre du test pratique Data Engineer — Togo AI Lab 2026.
