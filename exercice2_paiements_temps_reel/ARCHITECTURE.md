# ARCHITECTURE TECHNIQUE
## Suivi en quasi temps réel des paiements des e-services

## 1. Contexte et objectifs

La plateforme de paiement des e-services administratifs produit des événements correspondant aux différentes étapes d'une transaction : initiation, réussite, échec et remboursement. Les paiements proviennent notamment de TMoney, Flooz et des cartes bancaires.

Le dispositif actuel repose sur des relevés disponibles le lendemain et sur les réclamations des usagers pour identifier les problèmes. L'objectif est de suivre les paiements en quasi temps réel, de détecter les dégradations des canaux et de conserver une trace exploitable de chaque événement.

La solution doit satisfaire les exigences suivantes :

- B1 : rendre les montants et volumes consultables en moins de cinq minutes ;
- B2 : détecter une dégradation d'un canal dans les cinq minutes ;
- B3 : éviter la perte et le double comptage lors d'un arrêt ou redémarrage ;
- B4 : déterminer l'état courant d'une transaction malgré l'arrivée désordonnée des événements ;
- B5 : conserver les événements bruts pendant cinq ans et permettre leur rejeu ;
- B6 : isoler et tracer les messages invalides sans les supprimer silencieusement.

La solution est conçue pour fonctionner dans un centre de données national, avec des composants Open Source et des ressources limitées à 8 vCPU et 32 Go de RAM pour le prototype.

## 2. Architecture proposée

L'architecture retenue repose sur Python et PostgreSQL. Elle privilégie la simplicité opérationnelle et la fiabilité du stockage plutôt que l'introduction immédiate d'une plateforme distribuée complexe.

### 2.1. Schéma général

