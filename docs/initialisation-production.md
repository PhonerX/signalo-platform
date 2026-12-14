# Initialisation de l'environnement de production

## 1. Objectif

Mettre en service les identifiants applicatifs et les
permissions PostgreSQL de production en respectant
la decision D-11 et le principe du moindre privilege.

Cette procedure s'inscrit dans S2-03.

## 2. Perimetre

- Region AWS : eu-west-3.
- Instance PostgreSQL : signalo-prod-postgres.
- Groupe Redis : signalo-prod-redis.
- Cluster Kubernetes : signalo-eks.
- Namespace Kubernetes : prod.
- Role IAM de synchronisation : signalo-prod-secret-sync.

Les ressources et les identifiants de recette restent
distincts de ceux de production.

## 3. Gestion des identifiants

| Identifiant | Gestion |
|---|---|
| Administrateur PostgreSQL | Secret gere par RDS |
| Compte signalo_app | Initialisation administrative |
| Compte signalo_migrate | Initialisation administrative |
| Jeton Redis | Terraform, parametre write-only |
| Mot de passe agent | Initialisation administrative |

Les mots de passe applicatifs sont generes avec le
module Python secrets.

La longueur retenue est de 32 caracteres, avec des
minuscules, des majuscules, des chiffres et des
caracteres speciaux.

Les identifiants ne doivent pas etre conserves dans
Git, les journaux, les arguments de commande ou les
fichiers Terraform.

## 4. Initialisation PostgreSQL

L'executable administratif est :

    scripts/init-signalo-prod-credentials.py

Il verifie :

- Le compte AWS attendu.
- La region et les identifiants des ressources.
- Le caractere prive de PostgreSQL.
- Le chiffrement et la configuration Multi-AZ.
- Les endpoints PostgreSQL et Redis.
- Le secret administrateur gere par RDS.
- La connexion PostgreSQL TLS avec verify-full.
- La connexion Redis avec verification du certificat
  et du nom d'hote.

Un verrou consultatif PostgreSQL serialise les
executions cooperantes de l'initialisation.

Les comptes PostgreSQL sont crees avec un
verificateur SCRAM-SHA-256 produit cote client.

Aucun mot de passe existant n'est remplace
automatiquement.

## 5. Gestion des interruptions

| Secret | Compte PostgreSQL | Action |
|---|---|---|
| Vide | Absent | Initialiser |
| Existant | Absent | Reprendre avec le secret conserve |
| Existant | Present et authentification valide | Conserver |
| Existant | Present et authentification invalide | Bloquer |
| Vide | Present | Bloquer |

Une erreur AWS ne doit jamais etre interpretee
comme un secret vide.

Secrets Manager et PostgreSQL ne partagent pas
de transaction atomique.

Le secret est publie avant la creation du compte.
Une interruption peut donc etre reprise avec les
identifiants deja enregistres.

Le verrou PostgreSQL ne protege pas contre un
administrateur independant qui modifie les secrets
en dehors de cette procedure.

Les operations concurrentes d'administration et
de rotation doivent etre exclues pendant
l'initialisation.

## 6. Permissions PostgreSQL

Les scripts de reference sont :

- scripts/postgresql/create-roles.sql
- scripts/postgresql/permissions.sql
- scripts/postgresql/post-migration.sql

L'executable d'initialisation cree les comptes
avec leurs identifiants. Il ne configure pas
automatiquement les permissions applicatives.

Le script create-roles.sql est idempotent et ne
modifie pas les mots de passe existants.

Le script permissions.sql configure les droits
de connexion, les droits du schema public et
les privileges par defaut des objets crees par
signalo_migrate.

Le compte signalo_app dispose des droits
necessaires aux operations applicatives SELECT,
INSERT et UPDATE.

Il ne dispose pas des droits de creation de
tables dans le schema public, de suppression
des donnees applicatives ni de modification
du schema.

La table schema_version reste en lecture seule
pour signalo_app apres la migration et apres
une nouvelle execution de permissions.sql.

Le controle post-migration reste obligatoire.

## 7. Synchronisation Kubernetes

L'executable administratif de production est :

    scripts/sync-signalo-prod-secrets.py

