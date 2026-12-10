# Gestion des identites et secrets applicatifs

## Decisions de reference

- D-10 : EKS Pod Identity.
- D-11 : AWS Secrets Manager et Secrets Kubernetes.

## Identites applicatives

Chaque environnement dispose de deux roles IAM distincts :

- signalo-web : acces S3 du composant web.
- signalo-worker : acces S3 du worker.

Le Job de migration ne dispose pas de role IAM applicatif.

## Synchronisation administrative

Deux identites administratives distinctes sont prevues :

- signalo-test-secret-sync ;
- signalo-prod-secret-sync.

Chaque identite est associee au groupe RBAC Kubernetes
correspondant a son environnement.

Les permissions AWS sont limitees aux quatre secrets
applicatifs de cet environnement.

Aucun acces au secret maitre RDS n'est accorde.

## Regles de securite

- Utiliser des identifiants AWS temporaires.
- Reserver la synchronisation aux personnes habilitees.
- Ne jamais afficher les valeurs des secrets.
- Ne jamais enregistrer les valeurs dans Git.
- Ne pas utiliser le compte maitre PostgreSQL dans les pods.
- Ne pas attribuer de droits administrateur Kubernetes
  aux identites de synchronisation.
- Conserver la separation entre test et production.

## Etat de validation

Les politiques IAM et les regles RBAC sont implementees.
Les associations administratives et les tests fonctionnels
restent a realiser.
