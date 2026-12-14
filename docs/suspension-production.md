# Suspension et restauration controlees de production

## 1. Objet et perimetre

Cette procedure concerne exclusivement la suspension temporaire
de l'environnement de demonstration Signalo en production.

Elle permet de limiter les couts de l'environnement pedagogique
entre les sessions de validation tout en conservant les donnees,
les identifiants et les preuves techniques.

Elle ne constitue pas une procedure normale d'exploitation
du service municipal cible.

La suspension volontaire est incompatible avec les objectifs
de disponibilite du service reel pendant la periode concernee.

References :

- S2-03.
- D-02 : PostgreSQL.
- D-03 : Redis.
- D-04 : stockage des photographies.
- D-11 : gestion des secrets.
- D-15 : sauvegarde et reprise.
- D-16 : journalisation et audit.

## 2. Ressources conservees

Les ressources suivantes doivent etre conservees :

- Bucket S3 de production.
- Configuration de propriete des objets.
- Blocage des acces publics.
- Configuration du chiffrement S3.
- Versionnement S3.
- Politique du bucket.
- Regles de cycle de vie.
- Quatre conteneurs Secrets Manager applicatifs.
- Version Terraform du secret Redis.
- Deux groupes de journaux CloudWatch des fonctions Lambda.
- Cle KMS des alertes.
- Alias de la cle KMS des alertes.

Total : 16 ressources Terraform persistantes dans le module
de donnees de production.

Sont egalement conserves, hors du perimetre de destruction :

- Snapshots PostgreSQL manuels et finaux.
- Snapshots Redis manuels et finaux.
- Sauvegardes automatisees RDS retenues.
- Objets et versions S3.
- Backend Terraform S3 et ses versions.
- Images ECR.
- Artefacts de livraison et preuves de validation.
- Journaux d'audit CloudTrail.
- Journaux EKS conserves selon la politique applicable.

Les snapshots et sauvegardes retenues peuvent generer des couts.

Le secret administrateur RDS gere par AWS n'est pas assimilable
aux quatre secrets applicatifs persistants. Son ARN peut changer
lors de la restauration de PostgreSQL.

## 3. Conditions prealables

Avant toute intervention :

1. Identifier le compte AWS autorise.
2. Confirmer la region eu-west-3.
3. Confirmer le backend prod/terraform.tfstate.
4. Confirmer l'absence de livraison concurrente.
5. Suspendre les declenchements CI/CD de production.
6. Identifier le digest actuellement deploye.
7. Relever les versions des secrets applicatifs.
8. Sauvegarder l'inventaire des ressources Terraform.
9. Relever les donnees applicatives de reference.
10. Relever les versions et empreintes des objets S3 retenus.

Les operations sont effectuees depuis un environnement
administratif autorise.

Les actions Kubernetes et les connexions aux bases privees
necessitent un acces reseau administratif au VPC.

Les plans, states et fichiers JSON Terraform peuvent contenir
des informations sensibles.

Ils doivent rester hors du depot Git, dans un repertoire prive
avec des permissions restrictives.

Aucune valeur de secret ne doit etre affichee dans les journaux
ou incluse dans les preuves publiees.

## 4. Mise en maintenance applicative

Bloquer les nouvelles soumissions et les modifications des agents.

Laisser les workers terminer les traitements en attente.

Verifier notamment :

- Absence de nouveaux signalements.
- Absence de traitement actif.
- Absence de tache differee susceptible de reprendre.
- Absence de migration en cours.
- Coherence des donnees PostgreSQL et des objets S3.

Les controles de file doivent etre adaptes au fonctionnement
de la version de Signalo effectivement deployee.

Une file apparemment vide ne suffit pas a prouver l'absence
de traitement actif ou de tache programmee.

Arreter ensuite les workloads de production.

Suspendre les traitements automatiques susceptibles de modifier
les donnees pendant la sauvegarde, notamment la retention S3.

Verifier que la recette n'est pas affectee.

Enregistrer l'horodatage UTC apres confirmation de l'arret
effectif des traitements :

    QUIESCED_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

Ne jamais antidater cet horodatage pour accepter un snapshot.

Maintenir l'application en maintenance jusqu'a la fin de
la suspension ou jusqu'a l'annulation controlee de l'operation.

## 5. Sauvegardes manuelles

Generer un identifiant unique pour la session :

    STAMP="$(date -u +%Y%m%d-%H%M%S)"

