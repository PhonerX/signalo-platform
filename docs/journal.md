# Journal du projet

Les entrées décrivent les travaux réellement réalisés. Les tests et preuves de déploiement seront ajoutés lorsqu'ils auront été effectués.

## 06/12/2026 : clôture de la conception et préparation du dépôt

**Ce qui a été réalisé.** Cahier des charges v1.1 (précision EF-01), inventaire statique de Signalo 1.0.0, décisions D-01 à D-16, schéma d'architecture et estimation AWS Paris rapprochée du calculateur.

**Décisions et raisons.** La solution cible comprend un cluster EKS partagé avec séparation test/production. Le plafond de 700 €/mois HT est confirmé par le candidat. L'estimation nominale est de 582,07 €/mois HT et l'estimation prudente de 660,34 €/mois HT, sans crédits promotionnels AWS. Les crédits du compte personnel sont réservés aux essais pédagogiques temporaires. La précision HT est postérieure aux hypothèses figurant dans les documents d'estimation historiques.

**Difficulté rencontrée.** La tâche 5 de « Design The Solution » (revue croisée avec un autre apprenant) n'a pas pu être réalisée. Aucune séance de revue ni question d'un autre apprenant n'est attestée. Elle reste non réalisée ; le candidat poursuit la planification.

**Documents disponibles.** Cahier des charges, décisions, inventaire, source draw.io et estimation (exports PDF/CSV). L'image du schéma de synthèse reste à exporter. Le dépôt GitHub reste à créer et les tests et déploiements restent à effectuer.

**Compétences.** Travaux de conception préparatoires ; aucune compétence de mise en œuvre n'est déclarée démontrée à ce stade.

## 07/12/2026 — Protection budgétaire du compte AWS

- Vérification du compte AWS personnel : formule Free account plan avec crédits promotionnels.
- Création d'un budget mensuel récurrent de 20 USD dédié à la surveillance des coûts du compte de démonstration.
- Configuration des alertes de consommation réelle à 50 %, 85 % et 100 %, ainsi que d'une alerte prévisionnelle à 100 %.
- Vérification de l'adresse électronique destinataire des notifications.
- Contrôle du statut du budget et de ses seuils : aucun dépassement constaté.
- Suivi complémentaire du solde des crédits promotionnels, leur exclusion du calcul du budget n'ayant pas pu être confirmée.

**Règle d'exploitation :** supprimer les ressources temporaires après les sessions de tests lorsqu'elles ne sont plus nécessaires et contrôler régulièrement la consommation des crédits. Le budget AWS constitue un mécanisme d'alerte et non un plafond bloquant.

Le budget du compte personnel est indépendant du budget de 700 € HT mensuels de Valombre Agglomération. Aucun crédit promotionnel n'est intégré à l'estimation des coûts de production.

**Preuves :**
- `evidence/ET-15-budget.png`
- `evidence/ET-15-budget-alerts.png`

## 07/12/2026 — Validation des tests de Signalo 1.0.0

**Ce qui a été réalisé**

Exécution des tests unitaires de la version originale de Signalo 1.0.0 dans AWS CloudShell, région Europe (Paris), à l'aide d'un conteneur Docker Python 3.12.

- Python : 3.12.16
- Pytest : 8.4.2
- Résultat : 13 tests réussis, aucun échec.
- Durée d'exécution des tests : 0,11 seconde.
- Aucun changement apporté au code source.

**Services nécessaires à l'application en fonctionnement**

| Service | Exigence |
|---|---|
| Python | Version 3.12 |
| PostgreSQL | Version 15 ou supérieure, port 5432 |
| Redis | Version 7 ou supérieure, port 6379 |
| Stockage des photos | Amazon S3 dans l'architecture retenue |

**Processus applicatifs**

| Processus | Commande | Port |
|---|---|---|
| Migration | `python -m signalo migrate` | Aucun |
| Web | `gunicorn --bind 0.0.0.0:8000 --workers 1 --threads 4 "signalo.web:create_app()"` | 8000 |
| Worker | `python -m signalo worker` | 9101 (métriques) |

**Variables d'environnement**

