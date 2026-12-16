# DECISIONS — Exercice 1 : Pipeline Batch

## 1. Choix de PostgreSQL

**Décision :** utiliser PostgreSQL 17 pour stocker les données brutes, normalisées et rejetées.

**Justification :** PostgreSQL offre des transactions, des contraintes d'intégrité, des index et le type JSONB. Il permet de conserver les données sources tout en structurant les données destinées à l'analyse.

**Alternative écartée :** conserver uniquement les résultats dans des fichiers CSV. Cette solution aurait limité les possibilités de contrôle d'intégrité, de requêtes analytiques et de gestion transactionnelle.

## 2. Utilisation de Docker Compose

**Décision :** conteneuriser PostgreSQL et le pipeline Python avec Docker Compose.

**Justification :** cette approche facilite la reproductibilité de l'environnement et permet de lancer le traitement avec une seule commande : `docker compose up`.

**Alternative écartée :** installer et configurer manuellement PostgreSQL et les dépendances Python sur chaque machine. Cette approche aurait augmenté les risques de différences de configuration entre environnements.

## 3. Identification des fichiers par empreinte de contenu

**Décision :** utiliser une empreinte cryptographique du contenu des fichiers pour identifier les imports déjà effectués.

**Justification :** deux fichiers contenant exactement les mêmes données peuvent avoir des noms différents. L'identification par contenu évite de réimporter inutilement un fichier simplement renommé.

**Alternative écartée :** identifier les fichiers uniquement par leur nom. Cette méthode ne détecterait pas correctement les fichiers renommés ou modifiés sous un nom existant.

**Limite :** une modification du contenu produit une nouvelle empreinte. Il reste donc nécessaire de contrôler les corrections avant leur réimportation.

## 4. Conservation des données brutes

**Décision :** conserver les lignes sources dans PostgreSQL au format JSONB.

**Justification :** cette conservation permet de retracer les transformations, de comparer les données initiales aux données normalisées et d'analyser les rejets.

**Alternative écartée :** remplacer directement les données sources par les données transformées. Cette méthode aurait réduit la traçabilité.

## 5. Séparation des données par schéma

**Décision :** organiser les données dans les schémas `staging`, `core` et `quarantaine`.

**Justification :** cette séparation distingue les données reçues, les données fiables destinées à l'exploitation et les enregistrements rejetés.

**Alternative écartée :** regrouper toutes les données dans une seule table, ce qui aurait rendu les responsabilités et les règles de gestion moins lisibles.

## 6. Gestion des doublons et des versions

**Décision :** distinguer les doublons stricts des conflits de versions et retenir la version valide la plus récente selon la date de saisie.

**Justification :** deux lignes identiques ne doivent pas produire deux observations. En revanche, des relevés portant le même identifiant mais présentant des contenus différents nécessitent un traitement spécifique.

**Alternative écartée :** supprimer toutes les lignes présentant un identifiant déjà rencontré. Cette méthode aurait pu supprimer une correction légitime ou une version plus récente.

## 7. Détection des valeurs aberrantes

**Décision :** utiliser un seuil statistique fondé sur la médiane du produit pour détecter les prix extrêmes.

**Justification :** la médiane est moins sensible aux valeurs extrêmes que la moyenne et constitue un indicateur adapté à une première détection des prix inhabituels.

**Alternative écartée :** utiliser uniquement la moyenne arithmétique ou des seuils fixes identiques pour tous les produits. Ces méthodes risqueraient de ne pas tenir compte des différences de niveaux de prix entre produits.

**Limite :** une variation réelle du marché peut être détectée comme une anomalie. Une validation métier complémentaire est donc nécessaire.

## 8. Traitement transactionnel

**Décision :** utiliser des transactions PostgreSQL pour sécuriser les opérations d'enregistrement.

**Justification :** en cas d'échec pendant une opération, la transaction permet de revenir à un état cohérent plutôt que de conserver un traitement partiellement enregistré.

**Alternative écartée :** effectuer des insertions indépendantes sans transaction, ce qui aurait rendu la reprise après erreur plus complexe.

## 9. Évolutions possibles pour des volumes importants

Si le volume atteignait plusieurs millions de lignes ou si les données arrivaient à une fréquence élevée, plusieurs évolutions pourraient être envisagées :

- stockage des fichiers bruts dans un système de stockage objet ;
- traitement distribué avec Apache Spark ;
- orchestration avec Apache Airflow ;
- partitionnement des tables PostgreSQL ;
- supervision des traitements et de la qualité des données ;
- traitement incrémental pour limiter les recalculs.

Ces évolutions ne sont pas nécessaires pour le périmètre actuel, mais constituent des pistes d'amélioration.