Conventions :

    signalo-prod-postgres-backup-${STAMP}
    signalo-prod-postgres-final-${STAMP}
    signalo-prod-redis-backup-${STAMP}
    signalo-prod-redis-final-${STAMP}

Creer un snapshot manuel de l'instance :

    signalo-prod-postgres

Creer un snapshot manuel du groupe :

    signalo-prod-redis

Les deux snapshots doivent etre disponibles avant toute
modification de la protection contre la suppression.

Utiliser le controle administratif :

    python3 scripts/check-prod-suspension-backups.py \
        --account-id "$ACCOUNT_ID" \
        --rds-snapshot "$RDS_BACKUP" \
        --redis-snapshot "$REDIS_BACKUP" \
        --quiesced-at "$QUIESCED_AT"

Le controle valide :

- Identite AWS et region.
- Origine des snapshots.
- Identite de l'instance source PostgreSQL.
- Disponibilite des sauvegardes.
- Chiffrement PostgreSQL.
- Protection du groupe Redis.
- Concordance des cles KMS lorsque renseignees.
- Fraicheur des snapshots.
- Presence des quatre secrets applicatifs.
- Presence d'une version courante pour chaque secret.

Pour Redis, lorsque le service utilise sa cle de chiffrement
par defaut, le controle ne constitue pas une preuve autonome
du chiffrement du snapshot.

La restauration effective reste necessaire pour demontrer
l'exploitabilite des sauvegardes.

Conserver les identifiants et metadonnees des snapshots.
Ne pas supprimer les sauvegardes precedentes avant validation
de la nouvelle restauration.

## 6. Preparation Terraform

Regenerer les archives Lambda :

    python3 scripts/package-lambdas.py

Conserver les parametres de restauration deja utilises
pour les ressources existantes.

Ne pas modifier arbitrairement rds_snapshot_identifier
ou redis_snapshot_name sur une infrastructure active.

Une modification de ces parametres peut entrainer
un remplacement des ressources.

Fournir le jeton Redis existant via le mecanisme de variable
ephemere Terraform.

Ne pas generer un nouveau jeton.

Conserver la valeur de redis_auth_token_version.

Cette version numerique Terraform est distincte de
l'identifiant VersionId fourni par Secrets Manager.

Configurer temporairement :

    rds_prod_suspension_mode = true

Renseigner les identifiants uniques :

    rds_final_snapshot_identifier
    redis_final_snapshot_identifier

Verifier que ces identifiants ne correspondent pas
a des snapshots deja existants.

Generer un plan de preparation distinct du plan de destruction.

Le plan de preparation doit uniquement contenir les modifications
autorisees relatives a la suspension.

Refuser toute creation, suppression, remplacement ou modification
sans rapport avec cette preparation.

Apres validation explicite, appliquer uniquement le plan
de preparation approuve.

Verifier directement dans AWS que la protection RDS contre
la suppression est effectivement desactivee.

Verifier dans le state les identifiants des snapshots finaux.

Ne pas poursuivre si une modification est encore en attente
ou si une ressource n'est pas disponible.

## 7. Plan de destruction ciblee

Cette operation est exceptionnelle.

Ne jamais executer une destruction globale du module
de donnees de production.

Construire la liste des cibles a partir de l'inventaire reel
et des listes TEMPORARY et OPTIONAL_TEMPORARY definies dans :

    scripts/check-prod-suspension-plan.py

Les ressources facultatives presentes dans le state doivent
etre incluses dans le perimetre de suppression.

Les ressources persistantes doivent en etre exclues.

Toute nouvelle ressource non classee bloque la procedure.

Generer un plan binaire prive avec terraform plan -destroy,
en ciblant exclusivement les adresses autorisees.

Ne pas appliquer directement une commande terraform destroy.

Exporter le plan binaire en JSON dans le repertoire prive.

Utiliser :

    python3 scripts/check-prod-suspension-plan.py "$PLAN_JSON"

Le validateur compare :

- L'inventaire initial du plan.
- Les modifications explicites.
- Les valeurs planifiees disponibles.
- Les listes de ressources autorisees.
- Les protections et identifiants de sauvegarde des bases.

Un plan cible peut legitimement presenter complete=false.

Les ressources non ciblees peuvent etre absentes des sections
resource_changes et planned_values.

Le controle exige leur presence dans prior_state et interdit
leur modification ou leur suppression explicite.

Comparer independamment l'inventaire prior_state du plan
avec l'inventaire reel du state de production.

La seule validation du plan ne prouve pas l'absence de derive
des ressources non ciblees.

Verifier directement dans AWS les ressources persistantes,
les versions des secrets et les protections du bucket.

