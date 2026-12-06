# Cahier des charges — Signalo

Version : 1.1 · Date : 06/12/2026 · Auteur : à compléter

Statut : validé par le candidat. Relecture par un autre apprenant : à confirmer.

## 1. Contexte

Valombre Agglomération regroupe 18 communes et environ 140 000 habitants. Elle assure notamment l'entretien de la voirie, de l'éclairage public et des espaces verts ainsi que la collecte des déchets. Son service Signalo permet aux habitants de signaler un problème, éventuellement accompagné d'une photo, et à 35 agents municipaux d'en suivre la résolution. La DSI compte 11 personnes, dont trois dans l'équipe infrastructure. Studio Ardoise assure le développement de l'application.

Le service actuel repose sur une machine virtuelle unique, administrée manuellement, sans environnement de recette. Les incidents de saturation, de perte de données, de régression applicative et d'exposition du port SSH montrent les limites de cette organisation. La migration vers AWS doit permettre de fiabiliser le service, d'automatiser son exploitation et de maîtriser les coûts.

## 2. Besoin et objectifs

Valombre Agglomération souhaite disposer d'une plateforme d'hébergement pour l'application Signalo qui soit disponible, performante, sécurisée et automatisée. La solution devra permettre à l'équipe informatique de trois personnes d'assurer l'exploitation de l'application, de maîtriser les risques liés aux incidents et aux mises à jour, tout en respectant le budget fixé.

Les objectifs du projet sont les suivants :

**OBJ-01 — Assurer la disponibilité et la performance de Signalo**

Garantir une disponibilité mensuelle d'au moins 99,5 % et un temps de réponse inférieur à une seconde pour 95 % des requêtes, y compris lors des pics de fréquentation liés aux intempéries.

**OBJ-02 — Protéger les données et assurer la continuité du service**

Limiter la perte de signalements à une heure maximum (RPO) et rétablir le service dans un délai maximal de quatre heures (RTO). Conserver les photos pendant trois ans avant leur suppression et maintenir les données personnelles des habitants au sein de l'Union européenne.

**OBJ-03 — Fiabiliser la livraison des nouvelles versions**

Tester chaque nouvelle version dans un environnement représentatif de la production avant sa mise en service. Permettre un retour rapide à une version précédente en cas d'échec, transmettre un rapport précis des anomalies à Studio Ardoise et fournir un rapport mensuel sur le trafic, les temps de réponse et les erreurs.

**OBJ-04 — Automatiser et superviser l'exploitation**

Permettre la reconstruction intégrale de la plateforme à partir du dépôt Git, sans intervention manuelle, ainsi que la modification centralisée de la configuration des serveurs. Mettre en place une supervision permettant d'alerter rapidement la personne d'astreinte et d'identifier l'équipe responsable de l'intervention.

**OBJ-05 — Sécuriser la plateforme**

Garantir un accès public en HTTPS, n'exposer aucun port d'administration à Internet, limiter les droits d'accès à la production aux personnes autorisées et assurer la traçabilité des actions. Empêcher le stockage de secrets dans le code et restreindre l'accès à la page des agents aux adresses IP des mairies.

**OBJ-06 — Maîtriser les coûts d'exploitation**

Maintenir le coût mensuel cumulé des environnements de test et de production strictement inférieur à 700 €. Fournir une estimation des coûts avant la mise en œuvre de la solution.

## 3. Périmètre

### Inclus

- Conception, provisionnement, configuration, sécurisation et exploitation de la plateforme AWS de recette et de production.
- Industrialisation du déploiement des versions 1.0.0, 1.1.0, 1.2.0 et 1.2.1, sous réserve de réussite des tests.
- Hébergement des processus web, worker et migration et de leurs dépendances PostgreSQL, Redis et stockage partagé des photos.
- Tests, sauvegardes, restauration, supervision, documentation et rapports d'anomalies à Studio Ardoise.

### Exclus

- Migration des signalements et photos historiques de la machine virtuelle existante : le projet pédagogique utilisera des données fictives ; une migration réelle ferait l'objet d'un chantier distinct.
- Développement ou correction du code métier Signalo, responsabilité de Studio Ardoise.
- Développement d'une application mobile ; les API fournies restent déployées et testées.
- Refonte des autres applications et du système d'information de l'agglomération.

## 4. Exigences fonctionnelles