| Variable | Configuration attendue |
|---|---|
| `DATABASE_URL` | Connexion PostgreSQL |
| `REDIS_URL` | Connexion Redis |
| `AGENT_PASSWORD` | Mot de passe de l'espace agents |
| `STORAGE_BACKEND` | `s3` |
| `S3_BUCKET` | Bucket propre à l'environnement |
| `AWS_REGION` | `eu-west-3` |
| `MAX_PHOTO_MB` | 8 par défaut |
| `SIGNALO_ENV` | Nom de l'environnement |
| `LOG_LEVEL` | `INFO` par défaut |
| `WORKER_METRICS_PORT` | 9101 |

Les variables `UPLOAD_DIR` et `S3_ENDPOINT_URL` sont réservées respectivement au stockage local et aux besoins de test.

**Ordre de démarrage**

1. Rendre disponibles PostgreSQL, Redis et S3.
2. Configurer les variables d'environnement et les autorisations IAM.
3. Vérifier la configuration avec `python -m signalo check-config`.
4. Exécuter les migrations de la base de données.
5. Démarrer les processus web et worker après réussite des migrations.
6. Contrôler les endpoints `/health`, `/ready` et `/metrics`.

**Conclusion**

La version 1.0.0 constitue une référence validée par les tests unitaires avant conteneurisation et déploiement. Ces tests ne nécessitent aucun service externe et ne constituent pas encore une validation de l'infrastructure cible.

**Preuve :** `evidence/ET-05-tests-1.0.0.txt`.

## 07/12/2026 — Renforcement de la sécurité du compte AWS

**Ce qui a été réalisé :**

- Vérification de l'activation du MFA sur le compte root.
- Vérification de l'absence de clés d'accès du compte root.
- Vérification de l'existence d'un utilisateur IAM distinct disposant des droits d'administration.
- Activation du MFA sur cet utilisateur IAM.
- Audit des clés d'accès existantes et de leurs dernières dates d'utilisation.
- Désactivation des quatre clés d'accès actives devenues inutiles.
- Vérification finale : aucune clé d'accès IAM active, cinq clés inactives.
- Validation de l'accès administratif à AWS depuis CloudShell après désactivation des clés.

**Décisions et raisons :**

- Réserver le compte root aux opérations qui nécessitent spécifiquement ses privilèges.
- Privilégier les identifiants temporaires fournis par AWS CloudShell pour les opérations de déploiement.
- Ne pas stocker de clés d'accès AWS dans le dépôt GitHub.
- Appliquer le principe du moindre privilège aux rôles techniques de la future infrastructure.
- Conserver provisoirement les anciens utilisateurs IAM et leurs clés désactivées afin de préserver la réversibilité.

**Résultat :** contrôles de sécurité du compte personnel validés avant le provisionnement de l'infrastructure Signalo.

Aucune modification de la formule AWS Free account plan ni création de ressources d'infrastructure n'a été effectuée pendant cette étape.

## 07/12/2026 — Sécurisation du dépôt GitHub public

**Ce qui a été réalisé :**

- Création du fichier `.gitignore` à la racine du dépôt.
- Exclusion des états Terraform, plans de déploiement, fichiers de variables sensibles, identifiants locaux et clés privées.
- Conservation du fichier `.terraform.lock.hcl` pour garantir la reproductibilité des versions des fournisseurs Terraform.
- Analyse de l'historique Git avec Gitleaks v8.30.1, exécuté dans un conteneur Docker depuis AWS CloudShell.

**Résultats :**

- 6 commits analysés.
- 403,67 Ko de données analysées.
- Aucun secret détecté.
- Code de retour : 0.

**Décisions et raisons :**

Le dépôt étant public, un contrôle des secrets sera intégré à la future chaîne CI/CD. Le fichier `.gitignore` constitue une mesure préventive complémentaire.

L'absence de détection par Gitleaks ne garantit pas l'absence absolue de données sensibles. Les fichiers et captures d'écran doivent également être contrôlés avant publication.

**Preuves :**

- `.gitignore`
- `evidence/ET-12-gitleaks.txt`

## 08/12/2026 — Initialisation et sécurisation du backend Terraform

**Ce qui a été réalisé :**

- Installation de Terraform 1.17.3 dans AWS CloudShell.
- Initialisation du fournisseur AWS 6.75.0 et verrouillage de sa version.
- Vérification des trois zones de disponibilité de la région Paris.
- Création des six ressources constituant le backend Terraform.
- Vérification du chiffrement AES256, du versioning, du blocage des accès publics, de la propriété des objets et de l'obligation d'utiliser HTTPS.
- Sauvegarde du state local puis migration vers le backend S3.
- Vérification de la présence des six ressources après migration.
- Vérification de l'absence de modifications nécessaires avec `terraform plan` (code de retour 0).
- Vérification de la création et de la libération des verrous S3.