`	ext
Fichier JSONL
     |
     v
Simulateur Python
     |
     v
API d'ingestion
     |
     v
PostgreSQL : stockage brut
     |
     v
Worker Python
     |
     +------> Normalisation et validation
     |
     +------> Déduplication
     |
     +------> Calcul des états des transactions
     |
     +------> Fenêtres de quinze minutes
     |
     +------> Détection des alertes
     |
     v
PostgreSQL : résultats et quarantaine
     |
     v
Requêtes de contrôle



### 2.2. Rôle des composants

**Simulateur Python**

Le simulateur lit le fichier JSONL dans son ordre d'origine et transmet chaque ligne à l'API. La vitesse d'envoi est configurable afin de tester différents débits, notamment 50, 500 et 5 000 événements par seconde. Les lignes invalides sont transmises sans modification.

**API d'ingestion**

L'API reçoit les événements et les enregistre dans PostgreSQL avant de confirmer leur réception. Le message brut est conservé pour permettre une analyse ultérieure et un rejeu. L'API ne réalise pas les calculs métier lourds : elle se concentre sur la réception et la persistance.

**PostgreSQL**

PostgreSQL constitue le stockage central. Il conserve les messages bruts, les événements normalisés, les états des transactions, les fenêtres de suivi, les alertes et les messages mis en quarantaine.

Les contraintes d'unicité sur les identifiants d'événements empêchent qu'un même événement soit comptabilisé plusieurs fois dans les résultats métier.

**Worker Python**

Le worker récupère les messages en attente, les valide, les normalise et applique les règles métier. Il met à jour l'état des transactions, les indicateurs et les alertes.

Le traitement est réalisé dans des transactions SQL afin que les modifications métier et le marquage d'un message comme traité soient validés ensemble.

## 3. Normalisation et traitement des événements

### 3.1. Schéma canonique

Les deux versions du format source sont converties vers un schéma commun contenant au minimum :

| Champ | Description |
|---|---|
| event_id | Identifiant unique de l'événement |
| transaction_id | Identifiant de la transaction |
| event_type | INITIE, REUSSI, ECHOUE ou REMBOURSE |
| event_timestamp | Date de l'événement en UTC |
| amount_xof | Montant entier en francs CFA |
| service_code | Code du service administratif |
| channel | TMONEY, FLOOZ ou CARTE |
| region | Région d'origine |
| failure_reason | Motif de l'échec, lorsqu'il existe |

Les événements de version 1 utilisent notamment les champs event_id, type, ts, transaction_id, service_code, montant et canal.

Les événements de version 2 utilisent notamment eventId, eventType, occurredAt, tx.id, tx.amount, service.code et payment.provider.

La date Unix de la version 2 est exprimée en millisecondes et doit être convertie en date UTC. Les dates sans fuseau horaire sont interprétées comme UTC, conformément aux consignes du jeu de données.

Les types d'événements des deux versions sont harmonisés. Par exemple, PAIEMENT_REUSSI et payment.succeeded deviennent tous deux REUSSI.

Pour le canal, le fournisseur de paiement est utilisé : tmoney devient TMONEY, flooz devient FLOOZ et visa devient CARTE. Le moyen de paiement et le fournisseur ne doivent pas être confondus.

Les montants sont validés avant conversion en entier XOF. Un montant non conforme est isolé au lieu d'être arrondi silencieusement.

### 3.2. Déduplication

Chaque événement possède un identifiant unique. PostgreSQL impose une contrainte d'unicité sur cet identifiant dans les événements métier.

Un événement déjà reçu peut être conservé dans les données brutes avec le statut de doublon, mais il ne doit pas produire une seconde modification des indicateurs ou des transactions.

La déduplication repose donc sur l'identifiant de l'événement et non sur la seule similitude du contenu.

### 3.3. Gestion des événements tardifs et désordonnés

L'ordre d'arrivée ne représente pas nécessairement l'ordre réel des opérations. Le traitement utilise donc l'horodatage métier de l'événement, et non son heure de réception.

Pour déterminer l'état courant d'une transaction, les événements distincts associés à cette transaction sont réexaminés dans l'ordre chronologique. Un événement tardif peut ainsi conduire à recalculer l'état et les indicateurs concernés.

Les fenêtres de quinze minutes sont également construites à partir de l'heure de l'événement. Lorsqu'un événement tardif arrive, la fenêtre concernée est recalculée afin de corriger les résultats précédemment établis.

### 3.4. État des transactions et écarts de montant

L'état d'une transaction est déterminé à partir de l'ensemble de ses événements, selon leur chronologie métier.

Les états possibles sont :

- INITIE : paiement initié sans événement ultérieur modifiant son état ;
- REUSSI : paiement confirmé comme réussi ;
- ECHOUE : paiement échoué ;
- REMBOURSE : paiement remboursé.

Le montant de l'initiation et celui de la réussite sont conservés séparément. Si ces montants diffèrent, la transaction est signalée avec l'anomalie MONTANT_DIFFERENT. Cette anomalie ne doit pas être corrigée automatiquement en remplaçant l'un des montants par l'autre.

## 4. Suivi des indicateurs et alertes

### 4.1. Indicateurs de paiement

Les indicateurs sont calculés par service et par canal, à partir des événements métier normalisés.

Les montants collectés correspondent aux paiements réussis, en excluant les montants remboursés. Les volumes et montants doivent pouvoir être consultés sans attendre le relevé du lendemain.

L'objectif opérationnel est de rendre les résultats consultables en moins de cinq minutes après la réception d'un événement.

### 4.2. Détection de dégradation

Le système actualise des fenêtres glissantes d'une minute couvrant les quinze dernières minutes, par canal et par service. La détection s'appuie ainsi sur une période d'observation de quinze minutes.

La règle initiale d'alerte est la suivante :

- au moins dix transactions terminées dans la fenêtre ;
- transactions terminées correspondant aux événements REUSSI et ECHOUE ;
- taux d'échec strictement supérieur à 40 %.

Le taux d'échec est calculé selon la formule :

Taux d'échec = Nombre de transactions échouées / Nombre de transactions terminées × 100.

Une alerte est créée lorsqu'un canal ou un service dépasse ce seuil. Les alertes sont conservées dans PostgreSQL et peuvent être consultées par requête.

Les événements tardifs entraînent le recalcul de la fenêtre concernée. Une alerte peut donc être mise à jour si les données historiques évoluent.

## 5. Fiabilité, persistance et reprise

### 5.1. Garantie de traitement

Le transport entre le simulateur et l'API fonctionne selon une logique de livraison au moins une fois : un événement peut être envoyé de nouveau si l'émetteur ne reçoit pas la confirmation attendue.

La solution vise un effet métier équivalent à un traitement exactement une fois grâce à la déduplication par identifiant et aux transactions PostgreSQL.

Concrètement, un événement peut être reçu plusieurs fois, mais un seul exemplaire contribue aux états, aux montants et aux indicateurs métier.

Le message brut est enregistré avant confirmation à l'émetteur. Un arrêt après cette confirmation ne doit donc pas entraîner la perte du message.

### 5.2. Atomicité du traitement

Le worker réalise les opérations liées à un événement dans une transaction PostgreSQL. Le traitement métier et le changement de statut du message sont validés ensemble.

Si le worker s'arrête avant la validation, la transaction SQL est annulée et le message reste disponible pour une nouvelle tentative après redémarrage.

Le mécanisme de verrouillage des lignes permet à plusieurs workers éventuels de récupérer des messages sans traiter simultanément le même travail.

### 5.3. Conservation et rejeu

La cible de conservation des messages bruts est de cinq ans. Le prototype assure leur persistance dans PostgreSQL, mais la politique effective de rétention, de sauvegarde et de restauration sur cette durée reste à mettre en place en production.

Le traitement permet la reprise des messages bruts enregistrés mais encore en attente après un arrêt du worker. Un rejeu historique complet, permettant de retraiter un ensemble d'événements déjà traités, constitue une fonctionnalité complémentaire à développer et à valider.

Une politique de sauvegarde PostgreSQL doit être mise en place en production, avec vérification régulière de la restauration.

### 5.4. Quarantaine

Les messages illisibles ou non conformes sont isolés dans une zone de quarantaine. Leur contenu brut, leur date de réception et la raison du rejet sont conservés.

Les causes possibles comprennent notamment un JSON invalide, un champ obligatoire absent, un type d'événement inconnu, une date incorrecte ou un montant non conforme.

Un message rejeté ne doit jamais disparaître sans trace. Il peut être examiné et éventuellement rejoué après correction.

## 6. Choix technologiques et comparaison

### 6.1. Technologies retenues

| Composant | Technologie | Rôle |
|---|---|---|
| Ingestion | Python et API HTTP | Réception des événements |
| Traitement | Python | Normalisation et calculs |
| Stockage | PostgreSQL | Persistance et requêtes |
| Conteneurisation | Docker Compose | Déploiement reproductible |
| Simulation | Python | Rejeu du fichier JSONL |

Ces technologies sont Open Source et largement documentées. Elles limitent le nombre de composants à administrer.

### 6.2. Alternative étudiée : Apache Kafka

Apache Kafka est une plateforme distribuée de diffusion d'événements. Elle apporte une forte capacité de mise à l'échelle, une gestion avancée des flux et une bonne intégration avec les architectures événementielles.

Cependant, Kafka nécessite davantage de compétences opérationnelles : gestion des brokers, partitions, réplication, supervision et évolution du cluster. Cette complexité n'est pas idéale pour une équipe composée de deux personnes qui ne sont pas spécialistes des systèmes distribués.

| Critère | Python + PostgreSQL | Kafka + consommateurs |
|---|---|---|
| Simplicité opérationnelle | Élevée | Plus complexe |
| Persistance | PostgreSQL | Journal Kafka |
| Déduplication métier | Contraintes SQL | À organiser avec le stockage métier |
| Reprise après arrêt | Messages persistés en base | Relecture des offsets |
| Événements tardifs | Recalcul applicatif | Traitement complémentaire nécessaire |
| Mise à l'échelle | Verticale puis séparation des workers | Très bonne capacité horizontale |
| Adaptation à l'équipe | Favorable | Compétences supplémentaires nécessaires |

Le choix de PostgreSQL est donc adapté au volume actuel et à la taille de l'équipe. Kafka pourra être réévalué si les mesures démontrent que PostgreSQL ne permet plus de respecter les objectifs de débit ou de latence.

## 7. Dimensionnement et évolution

Le prototype est prévu pour une machine de 8 vCPU et 32 Go de RAM. Une répartition initiale indicative des ressources peut être envisagée ainsi :

- PostgreSQL : 4 à 6 Go de RAM ;
- worker Python : 1 à 2 Go ;
- API et simulateur : moins de 1 Go au total ;
- mémoire restante : système, cache et marge de sécurité.

Ces valeurs constituent des hypothèses de départ et devront être ajustées après les tests de charge.

Le volume actuel est d'environ 80 000 événements par mois. La projection pour 2028 représente un volume cinquante fois supérieur, avec des pointes pouvant atteindre 300 événements par seconde.

Le prototype devra donc être testé à plusieurs débits, notamment 50, 500 et 5 000 événements par seconde, en mesurant le débit réellement traité, le retard d'ingestion, l'utilisation CPU et mémoire ainsi que la durée des requêtes SQL.

Si les mesures montrent une saturation, plusieurs évolutions sont envisageables : indexation et partitionnement des tables, optimisation des requêtes, augmentation des ressources PostgreSQL, puis séparation des workers. Si ces mesures ne suffisent plus à garantir les objectifs, une plateforme de streaming telle que Kafka pourra être introduite.

## 8. Limites et points de vigilance

La solution repose sur PostgreSQL comme composant central. Une panne de cette base interrompt temporairement l'ingestion et le traitement ; sa disponibilité doit donc être protégée par des sauvegardes et une stratégie de restauration adaptée.

Le recalcul des fenêtres et des états peut devenir coûteux lorsque le volume historique augmente. Il faudra mesurer ces coûts et optimiser les traitements avant la mise en production.

Enfin, le respect des délais B1 et B2 dépend du débit reçu, du temps de traitement, de la disponibilité de la base et de la supervision. Ces objectifs doivent être vérifiés expérimentalement et non considérés comme garantis par le seul choix des technologies.

## 9. Conclusion

L'architecture Python et PostgreSQL fournit une base simple, durable et compréhensible pour le suivi des paiements des e-services. Elle permet de centraliser les événements, de normaliser les deux versions du format, de dédupliquer les messages, de recalculer les états en tenant compte des événements tardifs et de produire des indicateurs et alertes.

Elle répond aux besoins du prototype sans imposer immédiatement l'exploitation d'une infrastructure distribuée. Son évolution sera guidée par les résultats des tests de charge et par les besoins réels de la plateforme.


