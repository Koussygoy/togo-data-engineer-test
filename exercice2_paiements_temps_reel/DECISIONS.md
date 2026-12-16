# DECISIONS — Suivi des paiements des e-services

## 1. Choix de l'architecture

La solution repose sur Python et PostgreSQL, déployés avec Docker Compose. Ce choix privilégie une architecture simple à installer, à comprendre et à maintenir par une équipe opérationnelle réduite.

Python assure la réception, la normalisation et le traitement des événements. PostgreSQL assure leur persistance, la déduplication, le suivi de l'état des transactions et le calcul des indicateurs.

## 2. Choix de PostgreSQL plutôt qu'Apache Kafka

Apache Kafka constitue une solution pertinente pour des architectures de streaming distribuées et des débits élevés. Cependant, son exploitation nécessite davantage de compétences et de supervision.

Compte tenu des contraintes du prototype (8 vCPU, 32 Go de RAM et une équipe de deux personnes), PostgreSQL permet de centraliser durablement les événements et leur traitement sans introduire immédiatement une infrastructure distribuée.

Kafka pourra être envisagé si les tests démontrent que PostgreSQL ne permet plus de respecter les objectifs de débit et de latence.

## 3. Normalisation des événements

Les deux versions du format source sont converties vers un schéma canonique commun. Cette approche évite de multiplier les traitements métier selon la version du producteur.

Les dates sont converties en UTC, les montants XOF sont représentés par des entiers après validation et les canaux sont harmonisés à partir du fournisseur de paiement.

## 4. Déduplication et fiabilité

Chaque événement valide est identifié par son identifiant métier. Une contrainte d'unicité en base de données empêche qu'un même événement produise plusieurs effets métier.

Le système privilégie une livraison au moins une fois et une application effectivement unique des effets métier grâce à la déduplication transactionnelle.

La réception durable des messages, leur traitement et la mise à jour des résultats doivent être séparés afin de permettre une reprise après interruption.

## 5. Événements tardifs et état des transactions

Les événements sont traités selon leur date métier et non uniquement selon leur ordre d'arrivée. Un événement tardif peut donc entraîner le recalcul de l'état d'une transaction et des indicateurs concernés.

Les montants à l'initiation et à la réussite sont conservés séparément. Toute différence est signalée pour permettre son analyse sans altérer les données sources.

## 6. Quarantaine et conservation

Les messages illisibles ou non conformes sont conservés dans une zone de quarantaine avec leur contenu brut et un motif explicite de rejet. Cette traçabilité facilite leur analyse et leur correction.

Les événements bruts sont persistés dans PostgreSQL afin de permettre les audits et la reprise des messages en attente après une interruption du worker. La durée cible de conservation est de cinq ans. La mise en place d'une politique effective de rétention, de sauvegarde et de restauration sur cette durée, ainsi que le rejeu historique complet des événements déjà traités, reste à réaliser et à valider en production.

## 7. Limites et évolutions

Cette architecture constitue un compromis adapté au prototype et aux contraintes connues. Ses performances et ses garanties doivent être vérifiées par des tests reproductibles.

Les évolutions possibles comprennent le partitionnement des données, l'optimisation des requêtes, l'augmentation des ressources et la séparation des traitements. Une solution de streaming distribuée ne sera introduite que si les mesures justifient cette complexité.

