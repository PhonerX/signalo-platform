# Arrêt et redémarrage de la recette Signalo

## Objectif

Limiter les dépenses du compte AWS de formation entre
les sessions de travail, sans perdre les données ni
reconfigurer manuellement PostgreSQL à chaque session.

## Ressources conservées

- Snapshot RDS manuel chiffré.
- Quatre secrets applicatifs dans AWS Secrets Manager.
- Version du secret Redis.
- Bucket S3 de recette et ses protections.
- Photos et miniatures existantes.
- Image Signalo dans ECR.
- Backend Terraform S3.
- Socle réseau partagé.

## Ressources temporaires supprimées

- Cluster EKS et groupe de noeuds.
- Instances EC2 et volumes EBS associés.
- Passerelles NAT et adresses Elastic IP.
- Endpoint EKS Auth.
- Instance PostgreSQL.
- Instance Redis.
- Composants temporaires de supervision et IAM.

## Snapshot de référence

Identifiant : signalo-test-s1-08-baseline

- Région : eu-west-3.
- Moteur : PostgreSQL 15.20.
- Stockage : 20 Gio.
- Chiffrement : activé.
- Type : manuel.
- Version du schéma Signalo : 1.

Le snapshot conserve les comptes PostgreSQL, les droits,
le schéma, les signalements et les notifications.

## Ordre de redémarrage

1. Initialiser les backends Terraform.
2. Recréer EKS et les passerelles NAT.
3. Restaurer PostgreSQL avec la variable
   rds_snapshot_identifier.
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
- Signalement SIG-DBNV3U présent.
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

La restauration effective et la réutilisation des
identifiants restent à valider lors du prochain
redémarrage.

La séparation des ressources persistantes dans un
état Terraform indépendant reste une amélioration
possible.
