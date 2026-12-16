# Exercice 1 — Pipeline Batch de traitement des prix des marchés

## 1. Présentation

Cet exercice consiste à concevoir et mettre en œuvre un pipeline de traitement batch permettant de collecter, contrôler, nettoyer, normaliser et stocker des relevés de prix provenant de plusieurs fichiers CSV.

L'objectif est de produire des données fiables et exploitables pour l'analyse des prix des marchés, tout en conservant les données brutes et en assurant la traçabilité des enregistrements rejetés.

Le pipeline est conçu pour être reproductible et relançable sans réimporter inutilement les mêmes fichiers.

## 2. Architecture technique

Les principales technologies utilisées sont :

- Python 3.14 : développement du pipeline.
- Pandas : manipulation et transformation des données.
- PostgreSQL 17 : stockage des données brutes, normalisées et rejetées.
- Docker et Docker Compose : conteneurisation et orchestration des services.
- pytest : tests automatisés.

Le traitement suit les étapes suivantes :

1. Lecture des fichiers CSV et détection de leur encodage et séparateur.
2. Profilage et analyse des données sources.
3. Chargement des données brutes dans PostgreSQL.
4. Détection et traitement des doublons.
5. Normalisation des produits, unités et marchés.
6. Validation des prix, devises et dates.
7. Conversion des prix en XOF et dans une unité de référence.
8. Détection des valeurs aberrantes.
9. Enregistrement transactionnel des observations valides et des rejets.

## 3. Structure du projet

```text
exercice1_pipeline_batch/
├── data/
│   └── inbox/
│       ├── marches_ref.csv
│       ├── releves_prix_2026-10.csv
│       ├── releves_prix_2026-11.csv
│       ├── releves_prix_2026-12.csv
│       └── unites_conversion.csv
├── scripts/
│   ├── analyze_duplicates.py
│   ├── analyze_outliers.py
│   ├── check_duplicate_conflicts.py
│   ├── check_reference_coverage.py
│   ├── db_connection.py
│   ├── inspect_data.py
│   ├── inspect_prices.py
│   ├── inspect_references.py
│   ├── load_raw_data.py
│   ├── load_references.py
│   ├── normalization.py
│   ├── price_conversion.py
│   ├── profile_data.py
│   ├── test_db_connection.py
│   ├── test_normalization.py
│   ├── test_price_conversion.py
│   ├── test_unit_conversion.py
│   ├── transform_data.py
│   └── unit_conversion.py
├── sql/
│   ├── 01_schema.sql
│   ├── 02_migration_schemas.sql
│   └── 03_views.sql
├── tests/
│   ├── test_normalization.py
│   ├── test_pipeline_safety.py
│   ├── test_price_conversion.py
│   └── test_unit_conversion.py
├── .dockerignore
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── README.md
└── requirements.txt
```

Le fichier `.env` est créé localement à partir de `.env.example`. Il ne doit jamais être publié dans Git.

## 4. Installation et configuration

Prérequis :

- Docker installé et opérationnel.
- Docker Compose disponible.
- Les fichiers sources présents dans `data/inbox/`.

Depuis le dossier de l'exercice :

```powershell
cd exercice1_pipeline_batch
```

Créer le fichier de configuration local :

```powershell
Copy-Item .env.example .env
```

Modifier ensuite `.env` et définir un mot de passe adapté pour PostgreSQL.

Les variables de configuration sont :

- `POSTGRES_DB` : nom de la base de données.
- `POSTGRES_USER` : utilisateur PostgreSQL.
- `POSTGRES_PASSWORD` : mot de passe PostgreSQL.
- `POSTGRES_HOST` : hôte PostgreSQL.
- `POSTGRES_PORT` : port PostgreSQL.

Ne jamais publier le fichier `.env` ni ses identifiants.

## 5. Exécution avec Docker Compose

Le pipeline et PostgreSQL sont orchestrés par Docker Compose.

Depuis le dossier `exercice1_pipeline_batch`, lancer :

```powershell
docker compose up
```

Cette commande démarre PostgreSQL, attend que la base soit opérationnelle, puis exécute automatiquement le chargement des données brutes et leur transformation.

Le pipeline s'arrête après son traitement, tandis que PostgreSQL reste disponible.

Le port PostgreSQL exposé sur la machine hôte est `5434`.

Les données de la base sont conservées dans un volume Docker nommé `postgres_data`.

Les scripts SQL présents dans `sql/` définissent le schéma initial, les migrations et les vues analytiques lors de l'initialisation de la base.

Le traitement peut être relancé avec la même commande. Les fichiers déjà importés sont identifiés grâce à leur empreinte de contenu, ce qui évite leur réimportation inutile.

## 6. Modèle de données

Les données sont organisées en trois schémas PostgreSQL :

| Schéma | Table | Rôle |
|---|---|---|
| staging | imports | Suivi des fichiers importés et de leurs statistiques |
| staging | raw_releves | Conservation des lignes brutes au format JSONB |
| core | price_observations | Stockage des observations valides et normalisées |
| quarantaine | quarantine_records | Conservation des enregistrements rejetés et de leurs motifs |