**Décisions et raisons :**

Conformément à D-05, le stockage distant du state est assuré par S3 avec versioning et verrouillage natif Terraform, sans table DynamoDB supplémentaire. Le nom du bucket est conservé dans une configuration locale, hors du dépôt public.

**Difficultés rencontrées :**

- Première tentative d'application depuis un répertoire incorrect : fichier de plan introuvable.
- Fournisseur AWS introuvable après changement de session ou de configuration du répertoire de données Terraform.

Ces difficultés ont été résolues en utilisant le répertoire de travail approprié, en définissant `TF_DATA_DIR` dans `/tmp` et en réinitialisant Terraform lorsque nécessaire.

**Résultat :** backend opérationnel et contrôles de sécurité validés. Le stockage distant du state permet de poursuivre le projet indépendamment de la session CloudShell.

**Coût prévisionnel pour l'agglomération :** environ 0,07 €/mois HT, déjà intégré à l'estimation globale.

**Preuves :**

- `infra/bootstrap/main.tf`
- `infra/bootstrap/backend.tf`
- `infra/bootstrap/.terraform.lock.hcl`
- `evidence/ET-13-terraform-bootstrap.txt`

**Compétences mises en pratique :** Infrastructure as Code, gestion du state Terraform, sécurisation du stockage AWS, diagnostic d'erreurs et vérification de la conformité de l'infrastructure.

La tâche S1-03 reste ouverte jusqu'à la réalisation et à la validation de l'infrastructure réseau.

## 08/12/2026 — Déploiement et reproductibilité du réseau AWS

**Ce qui a été réalisé :**

- Création du code Terraform de l'infrastructure réseau partagée.
- Mise en place du VPC et des huit sous-réseaux répartis sur deux zones de disponibilité.
- Configuration des tables de routage, de l'Internet Gateway et du Gateway Endpoint S3.
- Création des groupes de sécurité selon les flux autorisés.
- Validation des plans Terraform avec et sans NAT Gateways.
- Déploiement et vérification des 48 ressources du réseau de base.
- Destruction contrôlée des 48 ressources, sans suppression du backend S3.
- Reconstruction du réseau à partir du même code Terraform.
- Vérification finale de l'absence de dérive : code de retour 0.

**Décisions et raisons :**

Le réseau respecte le plan d'adressage défini dans D-12.

Les NAT Gateways sont rendues optionnelles pour les essais
pédagogiques afin de préserver les crédits AWS du compte
personnel. L'architecture cible de Valombre Agglomération
reste inchangée et prévoit une NAT Gateway par zone.

**Difficultés rencontrées :**

- Une première commande de vérification classait
  incorrectement les routes du Gateway Endpoint S3.
  La commande a été corrigée et les routes vérifiées.
- Les règles de sortie des nœuds apparaissaient regroupées
  par port dans AWS CLI. Une interrogation des règles
  individuelles a confirmé les cinq règles attendues.

**Résultat :**

Le cycle de création, destruction et reconstruction de
l'infrastructure réseau de base est validé. Le backend
Terraform reste opérationnel.

Le réseau de base est conservé pour la suite du projet.
Les NAT Gateways restent désactivées.

**Preuves :**

- `infra/shared/`
- `evidence/ET-13-terraform-network.txt`

**Compétences mises en pratique :**

Infrastructure as Code, segmentation réseau, routage AWS,
sécurisation des flux, maîtrise des coûts, contrôle de
dérive et reproductibilité de l'infrastructure.

## 09/12/2026 — Déploiement EKS et isolation Kubernetes

**Ce qui a été réalisé :**

