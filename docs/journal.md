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

## 10/12/2026 — S1-05 : validation de la purge S3

**Ce qui a été réalisé :**

- Implémentation de la purge définitive des versions S3 expirées conformément à D-15 et ET-10.
- Exécution des 79 tests unitaires des fonctions Lambda.
- Recette sur AWS et suppression des ressources temporaires après validation.

**Décisions et raisons :**

Le mode simulation reste activé par défaut. La purge définitive nécessite une activation explicite et une concurrence réservée de 1.

**Résultat :**

- 79 tests unitaires réussis.
- Détection des versions expirées en mode simulation.
- Suppression définitive des trois versions expirées.
- Conservation exacte des quatre autres versions.
- Respect des préfixes autorisés.
- Absence de nouveaux marqueurs de suppression.
- Idempotence de la purge.

**Limites de la validation :**

La mise en production reste conditionnée à la validation de la charge attendue et à la coordination des opérations de restauration.

**Preuves :**

- `evidence/ET-15-terraform-data.txt`

**Compétences mises en pratique :**

Amazon S3, gestion du cycle de vie des données, AWS Lambda, tests unitaires et recette technique.

## 11/12/2026 — S1-06 : IAM et secrets applicatifs

**Ce qui a été réalisé :**

- Séparation des rôles IAM web et worker avec EKS Pod Identity.
- Application du principe du moindre privilège.
- Séparation des identités administratives et applicatives.
- Initialisation de quatre secrets AWS Secrets Manager.
- Injection administrative manuelle des secrets Kubernetes.
- Validation des comptes PostgreSQL applicatif et migration.

**Décisions et raisons :**

Les ressources temporaires sont supprimées après la recette afin de préserver les crédits AWS du compte personnel.

**Difficultés rencontrées :**

Le client redis-cli a rencontré une erreur de vérification du certificat TLS. Le diagnostic progressif a confirmé le fonctionnement du DNS et du réseau TCP.

Le remplacement du client de test par Python 3.12 a permis de vérifier le certificat et le nom du serveur, puis de valider l'authentification et les opérations Redis.

Aucun assouplissement des contrôles de sécurité n'a été nécessaire.

**Résultat :**

- 54 simulations IAM et 26 contrôles RBAC validés.
- Recette fonctionnelle des autorisations et refus S3.
- Trois Jobs Kubernetes de connectivité validés.
- 54 ressources temporaires test et 33 ressources EKS/NAT détruites après la recette.
- 48 ressources du socle réseau et backend Terraform conservés.
- Absence de dérive dans le plan Terraform final.

**Limites de la validation :**

À ce stade, l'utilitaire de synchronisation automatique des secrets, la validation du client redis-py lors du déploiement Signalo et la recette complète de production restaient à finaliser. La décision D-11 ci-dessous précise la suite retenue pour la synchronisation.

**Preuves :**

- `preuves/ET-05-iam-s1-06.txt`
- `preuves/ET-12-validation-securite-s1-06.txt`
- `preuves/ET-13-secrets-s1-06.txt`

**Compétences mises en pratique :**

IAM, EKS Pod Identity, RBAC, gestion des secrets, moindre privilège, authentification PostgreSQL et Redis, diagnostic TLS et maîtrise des coûts AWS.

## 11/12/2026 — Confirmation D-11

**Ce qui a été réalisé :**

- Confirmation de l'architecture manuelle initiale.
- Validation de l'injection manuelle sur AWS et Kubernetes.
- Exécution des 114 tests unitaires de synchronisation.

**Décisions et raisons :**

La synchronisation administrative reste effectuée à la demande, sans opérateur de synchronisation supplémentaire et dans le respect du principe du moindre privilège.

Cette décision limite la complexité opérationnelle et respecte les objectifs de maîtrise des coûts.

**Résultat :**

114 tests unitaires de synchronisation réussis et injection manuelle validée.

**Limites de la validation :**

À ce stade, le parcours administratif complet restait à valider lors du prochain déploiement.

**Compétences mises en pratique :**

Gestion des secrets, contrôle des accès, tests unitaires et choix d'architecture.

## 11/12/2026 — S1-07 : construction et publication ECR

**Ce qui a été réalisé :**

- Construction d'une image commune web, worker et migration.
- Utilisation de Python 3.12 et de dépendances figées.
- Configuration de l'exécution non-root.
- Analyse Trivy avant et après remédiation.
- Création du registre ECR avec Terraform.
- Publication de Signalo 1.0.0-training.
- Vérification de la récupération par digest et de l'intégrité.
- Suppression de l'image temporaire de recette.
- Exécution du scan ECR.

**Décisions et raisons :**

L'application fournie est conservée. Le registre ECR est privé, chiffré et immuable.

**Résultat :**

- 13 tests applicatifs réussis.
- Réduction des constats Trivy de 312 à 254.
- Absence de dérive Terraform après application.
- Immuabilité des tags validée.
- Récupération par digest et intégrité validées.
- Scan ECR terminé.
- Recette technique de publication validée.