| ID | Exigence | Vérification prévue |
|---|---|---|
| EF-01 | Les habitants doivent pouvoir déposer un signalement à tout moment, avec ou sans photo, obtenir une référence de confirmation et, s'ils le souhaitent, consulter l'état de leur signalement. | Tests de dépôt avec et sans photo, vérification de la référence générée et consultation du statut à partir de cette référence. |
| EF-02 | Le worker traite les photos en arrière-plan, génère les miniatures et notifie l'équipe concernée. | Dépôt avec photo, contrôle miniature et notification. |
| EF-03 | Les agents autorisés peuvent consulter, filtrer et modifier le statut des signalements. | Parcours agent authentifié. |
| EF-04 | Une livraison ne doit pas interrompre le service lors d'une mise à jour normale ; un retour à une version compatible est possible en cas d'échec. | Requêtes continues durant une mise à jour et exercice de rollback ; cible de rollback de 15 minutes retenue, hors restauration majeure. |
| EF-05 | Toute version est déployée et testée en recette avant promotion ; un échec ou l'absence d'approbation bloque la production. | Exécutions CI/CD réussie, échouée et en attente d'approbation. |
| EF-06 | L'astreinte est alertée en cas d'indisponibilité, d'erreurs, de saturation ou d'arrêt du traitement des photos ; l'alerte identifie l'équipe chargée d'intervenir. | Simulation de panne et réception horodatée de l'alerte. |
| EF-07 | Les administrateurs peuvent reconstruire la plateforme et modifier la configuration des serveurs concernés en une opération. | Reconstruction et contrôle de configuration. |
| EF-08 | Studio Ardoise reçoit un rapport mensuel comprenant trafic, temps de réponse et erreurs, ainsi qu'un rapport détaillé pour chaque anomalie détectée. | Rapport mensuel et fiches d'anomalies dans docs/ (agence fictive). |
| EF-09 | Les administrateurs peuvent restaurer les signalements après incident selon le RPO et le RTO fixés. | Exercice chronométré de restauration. |

## 5. Exigences techniques et contraintes

| ID | Exigence et justification | Vérification prévue |
|---|---|---|
| ET-01 | AWS, région Europe (Paris), eu-west-3 ; les données personnelles, y compris sauvegardes et journaux qui en contiennent, restent dans l'UE conformément au besoin client. | Inventaire des ressources, régions et destinations des données. |
| ET-02 | Kubernetes sur Amazon EKS, standard de la DSI, avec recette représentative de la production et isolation des données et secrets. | Inventaire EKS, configurations et tests d'isolation. |
| ET-03 | Réseau, cluster, base, file, stockage et supervision décrits par Terraform ou CloudFormation ; Ansible pour tout serveur nécessitant une configuration. Objectif : reproductibilité. | Reconstruction depuis Git ; si applicable, deuxième exécution Ansible sans changement. |
| ET-04 | Dockerfile réalisé pour Signalo, images analysées et publiées dans un registre privé avec des versions non réutilisables. | Dockerfile, rapport de scan, registre et identifiants d'images. |
| ET-05 | PostgreSQL >= 15, Redis >= 7 et stockage des photos accessible aux processus concernés ; Python 3.12 pour la version initiale. Les données ne dépendent pas du disque éphémère des conteneurs. | Tests de connexion et persistance après remplacement de pods. |
| ET-06 | Les migrations de base sont exécutées avec succès avant la mise en service d'une nouvelle version ; les sondes de santé et de disponibilité sont utilisées. | Journaux de migration, sondes et test de schéma incompatible. |
| ET-07 | Dépôt Git unique pour la plateforme, pipeline de livraison, tests en recette et validation humaine avant production. | Historique Git et exécutions du pipeline. |
| ET-08 | Disponibilité mensuelle >= 99,5 % et réponse < 1 s pour 95 % des requêtes. Référence de charge : 1 500 signalements/mois, pic de 900 en 48 h, 60 % avec photo de 2,5 Mo en moyenne, 35 agents. | Mesures de disponibilité et test de charge documenté. |
| ET-09 | Sauvegardes et procédure de restauration respectant RPO <= 1 h et RTO <= 4 h. Fenêtre de restauration de sept jours retenue. | Configuration et restauration chronométrée de données de test. |
| ET-10 | Photos conservées trois ans puis supprimées, miniatures comprises. | Règle de rétention et test sur objets fictifs. |
| ET-11 | Accès des habitants en HTTPS avec certificat valide ; accès à /agents en production limité à 203.0.113.0/24 et authentifié. Cette plage documentaire du scénario nécessite une méthode de démonstration adaptée. | Vérification TLS, règles de filtrage, tests autorisés/refusés et méthode documentée. |
| ET-12 | Aucun port d'administration exposé à Internet ; accès de production limité au personnel habilité et permissions minimales. | Audit des règles réseau et des permissions. |
| ET-13 | Aucun secret dans Git ni dans les captures ; injection sécurisée des secrets et traçabilité des actions en production. | Scan du dépôt et contrôle des journaux d'audit. |
| ET-14 | Agents de collecte sur chaque nœud ; tableau de bord des métriques et journaux web/worker, disponibilité, erreurs, latence, file de tâches et ressources ; alertes avec équipe responsable. | Inventaire des agents, tableau de bord et test de réception des alertes. |
| ET-15 | Coût mensuel des deux environnements strictement inférieur à 700 € ; estimation avant provisionnement, alerte AWS Budgets avant toute création de ressources et destruction contrôlée des ressources pédagogiques inutilisées. | Estimation détaillée, capture du budget et suivi des dépenses. |