- Création du code Terraform du cluster Amazon EKS.
- Configuration du plan de contrôle Kubernetes en accès privé.
- Configuration des rôles IAM et d'EKS Pod Identity.
- Déploiement de deux nœuds répartis sur deux zones de disponibilité.
- Installation des quatre extensions EKS : VPC CNI, CoreDNS, kube-proxy et EKS Pod Identity Agent.
- Configuration de l'administration Kubernetes via CloudShell VPC.
- Création des namespaces test et prod.
- Configuration des ResourceQuotas, LimitRanges et PriorityClasses.
- Application des NetworkPolicies et des règles RBAC.
- Activation du standard Pod Security restricted:v1.36.
- Déploiement de quatre pods temporaires pour les tests d'isolation.
- Validation de la résolution DNS dans les deux namespaces.
- Validation des 14 contrôles d'autorisation RBAC.
- Validation des quatre tests de communication réseau.
- Validation du refus des communications entre test et prod.
- Validation de la protection de la priorité de production.
- Validation du refus de dépassement du quota CPU.
- Validation du refus d'un pod non conforme au standard Pod Security.
- Vérification de l'absence de dérive Terraform.
- Suppression contrôlée des 33 ressources temporaires.
- Vérification de la conservation des 48 ressources du réseau de base.
- Vérification indépendante des ressources restantes via AWS CLI.

**Décisions et raisons :**

L'architecture cible repose sur un cluster EKS partagé
entre les environnements test et prod, avec une séparation
logique assurée par les namespaces, les NetworkPolicies,
les règles RBAC et les quotas de ressources.

L'API Kubernetes reste privée afin de limiter son exposition.

Le type d'instance EC2 est rendu configurable dans Terraform
pour permettre les essais sur le compte AWS de formation.

Le type m6i.large reste la valeur par défaut pour
Valombre Agglomération. Le type m7i-flex.large est utilisé
pour les essais pédagogiques, avec une capacité nominale
identique de 2 vCPU et 8 Gio de mémoire par nœud.

Les ressources temporaires sont supprimées après validation
afin de préserver les crédits AWS du compte personnel.

**Difficultés rencontrées :**

- Interruption de la session CloudShell pendant
  l'application initiale du plan Terraform.
- Verrouillage résiduel du state Terraform distant.
- Échec de création du groupe de nœuds EKS.
- Refus AWS du type d'instance m6i.large sur le compte Free.
- Perte des données temporaires d'initialisation Terraform
  lors du changement de session CloudShell.

Le diagnostic a été réalisé à partir de l'état Terraform,
des informations du groupe de nœuds EKS et des événements
CloudTrail.

La reprise a été effectuée après sauvegarde du state,
libération du verrou résiduel, suppression du groupe
de nœuds en échec et sélection d'un type d'instance
compatible avec le compte de formation.

Le plan de reprise a créé uniquement les deux ressources
manquantes, sans modifier ni supprimer les 79 ressources
déjà enregistrées.

**Résultat :**

Le cluster EKS et ses deux nœuds ont été déployés
avec succès.

Les contrôles techniques du périmètre S1-04 sont conformes :

- 2/2 nœuds opérationnels.
- 4/4 extensions EKS opérationnelles.
- 17 ressources Kubernetes de configuration déployées.
- 2/2 tests DNS conformes.
- 14/14 contrôles RBAC conformes.
- 4/4 tests d'isolation réseau conformes.
- 3/3 tests de rejet à l'admission conformes.
- 81 ressources Terraform gérées avant nettoyage.
- 33 ressources temporaires supprimées.
- 48 ressources réseau conservées.
- Absence de dérive Terraform avant et après nettoyage.

Aucun changement vers un compte AWS Paid n'a été nécessaire.

L'architecture cible de Valombre Agglomération
reste inchangée.

**Limites de la validation :**

Les tests ont été réalisés avec des charges temporaires.
L'application Signalo et les identités IAM des futurs
pipelines CI/CD restent à valider.

L'isolation réseau est démontrée pour les flux testés.
Le mode strict du VPC CNI reste à évaluer.

**Preuves :**

- `infra/shared/`
- `k8s/platform/`
- `k8s/tests/isolation/`
- `evidence/ET-14-terraform-eks.txt`
- Commit Git : `84352f4`

**Compétences mises en pratique :**

Infrastructure as Code, administration Kubernetes,
Amazon EKS, gestion des identités IAM, RBAC,
segmentation réseau, gestion des ressources,
sécurité des conteneurs, diagnostic CloudTrail,
récupération du state Terraform, tests d'acceptation
et maîtrise des coûts AWS.


## 10/12/2026 — Provisionnement des services de données

**Objectif :**

Provisionner les services PostgreSQL, Redis et S3
des environnements TEST et PROD avec Terraform.

**Ce qui a été réalisé :**