Il reutilise les modules de validation communs
sans modifier le coordinateur de recette.

Sources :

- signalo/prod/postgres-application
- signalo/prod/postgres-migration
- signalo/prod/redis
- signalo/prod/agent-password

Destinations dans le namespace prod :

- db-app
- db-migrate
- redis
- agent-password

La synchronisation utilise une identite IAM
temporaire dediee a la production.

Les quatre objets sont valides cote serveur
avant toute application.

L'application est sequentielle et ne constitue
pas une transaction atomique entre les secrets.

Le coordinateur fonctionne par defaut en simulation.
L'option --apply autorise leur application effective.

## 8. Ordre de mise en service

1. Restaurer le socle reseau et le cluster EKS.
2. Provisionner les ressources de production.
3. Verifier les protections et les identites AWS.
4. Mettre a disposition le certificat CA RDS officiel.
5. Executer la simulation des identifiants.
6. Valider le plan d'initialisation.
7. Executer l'initialisation effective.
8. Repeter la simulation pour verifier la conservation
   des identifiants.
9. Configurer les permissions PostgreSQL.
10. Verifier les autorisations applicatives.
11. Appliquer les ressources Kubernetes de plateforme.
12. Verifier le role IAM de synchronisation.
13. Executer la simulation de synchronisation.
14. Appliquer les quatre secrets.
15. Verifier leur presence et leur integrite sans
    afficher les valeurs.
16. Autoriser la migration et le deploiement uniquement
    dans le cadre du processus de livraison approuve.

Aucune livraison applicative de production ne doit
contourner le processus d'approbation de S2-03.

## 9. Validation hors ligne du 14/12/2026

### Tests Python

| Suite | Tests reussis |
|---|---:|
| Generation des identifiants | 10 |
| Decisions d'initialisation | 26 |
| Integration PostgreSQL locale | 11 |
| Adaptateur Secrets Manager | 24 |
| Coordinateur d'initialisation | 12 |
| Contexte d'execution production | 13 |
| Synchronisation des secrets | 119 |
| Total | 215 |

Les cinq tests des executeurs de synchronisation
sont inclus dans les 119 tests de synchronisation.

Les tests PostgreSQL utilisent une instance
locale jetable PostgreSQL 15.20.

L'authentification SCRAM a ete verifiee avec
un mot de passe correct et un mot de passe
volontairement incorrect.

### Autorisations PostgreSQL

Les validations SQL ont confirme :

- L'initialisation repetee des roles.
- La conservation des mots de passe.
- Le refus des privileges administratifs excessifs.
- La separation des comptes applicatif et migration.
- La creation des objets par signalo_migrate.
- Les operations applicatives autorisees.
- Les privileges par defaut des nouvelles tables.
- La conservation de la protection de schema_version.
- L'integrite finale des donnees.

Seize tentatives d'operations non autorisees
ont ete rejetees avec le SQLSTATE 42501.

Deux anomalies du dispositif de validation ont
ete corrigees :

- La priorite des regles trust sur SCRAM dans
  le conteneur PostgreSQL local.
- Le controle initial des messages d'erreur SQL,
  remplace par la verification du SQLSTATE.

Les journaux des executions initiales et
corrigees sont conserves.

## 10. Validations AWS restant a effectuer

- [ ] Identification des ressources reelles de production.
- [ ] Verification TLS PostgreSQL et Redis.
- [ ] Compatibilite avec les droits de l'administrateur RDS.
- [ ] Simulation de l'initialisation.
- [ ] Publication effective des secrets applicatifs.
- [ ] Authentification des comptes PostgreSQL.
- [ ] Conservation des versions AWSCURRENT apres repetition.
- [ ] Configuration et verification des permissions.
- [ ] Verification de l'identite IAM de synchronisation.
- [ ] Refus des acces croises entre recette et production.
- [ ] Simulation Kubernetes des quatre secrets.
- [ ] Application effective des quatre secrets.
- [ ] Verification de leur integrite.
- [ ] Verification de l'absence de fuite dans les journaux.

La validation hors ligne ne constitue pas une
validation operationnelle AWS.

Les ressources temporaires restent suspendues
jusqu'a la session de validation combinee.