## 6. Livrables attendus

- Plateforme Signalo en recette et en production, reconstructible depuis Git.
- Dépôt signalo-platform : README, code IaC, playbooks Ansible si nécessaires, Dockerfile, manifestes Kubernetes, configurations et pipeline CI/CD.
- Cahier des charges, schéma d'architecture, décisions techniques et estimation des coûts.
- Guide d'exploitation : livraison, rollback, restauration de la base, rotation des secrets et réaction à chaque alerte.
- Tableaux de bord, règles d'alerte, configurations de collecte et rapport mensuel à l'agence.
- Rapports d'anomalies : titre, version, environnement, reproduction, résultats attendu et réel, preuves et impact.
- Journal du projet, matrice de compétences et preuves dans evidence/ (captures, commandes et exécutions sans secrets).
- Dossier de projet et support de présentation en français selon les modèles du kit.

## 7. Critères d'acceptation

| Objectif | Critère et preuve attendue |
|---|---|
| OBJ-01 | Mesure synthétique de disponibilité >= 99,5 % sur un mois et test de charge avec P95 < 1 s. Si la période pédagogique ne permet pas un mois continu, présenter la mesure réelle disponible et distinguer la cible mensuelle non encore démontrée. |
| OBJ-02 | Restaurer une base de test après incident simulé : perte de données <= 1 h et retour du service <= 4 h, avec horodatages. Vérifier la rétention de trois ans des photos et miniatures par configuration et test accéléré. Vérifier que les données personnelles et leurs sauvegardes restent dans l'Union européenne. |
| OBJ-03 | Démontrer le pipeline de build, scan, recette et tests ; une version en échec n'atteint pas la production et une version valide requiert une approbation. Démontrer un rollback sûr et chronométré, avec une cible de quinze minutes hors restauration majeure et sous réserve de compatibilité du schéma. Vérifier la présence des rapports d'anomalies et du rapport mensuel (trafic, temps de réponse, erreurs). |
| OBJ-04 | Reconstruire la plateforme à partir du dépôt, sans modification manuelle des ressources ; vérifier les parcours Signalo. Si Ansible est nécessaire, démontrer l'application de la configuration et son idempotence. Vérifier la collecte sur chaque nœud, simuler une panne et recevoir une alerte identifiant l'équipe responsable sous cinq minutes après détection (cible retenue). |
| OBJ-05 | Vérifier certificat HTTPS, restriction de l'espace agents, absence de ports d'administration publics et de secrets dans Git, accès de production limités et journaux d'audit consultables. |
| OBJ-06 | Fournir avant la mise en œuvre une estimation détaillée strictement inférieure à 700 €/mois pour les deux environnements ; comparer aux coûts observés. |

## 8. Planning

| Jalon | Résultat attendu |
|---|---|
| Jour 25 | Cahier des charges v1.0 après relecture, conception, estimation et planification. |
| Semaine 1 | Réseau, EKS, PostgreSQL, Redis et stockage par code ; Signalo 1.0.0 en recette. |
| Semaine 2 | Pipeline, images analysées, production, HTTPS, restriction agents et livraison 1.1.0. |
| Semaine 3 | Supervision, alertes, test de restauration et validation de 1.2.0 en recette ; promotion uniquement si conforme. |
| Semaine 4 | Validation et livraison 1.2.1, guide d'exploitation, rapport mensuel, dossier, support et répétition. |
| Échéance du centre | Remise des documents et préparation de la soutenance ; date à compléter. |

### Hypothèses retenues et points à préciser lors de la conception

- Données historiques : exclusion de la migration réelle, afin de limiter le périmètre pédagogique et protéger les données personnelles.
- HTTPS : domaine ou sous-domaine contrôlé par le candidat et certificat valide, sans utiliser le domaine de Valombre ; solution détaillée lors de la conception.
- Réseau des mairies : conserver 203.0.113.0/24 comme exigence du scénario ; prévoir un test contrôlé avec adresse réellement utilisable, distinct de la configuration cible.
- Fenêtre de restauration de sept jours, alerte sous cinq minutes et rollback sous quinze minutes : cibles retenues par le candidat, non imposées par le client.
- Profil de charge, seuils d'alerte et règles de conservation des sauvegardes/journaux : à préciser lors de la conception, en cohérence avec les objectifs.
- Date de remise : à compléter. Aucune instruction supplémentaire du formateur disponible ; les décisions de périmètre et les cibles complémentaires sont retenues par le candidat.

Sources : sujet « Signalo For Valombre Agglomération », consignes « Cahier Des Charges », modèle docs/cahier-des-charges.md du final-project-kit et README de Signalo 1.0.0. Document rédigé avec assistance IA et validé par le candidat.