- Création du module Terraform réutilisable `infra/modules/data/`.
- Séparation des configurations `infra/test/` et `infra/prod/`.
- Configuration de PostgreSQL 15.20 et Redis OSS 7.1.
- Création de buckets S3 privés, chiffrés et versionnés.
- Gestion des secrets avec AWS Secrets Manager.
- Configuration des sauvegardes et de leur supervision.
- Configuration des alarmes CloudWatch et des notifications SNS.
- Développement du contrôle quotidien de rétention S3.
- Tests de connexion TLS, d'authentification et de persistance.
- Validation des restrictions réseau.
- Nettoyage des ressources temporaires.

**Décisions et raisons :**

La configuration cible conserve PostgreSQL db.t4g.small,
sept jours de sauvegardes et la haute disponibilité
des services de production.

Le compte personnel utilise temporairement db.t4g.micro,
un jour de sauvegardes RDS et une concurrence Lambda
non réservée afin de respecter les restrictions AWS Free.

Les valeurs cibles du client restent inchangées.

**Difficultés rencontrées :**

Le premier déploiement a rencontré deux erreurs :

- Rétention RDS incompatible avec le compte gratuit.
- Action trop générale dans la politique SNS.

Les paramètres Terraform et les permissions SNS ont
été corrigés. Un plan de reprise a permis de créer
les dix ressources manquantes.

Un incident de collage dans CloudShell a également
endommagé cinq fichiers Terraform locaux.
Les fichiers ont été restaurés depuis Git sans perte
des modifications légitimes.

**Résultat :**

- 39 ressources Terraform déployées temporairement.
- Connexions PostgreSQL et Redis chiffrées : OK.
- Authentification et restrictions réseau : OK.
- Lecture des données après reconnexion : OK.
- Lecture de deux versions S3 : OK.
- Supervision des sauvegardes : OK.
- Actions CloudWatch vers SNS : OK.
- 68 tests unitaires de rétention réussis.
- 5 tests unitaires de supervision réussis.
- Trois plans Terraform conformes.
- Absence de dérive avant nettoyage.
- 39 ressources temporaires supprimées.
- 48 ressources shared et 6 ressources bootstrap conservées.

Aucun passage vers un compte AWS Paid n'a été nécessaire.

**Limites de la validation :**

La haute disponibilité de production n'a pas été
déployée sur le compte personnel.

La restauration des sauvegardes, le basculement Redis,
la réception humaine des notifications SNS et
l'isolation applicative restent à valider.

La Lambda de rétention identifie les versions expirées
et prend en compte les dates initiales des objets restaurés.
Cependant, la suppression définitive reste désactivée.

La rétention absolue D-15 reste donc à finaliser.
Les dernières évolutions de la Lambda ont été testées
localement, sans nouveau déploiement AWS.

**Preuves :**

- `infra/modules/data/`
- `infra/test/`
- `infra/prod/`
- `scripts/package-lambdas.py`
- `evidence/ET-15-terraform-data.txt`
- Commit Git : `b375948`

**Compétences mises en pratique :**

Infrastructure as Code, Amazon RDS, PostgreSQL,
ElastiCache, Redis, Amazon S3, chiffrement TLS,
gestion des secrets, IAM, AWS Lambda, EventBridge
Scheduler, CloudWatch, SNS, tests unitaires Python,
diagnostic Terraform et maîtrise des coûts AWS.


## Modèle pour les prochaines séances

### Date — sujet

- **Ce qui a été réalisé :**
- **Décisions et raisons :**
- **Difficulté rencontrée :** erreur exacte, recherches, sources, essais et résultat.
- **Preuves enregistrées :**
- **Compétences :**

### 10/12/2026 - S1-05 : validation de la purge S3

La purge definitive des versions S3 expirees a ete implementee
conformement a la decision D-15 et a l'exigence ET-10.

Les 79 tests unitaires des fonctions Lambda sont reussis.

Une recette sur AWS a permis de verifier :
- la detection des versions expirees en mode simulation ;
- la suppression definitive des trois versions expirees ;
- la conservation exacte des quatre autres versions ;
- le respect des prefixes autorises ;
- l'absence de nouveaux marqueurs de suppression ;
- l'idempotence de la purge.

Les ressources temporaires de recette ont ete supprimees.