Toute anomalie, derive, modification concurrente ou difference
d'inventaire bloque l'operation.

## 8. Approbation et execution

Calculer l'empreinte SHA-256 du plan binaire valide.

Conserver l'empreinte, la liste des suppressions autorisees
et la preuve de validation.

Avant l'application :

- Confirmer l'identite AWS et le backend.
- Confirmer le maintien de la maintenance.
- Confirmer l'absence d'operation concurrente.
- Verifier a nouveau les sauvegardes manuelles.
- Verifier les identifiants des snapshots finaux.
- Verifier l'empreinte du plan binaire.
- Confirmer explicitement l'autorisation de suspension.

Appliquer exclusivement le plan binaire approuve.

Ne pas regenerer silencieusement le plan entre son approbation
et son execution.

Fournir les variables ephemeres necessaires lors de l'application
sans les afficher ni les enregistrer dans Git.

En cas d'erreur, ne pas relancer automatiquement la destruction.

Verifier d'abord les ressources restantes, les sauvegardes
et le state Terraform.

## 9. Controles apres suspension

Verifier directement dans AWS :

- Absence de l'instance PostgreSQL.
- Absence du groupe Redis.
- Disponibilite des snapshots manuels.
- Disponibilite des snapshots finaux.
- Conservation des sauvegardes RDS attendues.
- Presence des quatre secrets applicatifs.
- Conservation de leurs versions courantes.
- Presence du bucket S3.
- Conservation des protections du bucket.
- Concordance des versions et empreintes des objets de reference.
- Presence des journaux CloudWatch retenus.
- Presence de la cle KMS et de son alias.
- Absence de mise en suppression de la cle KMS.
- Disponibilite des images ECR et preuves de livraison.
- Conservation des journaux d'audit.

Le state de production doit contenir exactement les ressources
persistantes attendues, hors sources de donnees.

Des outputs obsoletes peuvent subsister apres une operation
ciblee. Ils ne constituent pas une preuve de l'existence
effective des ressources.

Ne pas effectuer d'application Terraform globale pour
corriger les outputs pendant la suspension.

La suspension eventuelle de l'infrastructure partagee
constitue une operation distincte.

Elle necessite de verifier les dependances de la recette,
de la production et de la chaine CI/CD.

## 10. Restauration

Verifier les snapshots disponibles et choisir explicitement
la paire PostgreSQL et Redis a restaurer.

Utiliser les sauvegardes correspondantes a la meme session
de maintenance.

Ne pas restaurer des sauvegardes incoherentes entre elles.

Retablir les ressources reseau et EKS necessaires.

Regenerer les archives Lambda.

Verifier les versions des secrets applicatifs conserves.

Fournir le jeton Redis existant ainsi que sa version numerique
Terraform d'origine.

Configurer les parametres :

    rds_prod_suspension_mode = false

    rds_final_snapshot_identifier = null

    redis_final_snapshot_identifier = null

    rds_snapshot_identifier = "<snapshot PostgreSQL retenu>"

    redis_snapshot_name = "<snapshot Redis retenu>"

La restauration doit retablir :

- PostgreSQL prive et chiffre.
- PostgreSQL Multi-AZ.
- Protection RDS contre la suppression.
- Sauvegardes automatisees PostgreSQL.
- Redis prive et chiffre.
- Authentification Redis.
- TLS Redis obligatoire.
- Deux noeuds Redis.
- Basculement automatique Redis.
- Configuration Multi-AZ Redis.
- Supervision des sauvegardes.
- Configuration de retention des photographies.

Verifier le plan de restauration avant application.

Refuser toute suppression ou tout remplacement inattendu
des ressources persistantes.

La restauration ne doit pas creer une nouvelle version
du secret Redis.

Conserver les parametres de restauration dans la configuration
privee utilisee pendant la duree de vie des ressources.

Ne pas supprimer ces parametres sans examiner les consequences
dans un nouveau plan.

## 11. Reconciliation des endpoints PostgreSQL

Confirmer la disponibilite de PostgreSQL et Redis.

Utiliser le certificat CA RDS valide depuis l'environnement
administratif autorise.

Executer en premier lieu une simulation :

    python3 scripts/reconcile-signalo-prod-endpoints.py \
        --account-id "$ACCOUNT_ID" \
        --rds-ca-bundle "$RDS_CA_BUNDLE"

La reconciliation :