Des index facilitent les recherches sur les dates, les marchés, les produits et les imports.

Deux vues analytiques sont également disponibles :

- `core.v_prix_mensuels` : synthèse mensuelle des prix par produit et marché.
- `core.v_alertes_hausse` : identification des hausses de prix dépassant le seuil défini dans la vue.

## 7. Règles de qualité des données

Le pipeline applique notamment les contrôles suivants :

- Détection des doublons stricts et des conflits de versions.
- Conservation de la version valide la plus récente selon la date de saisie.
- Normalisation des noms de produits et des codes marchés.
- Vérification des unités et des possibilités de conversion.
- Contrôle des prix manquants, invalides ou non positifs.
- Normalisation des devises et conversion de l'euro en XOF.
- Vérification de la cohérence des dates, notamment les dates futures.
- Détection des prix extrêmes à partir d'un seuil fondé sur la médiane du produit.

Les valeurs aberrantes sont identifiées lorsqu'elles dépassent cinq fois la médiane du produit ou sont inférieures à un cinquième de cette médiane.

Les enregistrements rejetés sont conservés dans `quarantaine.quarantine_records`, avec leurs motifs de rejet et les données sources associées.

Les doublons stricts éliminés avant validation ne sont pas comptabilisés comme des rejets.

## 8. Résultats obtenus

Le traitement des trois fichiers sources a produit les statistiques suivantes :

### 8.1 Statistiques d'importation

| Fichier | Lignes totales | Lignes valides | Lignes rejetées |
|---|---:|---:|---:|
| Octobre 2026 | 1 284 | 1 213 | 53 |
| Novembre 2026 | 1 230 | 1 134 | 78 |
| Décembre 2026 | 694 | 641 | 44 |
| **Total** | **3 208** | **2 988** | **175** |

### 8.2 Résultats de déduplication et de validation

| Indicateur | Résultat |
|---|---:|
| Lignes brutes chargées | 3 208 |
| Groupes contenant des doublons | 120 |
| Doublons stricts supprimés | 45 |
| Conflits de déduplication détectés | 0 |
| Observations après déduplication | 3 163 |
| Observations valides | 2 988 |
| Versions valides retenues pour l'enregistrement | 2 929 |
| Observations rejetées | 175 |
| Produits canoniques analysés | 10 |
| Prix extrêmes détectés | 14 |

Les 2 929 observations enregistrées présentent les propriétés suivantes :

- 2 929 identifiants uniques ;
- aucun prix non positif ;
- aucune date manquante.

La quarantaine contient également des enregistrements issus d'exécutions antérieures. Son volume total ne doit donc pas être confondu avec les rejets du dernier traitement.

### 8.3 Analyse mensuelle du prix du maïs

Les prix normalisés du maïs ont été regroupés par mois et analysés à partir de leur médiane nationale en XOF/kg.

| Mois | Nombre d'observations | Médiane nationale (XOF/kg) |
|---|---:|---:|
| Octobre 2026 | 129 | 238,00 |
| Novembre 2026 | 122 | 221,65 |
| Décembre 2026 | 58 | 216,00 |

Ces résultats permettent d'observer une diminution de la médiane du prix du maïs sur la période étudiée.

## 9. Tests automatisés

Les tests sont réalisés avec pytest dans l'environnement conteneurisé.

Depuis le dossier de l'exercice, exécuter :

```powershell
docker compose run --rm --entrypoint python pipeline -m pytest tests -v
```

Dernier résultat obtenu :

```text
22 passed
```

Les tests couvrent notamment :

- la normalisation des produits, unités et marchés ;
- la validation des prix et la gestion des devises ;
- les conversions vers les unités de référence ;
- la sécurité du chargement ;
- l'idempotence du traitement ;
- le retour arrière en cas d'échec.

## 10. Précautions et limites

- Conserver les fichiers CSV sources sans modification.
- Ne pas versionner le fichier `.env`.
- Ne pas supprimer le volume Docker `postgres_data` sans sauvegarde préalable.
- Vérifier les résultats du pipeline et les données en quarantaine avant toute exploitation analytique.
- Examiner les valeurs aberrantes avant de les considérer comme des erreurs métier.
- Conserver une trace des modifications apportées aux règles de transformation.

La détection statistique des valeurs aberrantes reste dépendante de la distribution des prix. Une variation réelle et importante du marché peut être considérée comme une anomalie. Une validation métier complémentaire est donc nécessaire avant toute exclusion définitive.

## 11. Améliorations envisageables

Pour traiter des volumes de données beaucoup plus importants, l'architecture pourrait évoluer vers :

- un stockage des fichiers bruts dans un système de stockage objet ;
- un traitement distribué avec Apache Spark ;
- une orchestration planifiée avec Apache Airflow ;
- un partitionnement des tables selon les dates ;
- une supervision des traitements et de la qualité des données ;
- une architecture incrémentale permettant de traiter uniquement les nouvelles données.

Ces évolutions permettraient de mieux répondre à une augmentation importante du volume et de la fréquence des relevés.