Le mode simulation reste active par defaut. La purge definitive
necessite une activation explicite et une concurrence reservee
de 1.

La mise en production reste conditionnee a la validation de la
charge attendue et a la coordination des operations de restauration.

Preuve : evidence/ET-15-terraform-data.txt.

### 11/12/2026 — S1-06 : IAM et secrets applicatifs

- Separation des roles IAM web et worker avec EKS Pod Identity.
- Application du principe du moindre privilege.
- Separation des identites administratives et applicatives.
- Validation de 54 simulations IAM et 26 controles RBAC.
- Recette fonctionnelle des autorisations et refus S3.
- Initialisation de quatre secrets AWS Secrets Manager.
- Injection administrative manuelle des secrets Kubernetes.
- Validation des comptes PostgreSQL applicatif et migration.
- Validation de trois Jobs Kubernetes de connectivite.

#### Incident TLS Redis

Le client redis-cli a rencontre une erreur de verification
du certificat TLS. Le diagnostic progressif a confirme
le fonctionnement du DNS et du reseau TCP.

Le remplacement du client de test par Python 3.12 a permis
de verifier le certificat et le nom du serveur, puis de
valider l'authentification et les operations Redis.

Aucun assouplissement des controles de securite
n'a ete necessaire.

#### Maitrise des couts

Les 54 ressources temporaires test et les 33 ressources
EKS/NAT ont ete detruites apres la recette.

Les 48 ressources du socle reseau et le backend Terraform
sont conserves. Le plan Terraform final ne presente
aucune derive.

#### Travaux restant a finaliser

- Utilitaire de synchronisation automatique des secrets.
- Validation du client redis-py lors du deploiement Signalo.
- Recette complete de l'environnement de production.

Preuves :
- preuves/ET-05-iam-s1-06.txt
- preuves/ET-12-validation-securite-s1-06.txt
- preuves/ET-13-secrets-s1-06.txt

### 11/12/2026 — Confirmation D-11

- Conservation de l'architecture manuelle initiale.
- Synchronisation administrative a la demande.
- Aucun operateur de synchronisation supplementaire.
- Conservation du principe du moindre privilege.
- 114 tests unitaires de synchronisation reussis.
- Injection manuelle validee sur AWS et Kubernetes.
- Validation restante du parcours administratif complet
  lors du prochain deploiement.

Cette decision limite la complexite operationnelle
et respecte les objectifs de maitrise des couts.

### 11/12/2026 - S1-07 : Construction et publication ECR

- Construction d'une image commune web, worker et migration.
- Python 3.12 et dependances figees.
- Execution non-root.
- 13 tests applicatifs reussis.
- Analyse Trivy avant et apres remediation.
- Reduction des constats de 312 a 254.
- Conservation de l'application fournie.
- Registre ECR prive, chiffre et immuable.
- Creation du registre avec Terraform.
- Aucune derive Terraform apres application.
- Immuabilite des tags validee.
- Publication de Signalo 1.0.0-training.
- Recuperation par digest et integrite validees.
- Suppression de l'image temporaire de recette.
- Scan ECR termine.

La recette technique de publication est validee.

La recette de securite reste partielle en raison
des vulnerabilites critiques residuelles.

La mise en production reste bloquee.

## 11 décembre 2026 — S1-08 : recette Signalo 1.0.0

- Déploiement EKS de Signalo 1.0.0 en recette.
- Migration PostgreSQL réussie en 9 secondes.
- Permissions PostgreSQL vérifiées.
- Injection des quatre secrets applicatifs.
- Sondes web et worker conformes.
- Création du signalement fictif SIG-DBNV3U.
- Traitement de la photo et génération de la miniature.
- Notification Voirie vérifiée en base.
- Authentification agent et modification du statut réussies.
- Persistance du signalement et de la miniature démontrée
  après remplacement des pods.
- Snapshot RDS manuel chiffré créé.
- Destruction sélective des ressources temporaires.
- Conservation vérifiée des secrets et des données S3.
- Ajout du paramètre Terraform de restauration RDS.

Décision : conserver les ressources persistantes peu
coûteuses entre les sessions de formation afin de limiter
les opérations manuelles de réinitialisation.

La restauration effective reste à démontrer.
L'accès HTTPS sera traité en S2-04.

Preuves : preuves/ET-06-recette-signalo-1.0.0.txt
Guide : docs/redemarrage-recette.md