- Identifie les ressources AWS de production.
- Utilise une connexion TLS verify-full.
- Controle les attributs des comptes PostgreSQL.
- Verifie les deux authentifications avant publication.
- Conserve les mots de passe existants.
- Ne cree aucun compte.
- Ne modifie pas Redis ni le mot de passe des agents.

Si une reconciliation est necessaire, examiner les actions
proposees et autoriser explicitement :

    python3 scripts/reconcile-signalo-prod-endpoints.py \
        --account-id "$ACCOUNT_ID" \
        --rds-ca-bundle "$RDS_CA_BUNDLE" \
        --apply

Les secrets PostgreSQL peuvent recevoir une nouvelle version
si leur endpoint a change.

Cette operation n'est pas une rotation de mot de passe.

En cas d'interruption, reprendre la reconciliation avant
toute synchronisation Kubernetes.

Ne pas manipuler manuellement les labels Secrets Manager
sans identifier la version courante et la version preparee.

La mise a jour de deux secrets distincts n'est pas atomique.

Une execution finale en simulation doit indiquer la conservation
des deux secrets, sans nettoyage ou reconciliation restant.

## 12. Verification applicative

Avant toute reouverture :

- Verifier l'authentification PostgreSQL des deux comptes.
- Verifier les privileges PostgreSQL effectifs.
- Verifier l'authentification Redis avec le jeton conserve.
- Verifier les donnees et la version du schema PostgreSQL.
- Verifier la coherence des traitements Redis.
- Verifier les objets S3 de reference.
- Verifier les protections reseau.
- Verifier les identites IAM des workloads.
- Synchroniser les secrets Kubernetes.
- Verifier la configuration Kubernetes de production.
- Redeployer le digest autorise.
- Verifier les replicas et leur repartition.
- Verifier les endpoints health et ready.
- Effectuer des controles fonctionnels non destructifs.
- Verifier la supervision et la journalisation.
- Confirmer la protection RDS contre la suppression.

La synchronisation des secrets et le redeploiement doivent
respecter les autorisations de production.

Une restauration ne constitue pas une autorisation de
promouvoir une nouvelle image.

Enregistrer la duree de restauration et les pertes de donnees
eventuellement constatees.

Comparer ces mesures aux objectifs RPO et RTO du projet.

Ne pas declarer ces objectifs atteints sur la seule base
des tests hors ligne.

## 13. Gestion des incidents

En cas d'echec avant destruction :

- Maintenir la maintenance applicative.
- Conserver les snapshots et les preuves.
- Identifier les modifications effectivement appliquees.
- Retablir la protection RDS si l'instance existe encore.
- Verifier l'etat reel avant toute reprise.

En cas d'echec pendant la destruction :

- Ne pas supprimer les ressources restantes automatiquement.
- Ne pas modifier le state manuellement.
- Verifier les snapshots et les ressources AWS.
- Elaborer un nouveau plan adapte a l'etat constate.

En cas d'echec de restauration :

- Conserver les snapshots d'origine.
- Ne pas exposer l'application.
- Ne pas regenerer les identifiants applicatifs.
- Identifier la cause.
- Examiner un nouveau plan avant reprise.

## 14. Etat de validation

Controles valides hors ligne :

- Configuration Terraform recette et production.
- Schema du fournisseur AWS 6.75.0.
- Parametres RDS et Redis de restauration.
- 33 tests du validateur de plan.
- 16 tests des metadonnees de sauvegarde.
- 15 tests de fraicheur des sauvegardes.
- 20 tests de reconciliation PostgreSQL.
- Controles statiques de l'executable administratif.
- Compatibilite avec un plan cible Terraform 1.17.3
  produit a partir de ressources locales jetables.

Total : 84 tests Python propres aux controles de suspension
et de reconciliation.

Les validations precedentes de l'initialisation et de la
synchronisation des identifiants representent 215 tests
Python distincts supplementaires.

Total cumule : 299 tests Python distincts.

Restent a valider sur AWS :

- Arret effectif des traitements applicatifs.
- Sauvegardes manuelles et finales reelles.
- Comportement des plans de preparation et de destruction.
- Conservation effective des 16 ressources persistantes.
- Restauration PostgreSQL et Redis.
- Conservation des donnees et identifiants.
- Reconciliation des endpoints si necessaire.
- Comportement reel des labels Secrets Manager.
- Synchronisation Kubernetes et reprise applicative.
- Mesure RPO et RTO.

Cette procedure ne constitue pas une preuve de restauration
reussie en production.

Les operations destructives restent interdites tant que
les controles prealables et les plans reels n'ont pas ete
valides explicitement.
