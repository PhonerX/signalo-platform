# Arrêt et redémarrage de la recette Signalo

## Objectif

Limiter les dépenses du compte AWS de formation entre
les sessions de travail, sans perdre les données ni
reconfigurer manuellement PostgreSQL à chaque session.

## Ressources conservées

- Deux snapshots RDS manuels chiffrés.
- Quatre secrets applicatifs dans AWS Secrets Manager.
- Version du secret Redis.
- Bucket S3 de recette et ses protections.
- Photos et miniatures existantes.
- Image Signalo dans ECR.
- Backend Terraform S3.
- Socle réseau partagé.
- Bucket CI et descripteurs de livraison.
- Journaux CodeBuild avec rétention de 90 jours.
- Configuration IAM permanente de la CI GitHub.

## Ressources temporaires supprimées

- Cluster EKS et groupe de noeuds.
- Instances EC2 et volumes EBS associés.
- Passerelles NAT et adresses Elastic IP.
- Endpoint EKS Auth.
- Instance PostgreSQL.
- Instance Redis.
- Composants temporaires de supervision et IAM.
- Projet CodeBuild de déploiement continu.
- Journaux temporaires EKS et Lambda.

## Snapshot historique S1-08

Identifiant : signalo-test-s1-08-baseline

- Région : eu-west-3.
- Moteur : PostgreSQL 15.20.
- Stockage : 20 Gio.
- Chiffrement : activé.
- Type : manuel.
- Version du schéma Signalo : 1.

Le snapshot conserve les comptes PostgreSQL, les droits,
le schéma, les signalements et les notifications.

## Snapshot de référence S2-02

Identifiant : signalo-test-s2-02-baseline

- Création : 14 décembre 2026 à 08:44:10 UTC.
- Région : eu-west-3.
- Moteur : PostgreSQL 15.20.
- Stockage : 20 Gio.
- Chiffrement : activé.
- Type : manuel.
- État : disponible.
- Progression : 100 %.

Ce snapshot devient le point de restauration
privilégié pour la suite du projet.

La base source contenait les deux signalements
fictifs SIG-DBNV3U et SIG-URK5K6, ainsi que
leurs notifications Voirie.

La restauration effective de ce nouveau snapshot
reste à vérifier lors du prochain redémarrage.

Le snapshot S1-08 reste conservé comme point
de restauration indépendant.

## Ordre de redémarrage

1. Initialiser les backends Terraform.
2. Recréer EKS, les passerelles NAT et le projet
   CodeBuild de recette si nécessaire.
3. Restaurer PostgreSQL avec la variable
   rds_snapshot_identifier positionnée sur
   signalo-test-s2-02-baseline.
4. Recréer Redis avec le jeton existant conservé
   dans Secrets Manager.
5. Conserver le bucket S3 et les secrets existants.
6. Recréer la configuration Kubernetes.
7. Actualiser les endpoints des services de données.
8. Réinjecter les secrets applicatifs sans afficher
   leurs valeurs.
9. Exécuter le Job de migration si nécessaire.
10. Déployer les composants web et worker.
11. Vérifier les sondes et le signalement conservé.

## Contrôles de restauration

- Version du schéma : 1.
- Comptes signalo_app et signalo_migrate présents.
- Permissions applicatives conformes.
- Signalements SIG-DBNV3U et SIG-URK5K6 présents.
- Empreintes SHA256 des quatre objets S3 conformes
  au bilan evidence/S2-02-validation-suspension.txt.
- Statut du signalement : in_progress.
- Photo et miniature accessibles.
- Notification Voirie présente.
- Redis accessible avec le jeton conservé.
- Sondes /health et /ready valides.

## Précautions

Ne pas exécuter terraform destroy sans ciblage sur
l'état de recette contenant les ressources persistantes.

Ne jamais remplacer le jeton Redis conservé par un
jeton aléatoire lors du redémarrage.

Ne pas publier de valeurs de secrets dans Git.

Vérifier chaque plan avant application.

Le contrôle de rétention personnalisé est indisponible
pendant l'arrêt de l'environnement training. Le cycle de vie S3 reste
configuré.

Cette procédure concerne uniquement l'environnement training
personnel et non l'exploitation normale du client.

## État de validation

La conservation du snapshot, des secrets et des photos
après destruction a été vérifiée le 11 décembre 2026.

La configuration Terraform de restauration a passé
terraform validate.

La restauration effective a été validée le
14 décembre 2026 dans le cadre de S2-02.

Le snapshot S1-08, les identifiants PostgreSQL,
le jeton Redis et les objets S3 ont été réutilisés.

Les signalements historiques et leurs notifications
ont été retrouvés. La recette automatisée a également
créé le signalement SIG-URK5K6.

Le pipeline CodeBuild a exécuté avec succès la migration,
le déploiement et les 14 contrôles fonctionnels.

## Synchronisation des secrets après restauration

Depuis un environnement CloudShell VPC disposant
d'un accès au cluster EKS privé :

1. Récupérer la dernière version validée du dépôt.
2. Vérifier la disponibilité de PostgreSQL et Redis.
3. Vérifier la configuration Kubernetes de recette.
4. Identifier le compte AWS et simuler la synchronisation.

    ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
    python3 scripts/sync-signalo-test-secrets.py --account-id "$ACCOUNT_ID"

5. Après validation des quatre simulations, appliquer
   les secrets si nécessaire.

    python3 scripts/sync-signalo-test-secrets.py --account-id "$ACCOUNT_ID" --apply

6. Vérifier les quatre secrets Kubernetes et les
   dépendances applicatives sans afficher les valeurs.

Le script prépare le kubeconfig avant d'assumer le rôle
de synchronisation restreint. Les identifiants temporaires
et les valeurs applicatives ne sont pas enregistrés
dans des fichiers de secrets.

La simulation serveur a été validée le 14 décembre 2026.
Le parcours --apply du nouveau script reste à valider
lors d'une prochaine restauration. La séquence manuelle
équivalente a déjà été exécutée avec succès.

Les quatre applications de secrets sont séquentielles
et ne constituent pas une transaction atomique.

La séparation des ressources persistantes dans un
état Terraform indépendant reste une amélioration
possible.

## Suspension validée le 14 décembre 2026

Les deux plans Terraform ont été appliqués après
contrôle de leurs empreintes SHA256.

- État test : 42 suppressions, 12 ressources conservées.
- État partagé : 40 suppressions, 59 ressources conservées.
- Total : 82 suppressions, 71 ressources conservées.

L'inventaire AWS indépendant confirme l'absence
des ressources temporaires inspectées.

Les deux snapshots, les quatre secrets, les quatre
objets photo et miniature, l'image ECR, le descripteur
CI training et les trois fichiers d'état Terraform
ont été vérifiés après suspension.

Les quatre journaux CodeBuild restent disponibles.

Les sorties Terraform de recette peuvent rester
obsolètes après destruction ciblée. Vérifier les
ressources réelles dans AWS avant toute réutilisation.

Preuve :
evidence/S2-02-validation-suspension.txt
