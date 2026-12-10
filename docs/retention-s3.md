# Rétention absolue des photos — D-15

## Objectif

Limiter la conservation des versions des photos et
miniatures à 1095 jours à compter de leur création
initiale.

## Périmètre

- Bucket TEST et bucket PROD indépendants.
- Préfixes photos/ et thumbnails/ uniquement.
- Contrôle quotidien des versions S3.
- Mode simulation activé par défaut.

## Principes de sécurité

- Préserver les versions non expirées.
- Traiter les versions non courantes en priorité.
- Ne pas supprimer directement les marqueurs.
- Vérifier les historiques avant toute purge.
- Refuser les historiques incohérents.
- Limiter les permissions IAM au bucket concerné.
- Interdire la concurrence entre exécutions de purge.
- Ne pas journaliser les noms des photos.

## Restauration

La date initiale doit être conservée dans le tag
original-created-at au format ISO 8601 UTC.

Une restauration ne doit pas prolonger la durée
de conservation initialement prévue.

La procédure de restauration doit être coordonnée
avec les opérations de purge.

## Limites opérationnelles

Les opérations S3 ne constituent pas une transaction
atomique sur l'ensemble des versions d'un objet.

Les interventions administratives modifiant les
versions, les marqueurs ou les tags doivent être
coordonnées avec la purge.

Le cycle de vie S3 reste asynchrone.

La capacité de traitement de la Lambda doit être
validée en fonction du volume réel de versions.

## Activation

La purge définitive reste désactivée tant que
son implémentation et ses tests ne sont pas validés.

## Etat de validation au 10/12/2026

La purge definitive a ete validee sur AWS avec sept versions
fictives : trois suppressions attendues et quatre conservations.

Une seconde execution a confirme l'idempotence du traitement.

Le mode simulation reste le comportement par defaut.

### Conditions prealables a l'activation

- Validation explicite par le responsable technique.
- Analyse prealable des rapports de simulation.
- Validation des performances au volume cible.
- Coordination des restaurations et modifications administratives.
- Concurrence Lambda reservee de 1.
- Controle des permissions IAM et des alarmes CloudWatch.
- Preservation de la date originale lors des restaurations.

La verification des versions et leur suppression ne constituent
pas une transaction atomique S3.

La recette fonctionnelle ne constitue donc pas une autorisation
automatique de mise en production.

Preuve : evidence/ET-15-terraform-data.txt.
