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
Les associations administratives test ont ete validees.
Les tests IAM, RBAC et S3 ont ete realises.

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
L'injection administrative manuelle a ete validee en test.
La preparation et la coordination ont ete validees hors ligne.
La recette de bout en bout de l'utilitaire reste a realiser.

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

## Validation de l'orchestration D-11

Date : 11/12/2026.

- Tests unitaires de synchronisation : 114/114.
- Controles de preparation hors ligne : 8/8.
- Injection manuelle Kubernetes : 4/4 secrets.
- Jobs de connectivite : 3/3.

Le coordinateur controle les identites source et cible,
valide les quatre configurations et prepare les objets
Kubernetes avant toute modification.

Le mode simulation est active par defaut.

Les tests locaux utilisent exclusivement des donnees
fictives et des interfaces simulees.

### Precautions operationnelles

- Utiliser uniquement le role administratif de
  l'environnement selectionne.
- Utiliser les endpoints issus des sorties Terraform.
- Verifier le cluster et le namespace avant injection.
- Conserver la verification TLS des clients.
- Ne jamais afficher les valeurs sensibles.
- Utiliser server-side apply.
- Ne pas effectuer de synchronisation inter-environnements.

### Limites

Les interfaces operationnelles de lecture AWS et
d'application Kubernetes restent a integrer.

La modification des quatre secrets ne constitue pas
une transaction atomique.

La recette de bout en bout sera realisee lors du
prochain deploiement EKS, avant sa destruction.

Aucune infrastructure supplementaire n'est necessaire
pour les tests unitaires.

## Confirmation de l'architecture D-11

Date : 11/12/2026.

L'architecture initiale est conservee.

La synchronisation des secrets est une operation
administrative manuelle, realisee a la demande
par une personne habilitee.

Aucun operateur Kubernetes supplementaire,
service de synchronisation permanent ou
declencheur automatique n'est introduit.

### Procedure retenue

1. Selectionner l'environnement test ou prod.
2. Utiliser l'identite administrative dediee.
3. Verifier le compte AWS et les sources autorisees.
4. Verifier les endpoints issus de Terraform.
5. Verifier le contexte Kubernetes.
6. Injecter les quatre secrets sans afficher les valeurs.
7. Utiliser server-side apply.
8. Verifier la connectivite des composants.
9. Redemarrer les composants concernes apres rotation.

### Validation

L'injection administrative manuelle a ete validee
sur l'infrastructure AWS test.

Les trois Jobs de connectivite PostgreSQL et Redis
ont termine avec succes.

Les modules Python constituent une aide a la
validation et a la preparation des configurations.

Ils ne constituent pas un utilitaire operationnel
complet de transfert des secrets.

La lecture effective des quatre sources avec le
role dedie reste a valider lors du prochain deploiement.

La synchronisation permanente automatisee est
hors perimetre de l'architecture retenue.