**Limites de la validation :**

La recette de sécurité reste partielle en raison des vulnérabilités critiques résiduelles. La mise en production reste bloquée.

**Compétences mises en pratique :**

Docker, conteneurisation, Amazon ECR, Infrastructure as Code, tests applicatifs, analyse de vulnérabilités et intégrité des images.

## 11/12/2026 — S1-08 : recette Signalo 1.0.0

**Ce qui a été réalisé :**

- Déploiement EKS de Signalo 1.0.0 en recette.
- Migration PostgreSQL et vérification des permissions.
- Injection des quatre secrets applicatifs.
- Vérification des sondes web et worker.
- Création du signalement fictif SIG-DBNV3U.
- Traitement de la photo et génération de la miniature.
- Vérification de la notification Voirie en base.
- Authentification agent et modification du statut.
- Remplacement des pods pour vérifier la persistance.
- Création d'un snapshot RDS manuel chiffré.
- Destruction sélective des ressources temporaires.
- Ajout du paramètre Terraform de restauration RDS.

**Décisions et raisons :**

Les ressources persistantes peu coûteuses sont conservées entre les sessions de formation afin de limiter les opérations manuelles de réinitialisation.

**Résultat :**

- Migration PostgreSQL réussie en 9 secondes.
- Permissions PostgreSQL et sondes web et worker conformes.
- Notification Voirie vérifiée en base.
- Authentification agent et modification du statut réussies.
- Persistance du signalement et de la miniature démontrée après remplacement des pods.
- Conservation des secrets et des données S3 vérifiée.

**Limites de la validation :**

La restauration effective reste à démontrer. L'accès HTTPS sera traité en S2-04.

**Preuves :**

- `preuves/ET-06-recette-signalo-1.0.0.txt`
- `docs/redemarrage-recette.md`

**Compétences mises en pratique :**

Déploiement Kubernetes, migrations PostgreSQL, tests de recette, persistance des données, sauvegarde RDS, Infrastructure as Code et maîtrise des coûts AWS.

## 13/12/2026 — S2-01 : validation de la publication ECR

**Objectif :**

Valider la publication automatisée d'une image
dans le registre privé Amazon ECR depuis GitHub Actions.

**Ce qui a été réalisé :**

- Authentification AWS par OIDC sans clé permanente.
- Récupération et analyse d'une image de validation figée par digest.
- Application du contrôle bloquant des vulnérabilités.
- Publication automatisée avec un tag unique et immuable.
- Vérification du digest distant.
- Correction de la politique IAM avec Terraform.
- Vérification indépendante de l'image publiée dans ECR.
- Conservation de l'image Signalo 1.0.0-training.

**Décisions et raisons :**

La publication est conditionnée au succès du contrôle
de sécurité. Une image distincte est utilisée pour
valider le mécanisme technique sans contourner les
restrictions de sécurité de Signalo 1.0.0.

Le rôle IAM de la CI conserve des permissions limitées
aux opérations nécessaires et au registre Signalo.

**Difficultés rencontrées :**

La première tentative de publication a échoué avec
une erreur HTTP 403 lors de l'accès au manifeste ECR.

L'ajout de la permission ecr:BatchGetImage a permis
de résoudre cette erreur sans élargissement général
des droits du rôle IAM.

**Résultat :**

- Plan Terraform : une modification uniquement.
- Aucune ressource créée ou détruite.
- Sept permissions ECR attendues vérifiées.
- Onze étapes GitHub Actions réussies.
- Publication ECR et digest distant validés.
- Immuabilité des tags conservée.
- Image applicative initiale et digest préservés.

**Limites de la validation :**

La publication concerne une image de validation
technique et non une nouvelle version de Signalo.

Les vulnérabilités résiduelles de Signalo 1.0.0
restent documentées et le contrôle bloquant est maintenu.

Le déploiement automatisé en recette et en production
reste à réaliser.

**Preuves :**

- `infra/shared/iam-ci-permissions.tf`
- `.github/workflows/ci-validation.yml`
- `scripts/publish-ci-validation.sh`
- `evidence/S2-01-validation-publication-ecr.txt`
- `docs/analyse-risques-image-1.0.0.md`
- Exécution GitHub Actions : `48977308004`, tentative 2.

**Compétences mises en pratique :**

GitHub Actions, CI/CD, Docker, Amazon ECR,
OIDC, IAM, moindre privilège, Terraform,
analyse de vulnérabilités, intégrité des images
et diagnostic des erreurs de publication.

## 13/12/2026 — S2-01 : finalisation de la chaîne CI

**Objectif :**

Automatiser la construction, les tests, les contrôles
de sécurité et la publication conditionnelle
des images applicatives Signalo.

**Ce qui a été réalisé :**

