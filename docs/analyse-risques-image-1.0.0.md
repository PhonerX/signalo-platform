# Analyse des risques résiduels — Signalo 1.0.0

## Contexte

Date : 12/12/2026

Analyse réalisée avec Trivy 0.70.0 sur l'image
Signalo 1.0.0 conservée dans Amazon ECR.

## Résultats

| Sévérité | Nombre |
|---|---:|
| CRITICAL | 5 |
| HIGH | 83 |
| MEDIUM | 83 |
| LOW | 69 |
| UNKNOWN | 14 |
| Total | 254 |

La politique CI bloque 88 constats HIGH ou CRITICAL.

## Dépendances applicatives

- Composant : Pillow.
- Constats critiques : 5.
- Constats élevés : 36.
- Correctifs disponibles : 41 constats.
- Responsable de la correction : Studio Ardoise.

Une demande de correction doit être adressée à
l'équipe responsable de l'application.

Les sources et dépendances originales sont conservées
sans modification unilatérale.

## Système d'exploitation

- Distribution : Debian 13.
- Constats élevés : 47.
- Aucun correctif indiqué par Trivy pour ces constats.
- Responsable du suivi : équipe plateforme.

Actions prévues :

- Surveiller les publications de sécurité Debian.
- Réévaluer les constats lors des prochaines livraisons.
- Maintenir les mises à jour de sécurité de l'image.

## Mesures de réduction des risques

- Exécution du conteneur avec un utilisateur non root.
- Registre ECR privé et immuable.
- Isolation des environnements de recette et production.
- Segmentation réseau et permissions IAM limitées.
- Absence d'exposition publique pendant les essais CI.
- Analyse systématique des images avant publication.

Ces mesures ne suppriment pas les vulnérabilités.

## Décision de sécurité

Les risques résiduels sont identifiés et documentés.

Aucune acceptation réelle du risque par le client
n'a été obtenue dans le cadre de cet exercice.

La publication automatique reste bloquée tant que
les critères de sécurité ne sont pas satisfaits ou
qu'une dérogation autorisée n'est pas formalisée.

Une éventuelle dérogation pédagogique doit être
limitée à l'environnement training et ne constitue pas une
autorisation de mise en production.

## Preuves

- preuves/ET-05-scan-image-signalo.txt
- Exécution GitHub Actions : 48975157849.
- Rapport Trivy détaillé conservé hors du dépôt public.

Les totaux du scan local et du scan CI sont identiques.
L'identité de chaque constat entre les deux images
n'a pas été vérifiée.
