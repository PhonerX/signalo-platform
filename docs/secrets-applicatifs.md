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

## Injection des secrets dans Kubernetes

Les references aux secrets sont disponibles dans :

- k8s/templates/web-secret-references.yaml
- k8s/templates/worker-secret-references.yaml
- k8s/templates/migration-secret-references.yaml

Ces fichiers sont des fragments de configuration.
Ils seront integres aux manifests applicatifs.

### Correspondance des secrets

| Secret AWS | Secret Kubernetes | Variable |
| --- | --- | --- |
| postgres-application | db-app | DATABASE_URL |
| postgres-migration | db-migrate | DATABASE_URL |
| redis | redis | REDIS_URL |
| agent-password | agent-password | AGENT_PASSWORD |

### Securisation des connexions

- PostgreSQL : TLS avec sslmode=verify-full.
- PostgreSQL : verification du certificat RDS.
- Redis : protocole rediss et verification du certificat.
- Encodage des identifiants dans les URI de connexion.
- Comptes PostgreSQL distincts pour application et migration.

### Procedure administrative

1. Selectionner explicitement l'environnement.
2. Verifier l'identite administrative autorisee.
3. Verifier le cluster et le namespace cible.
4. Synchroniser les secrets sans afficher leurs valeurs.
5. Verifier le fonctionnement des composants.
6. Redemarrer les composants concernes apres rotation.

### Limites et precautions

- Aucune valeur sensible dans Git.
- Aucun fichier temporaire contenant des secrets.
- Aucun secret dans les arguments des commandes.
- Aucune synchronisation automatique inter-environnements.
- Aucun compte maitre RDS dans les pods.
- Aucun acces direct aux secrets AWS depuis les workloads.
- Les pods existants doivent etre redemarres apres rotation.

### Etat actuel

Les references Kubernetes sont implementees.
La synchronisation effective, les associations administratives
et les tests fonctionnels restent a valider.

## Separation des privileges PostgreSQL

Trois comptes distincts sont utilises :

- signalo_admin : administration de la base.
- signalo_migrate : creation et evolution du schema.
- signalo_app : lecture et modification des donnees.

### Ordre d'execution

1. Creer les comptes PostgreSQL non privilegies.
2. Executer scripts/postgresql/permissions.sql.
3. Executer les migrations avec signalo_migrate.
4. Executer scripts/postgresql/post-migration.sql
   avec le proprietaire de la table schema_version.
5. Verifier les permissions effectives.
6. Demarrer les composants web et worker.

Le compte applicatif ne peut pas modifier la structure
du schema ni les versions des migrations.

Les permissions doivent etre validees sur une base
PostgreSQL temporaire avant utilisation en production.