- Récupération des archives originales depuis S3 privé.
- Vérification de l'intégrité des sources.
- Identification des livraisons par un descripteur JSON.
- Authentification AWS temporaire par OIDC.
- Automatisation des tests unitaires applicatifs.
- Construction Docker avec une image de base figée.
- Vérification de l'architecture et de l'utilisateur non root.
- Intégration des analyses Gitleaks et Trivy.
- Création du script de publication applicative.
- Intégration de la publication conditionnelle dans la CI.
- Génération des références d'image par digest.
- Création de quinze tests automatisés de publication.
- Intégration des tests au workflow de validation plateforme.

**Décisions et raisons :**

La publication applicative est conditionnée au succès
des tests et des contrôles de sécurité.

Les commandes AWS et Docker sont simulées dans
les tests fonctionnels afin de valider le script
sans publier une image applicative vulnérable.

Les images publiées sont identifiées par leur version,
leur commit, leur identifiant d'exécution et leur tentative.

La promotion entre les environnements devra utiliser
une référence d'image immuable par digest.

**Difficultés rencontrées :**

Les vulnérabilités résiduelles de Signalo 1.0.0
empêchent la validation positive réelle de sa publication.

La validation est donc séparée en trois parties :
publication technique réelle, test négatif réel
et tests fonctionnels simulés.

**Résultat :**

- Publication technique ECR réussie.
- Blocage réel de la publication applicative.
- Nettoyage des sources temporaires après échec.
- Quinze tests fonctionnels réussis localement.
- Quinze tests intégrés à la validation automatique.
- Workflow plateforme réussi : dix étapes sur dix.
- Aucun assouplissement de la politique de sécurité.

**Limites de la validation :**

La publication positive d'une livraison applicative
réelle reste conditionnée à une version conforme
aux critères de sécurité.

L'identité binaire de deux constructions indépendantes
n'a pas été démontrée.

Les tests simulés ne remplacent pas une publication
applicative réelle dans ECR.

Les déploiements automatisés en recette et production
restent à mettre en œuvre.

**Preuves :**

- `.github/workflows/ci-application.yml`
- `.github/workflows/ci-platform.yml`
- `.github/workflows/ci-validation.yml`
- `scripts/publish-signalo-image.sh`
- `scripts/tests/test_publish_signalo_image.py`
- `releases/1.0.0.json`
- `evidence/S2-01-validation-ci.txt`
- `evidence/S2-01-validation-publication-ecr.txt`
- `docs/analyse-risques-image-1.0.0.md`
- Exécution négative : `49132923261`.
- Validation plateforme : `49133525023`.

**Compétences mises en pratique :**

Automatisation CI/CD, GitHub Actions, Docker,
Amazon ECR, Amazon S3, IAM, OIDC, Python,
tests unitaires, simulation de commandes,
analyse de vulnérabilités, gestion des erreurs
et traçabilité des livraisons.

## 13/12/2026 — S2-01 : validation complémentaire

**Objectif :**

Renforcer les preuves de sécurité, d'intégrité
et de reproductibilité de la chaîne CI.

**Ce qui a été réalisé :**

- Consultation des journaux détaillés de Trivy.
- Vérification indépendante de l'inventaire ECR.
- Renforcement de la comparaison des digests.
- Ajout de trois tests fonctionnels supplémentaires.
- Validation des dix-huit tests dans GitHub Actions.
- Deux constructions indépendantes sans cache.
- Comparaison des versions Debian et Python.
- Comparaison des empreintes des fichiers applicatifs.

**Résultat :**

- Analyse Trivy réussie, livraison rejetée.
- 88 vulnérabilités bloquantes confirmées.
- Image rejetée absente du registre ECR.
- Deux images existantes préservées.
- Dix-huit tests de publication réussis.
- Deux constructions Docker réussies.
- Versions des dépendances identiques.
- Contenus applicatifs identiques.
- Reproductibilité binaire non obtenue.

**Décisions et raisons :**

Conserver les mises à jour de sécurité du système
et privilégier la promotion d'une image unique
par digest immuable entre les environnements.

Ne pas complexifier le système de construction
uniquement pour obtenir des identifiants identiques.

**Limites de la validation :**

Les mises à jour Debian restent dynamiques.

La cause exacte des différences entre les couches
n'a pas été déterminée.

Les tests de concordance des digests sont simulés.

La publication positive réelle d'une version
applicative conforme reste à démontrer.

**Preuves :**

- `evidence/S2-01-validation-complementaire.txt`
- Commit `7d66691`.
- Exécution GitHub Actions `49136057614`.
- Décision D-14 actualisée.

**Compétences mises en pratique :**

Docker, GitHub Actions, Amazon ECR, sécurité CI/CD,
tests automatisés, contrôle d'intégrité,
gestion des dépendances et analyse de reproductibilité.

## Modèle pour les prochaines séances

### Date — sujet

- **Ce qui a été réalisé :**
- **Décisions et raisons :**
- **Difficulté rencontrée :** erreur exacte, recherches, sources, essais et résultat.
- **Preuves enregistrées :**
- **Compétences :**
