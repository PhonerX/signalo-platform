# Décisions techniques

Version de travail — 06/12/2026. D-01 validée par le candidat ; D-02 validée par le candidat ; D-03 validée par le candidat ; D-04 validée par le candidat et amendée par D-15 ; D-05 validée par le candidat ; D-06 validée par le candidat ; D-07 validée par le candidat sous réserve des vérifications techniques et budgétaires ; D-08 validée par le candidat ; D-09 validée par le candidat ; D-10 validée par le candidat ; D-11 validée par le candidat ; D-12 validée par le candidat ; D-13 validée par le candidat ; D-14 validée par le candidat (option A, expérimentation avec GitHub Free et AWS Free Tier) ; D-15 validée par le candidat ; D-16 validée par le candidat ; faisabilité globale à confirmer par l'estimation des coûts et les tests d'acceptation du cahier des charges v1.0. Principe directeur : privilégier les solutions les plus simples qui satisfont toutes les exigences.

## Estimation AWS officielle — tâche 4 (06/12/2026)

- Lien public vérifié : [Signalo — Valombre | Paris — test + production](https://calculator.aws/#/estimate?id=df61ff648f0f5c81657636537570ba87ec2a8e17). Lien annoncé valable un an ; aucun secret ou identifiant de compte.
- Calculateur : 584,34 USD/mois, soit 541,01 € HT au taux de travail BCE du 04/12/2026 (1 EUR = 1,0801 USD), 7 012,08 USD/an, coût initial 0 USD. 34 entrées en Europe (Paris), identifiées par les décisions.
- Compléments et réserves : 119,33 €/mois HT (notamment 2 NAT zonales 68,75 € hors export à cause d'une validation bloquante des champs NAT régionales, domaine, OTel/PromQL, réintégration de quotas gratuits et enveloppes de prudence). Détail et rapprochement : `estimation-aws.md` ; exports officiels : `signalo-aws-calculator.pdf` et `signalo-aws-calculator.csv`.
- **Total prudent : 660,34 €/mois HT, marge 39,66 € sous 700 €** ; scénario nominal à 2 nœuds : 582,07 €/mois HT, marge 117,93 €. Les estimations historiques précédentes restent documentées ; cette synthèse les actualise sans modifier les choix D-01 à D-16. Pas de crédits promotionnels pris en compte.
- ET-15 : budget estimé compatible sous hypothèses ; confirmer le périmètre HT/TTC, tarifs/volumes réels (dont OTel Paris), puis tester la conformité et maîtriser le coût. Aucun déploiement ni test réalisé.

| N° | Question | Options étudiées | Choix | Raison, avec l'exigence concernée | Date |
| --- | --- | --- | --- | --- | --- |
| D-01 | Combien de clusters EKS pour la recette et la production ? | A. Un cluster EKS partagé, deux namespaces. B. Deux clusters EKS indépendants. | A. Un cluster EKS en région Paris, namespaces test et prod, avec isolation des ressources et des accès. | Réduire les coûts fixes (OBJ-06, ET-15) et la charge d'exploitation pour l'équipe de trois personnes (OBJ-04). Les deux environnements conservent une configuration applicative comparable et des données et secrets distincts (ET-02). Un cluster mutualisé est une option explicitement autorisée par l'exercice. | 05/12/2026 |
| D-02 | Où héberger PostgreSQL ? | A. Amazon RDS pour PostgreSQL. B. PostgreSQL dans EKS avec StatefulSet ou opérateur, volumes persistants, réplication et sauvegardes. | A. Deux instances RDS PostgreSQL distinctes : recette Single-AZ et production Multi-AZ (une primaire et une instance de secours). Choix validé. | Simplifier l'exploitation et la restauration (OBJ-02, OBJ-04, ET-09), favoriser la disponibilité (OBJ-01), isoler les données et identifiants (ET-02) et respecter la dépendance PostgreSQL >= 15 (ET-05). Coût à valider (ET-15). | 05/12/2026 |
| D-03 | Où héberger la file Redis ? | A. Amazon ElastiCache pour Redis OSS, avec nœuds dédiés. B. Redis dans EKS avec volumes persistants, sauvegardes et mécanisme de réplication/basculement. | A. Deux groupes de réplication ElastiCache Redis OSS 7.1, mode cluster désactivé : recette un nœud, production une primaire et une réplique Multi-AZ. Choix validé. | Réduire les opérations de maintenance (OBJ-04), améliorer la disponibilité (OBJ-01), respecter Redis >= 7 (ET-05), préserver la séparation des files et des identifiants (ET-02). Compatible avec le client Redis non cluster de Signalo. Coût prévisionnel modeste (ET-15). | 05/12/2026 |
| D-04 | Où stocker les photographies et miniatures ? | A. Amazon S3 Standard, deux buckets privés. B. Amazon EFS Regional, systèmes de fichiers partagés. | A. Amazon S3 Standard en région Paris, un bucket par environnement, expiration à 1 095 jours, versioning et purge contrôlée conformément à D-15. Choix validé et amendé. | Stockage natif compatible Signalo (ET-05), isolation (ET-02), résidence UE (ET-01), rétention automatisée (ET-10, OBJ-02), réduction des opérations et coûts (OBJ-04, OBJ-06, ET-15). | 05/12/2026 |
| D-05 | Quel outil décrit l'infrastructure et faut-il Ansible ? | A. Terraform Community Edition, backend S3. B. AWS CloudFormation, piles AWS. | A. Terraform, état distant S3 en région Paris et verrouillage natif ; pas d'Ansible si aucun serveur ne nécessite de configuration spécifique. Choix validé. | Reproductibilité et automatisation (ET-03, OBJ-04), versionnement et contrôle des changements (ET-07), accès et état protégés (ET-12, ET-13), coût marginal faible (ET-15, OBJ-06). | 05/12/2026 |
| D-06 | Comment exécuter les migrations avant une nouvelle version ? | A. Job Kubernetes piloté par le pipeline. B. Init container dans chaque pod. C. Étape manuelle. | A. Job Kubernetes par livraison et environnement, succès obligatoire avant le déploiement web/worker. Choix validé. | Respect de l'ordre de démarrage (ET-06), automatisation et blocage en cas d'échec (ET-07, OBJ-03), réutilisation de la commande native et absence de service dédié (OBJ-04, ET-15). | 05/12/2026 |
| D-07 | Quelle solution de supervision ? | A. Amazon CloudWatch avec Container Insights OTel, Logs, Alarms et Synthetics. B. Prometheus/Grafana dans EKS, Alertmanager et collecte de logs complémentaire. | A. CloudWatch, sous réserve de validation des histogrammes, alarmes et coûts en recette. Choix validé sous réserve des vérifications. | Collecte sur chaque nœud, supervision applicative et infrastructure, alertes et rapports (ET-14, EF-06, EF-08, OBJ-01, OBJ-04), diminution de la maintenance pour trois personnes, supervision externe au cluster. Compétence CP10. Coût à vérifier (ET-15). | 05/12/2026 |
| D-08 | Comment les habitants accèdent-ils à Signalo en HTTPS ? | A. Domaine contrôlé, certificat public ACM avec validation DNS, ALB partagé. B. Certificat public externe importé dans ACM, renouvellement à gérer ; ALB distincts également étudiés. | A. Certificat ACM non exportable en région Paris, deux noms DNS, un ALB public sur deux AZ avec groupes de cibles distincts. Choix validé. | HTTPS valide et accès sécurisé (ET-11, OBJ-05), disponibilité (ET-08), renouvellement géré (OBJ-04), maîtrise des coûts (ET-15, OBJ-06). | 05/12/2026 |
| D-09 | Comment restreindre l’accès à l’espace agents ? | A. Règles ALB par hôte, chemin et IP source. B. AWS WAF. C. Filtrage dans le code applicatif. | A. Règles du même ALB : autorisation conditionnelle, refus 403, authentification existante. Choix validé. | Respect d’ET-11, EF-03 et OBJ-05 sans service supplémentaire ni modification de Signalo ; simplicité (OBJ-04), maîtrise du budget (ET-15). | 05/12/2026 |
| D-10 | Comment donner aux pods les droits AWS nécessaires ? | A. EKS Pod Identity. B. IRSA (IAM Roles for Service Accounts). C. Clés AWS statiques ou rôle des nœuds partagé. | A. EKS Pod Identity, quatre rôles IAM applicatifs (web et worker par environnement), identités et permissions séparées. Choix validé. | Accès S3 sans clés permanentes, privilèges minimaux, séparation test/prod (ET-02, ET-05, ET-12, ET-13, OBJ-05), administration simplifiée (OBJ-04). | 05/12/2026 |
| D-11 | Comment stocker et injecter les secrets ? | A. Kubernetes Secrets seuls. B. Secrets Manager et Kubernetes Secrets synchronisés par procédure administrative. C. External Secrets Operator ou CSI. D. Vault. | B. AWS Secrets Manager Paris, Secrets Kubernetes natifs par environnement, synchronisation explicite par script, rotation contrôlée. Choix validé. | Secrets hors Git et états Terraform, restauration, isolation, accès minimaux et traçabilité (ET-02, ET-07, ET-12, ET-13, OBJ-05), simplicité (OBJ-04). | 05/12/2026 |
| D-12 | Quelle architecture réseau et quel accès administratif ? | A. Deux NAT zonaux. B. Un NAT zonal partagé. C. VPC sans NAT avec endpoints multiples. D. NAT régional. | A. Un VPC IPv4, deux AZ, deux NAT avec EIP fixes, sous-réseaux publics, privés et données isolées, API Kubernetes privée, CloudShell VPC. Choix validé. | Disponibilité (ET-08, OBJ-01), isolation (ET-02), résidence (ET-01), aucun port administratif public (ET-12), simplicité (OBJ-04), maîtrise du budget (ET-15). | 05/12/2026 |
| D-13 | Quelle capacité de calcul et quelle stratégie de réplication ? | A. Deux nœuds EC2 m6i.large On-Demand avec réserve d’un troisième. B. Instances T3 burstables. C. Graviton ARM ou Fargate. | A. Un groupe de nœuds gérés multi-AZ, Linux x86-64, 2 nœuds (min=2, desired=2, max=3), deux réplicas web/worker prod, un de chaque en test, mise à l’échelle contrôlée selon mesures. Choix validé. | Disponibilité et performance (ET-08, OBJ-01), isolation des ressources (ET-02), maintenance simplifiée (OBJ-04), collecte sur chaque nœud (ET-14), budget (ET-15). | 05/12/2026 |
| D-14 | Quelle plateforme CI/CD ? | A. CodePipeline + CodeBuild. B. GitHub Actions pour CI et CodePipeline/CodeBuild pour CD. C. GitHub Actions avec runners CodeBuild temporaires et approbation imposée. | A. CodeConnections, CodePipeline V2 et CodeBuild à la demande ; ECR privé immuable. Dépôt GitHub privé pour la cible client, dépôt pédagogique public pour faciliter la revue (amendement du 07/12/2026). Démonstration adaptée au Free Tier. | ET-04, ET-06, ET-07, EF-04/05, OBJ-03, ET-12/13/15 ; accès EKS privé et approbation IAM indépendante, simplicité. | 06/12/2026 |
| D-15 | Quelle stratégie de sauvegarde et reprise ? | A. Sauvegardes natives RDS/Redis, S3 Versioning avec purge contrôlée à l’échéance, IaC et exercices. B. AWS Backup centralisé et copies supplémentaires. C. Snapshots manuels seuls. | A. PITR RDS 7 j, snapshots Redis 1 j et rapprochement, protection S3 par versions 7 j et purge à 3 ans (révision D-04 validée), procédures et tests de restauration. Choix validé. | RPO 1 h/RTO 4 h (ET-09, OBJ-02, EF-09), rétention 3 ans (ET-10), résidence UE (ET-01), simplicité (OBJ-04), budget (ET-15). | 05/12/2026 |
| D-16 | Comment assurer la traçabilité et protéger les journaux d’audit ? | A. CloudTrail + logs audit/authenticator EKS et CloudWatch existant. B. Suite AWS Config/Security Hub avec CloudTrail. C. Plateforme SIEM autogérée. | A. Un trail, bucket S3 dédié Paris, événements de gestion et données S3 ciblés, audit/authenticator EKS, rétention initiale 90 j, accès et alertes ciblés. Choix validé. | ET-12, ET-13, OBJ-05 (traçabilité), ET-01 (résidence), OBJ-04 (simplicité), ET-15 (coût). | 05/12/2026 |

## D-01 — Conditions et limites

- Un seul plan de contrôle EKS avec une version Kubernetes en support standard ; capacité de calcul répartie sur au moins deux zones de disponibilité. Dimensionnement à confirmer.
- Namespaces test et prod ; mêmes modèles de déploiement, configuration et ressources ajustées par environnement.
- Bases ou instances logiquement séparées, files Redis distinctes et stockage photos isolé, avec identifiants propres à chaque environnement. Choix des services à définir dans les décisions suivantes.
- RBAC et identités distinctes : le déploiement de recette ne doit pas pouvoir modifier la production ; la promotion nécessite une approbation humaine.
- NetworkPolicies effectivement appliquées par le réseau du cluster, restrictions d'accès aux services AWS et quotas/limites de ressources pour éviter qu'un test ne monopolise la capacité de production.
- Aucun port d'administration ouvert à Internet. Accès d'administration contrôlé et journalisé.
- Risque résiduel : une panne du cluster, une mauvaise configuration globale ou une mise à niveau du plan de contrôle peut affecter les deux environnements. Deux clusters offriraient une isolation plus forte et permettraient de tester les mises à niveau indépendamment. Ce risque doit être pris en compte pour OBJ-01 et réévalué lors de la validation de la disponibilité et du budget.
- Preuves : inventaire du cluster et des namespaces, contrôle des droits et des flux réseau, test de refus d'accès aux données de production depuis la recette, contrôle des quotas et test de charge, exécution de la promotion avec approbation.
- La disponibilité de 99,5 % n'est pas démontrée par ce choix seul.

## D-02 — Configuration retenue, conditions et limites

- RDS PostgreSQL 15 dans les deux environnements, même version mineure et paramètres applicatifs ; vérifier le support standard à la création.
- Deux instances distinctes db.t4g.small (2 vCPU et 2 Gio chacune), 20 Gio gp3 par instance logique, dimensionnement initial à confirmer par les tests de charge et la supervision des connexions, de la mémoire, des crédits CPU et du stockage.
- Recette Single-AZ, production Multi-AZ avec une instance de secours synchrone dans une autre zone, basculement automatique. Ce n'est pas un cluster RDS à trois instances. La recette reproduit le moteur et la configuration applicative, mais pas la haute disponibilité ; activer temporairement Multi-AZ en recette pour tester le basculement si nécessaire.
- Instances privées dans les sous-réseaux de base de données, chiffrement au repos, TLS avec validation du certificat, groupes de sécurité et politiques réseau autorisant 5432 uniquement depuis les workloads autorisés. Identifiants distincts par environnement, compte applicatif non administrateur ; secrets hors Git.
- Sauvegardes automatiques et PITR de sept jours, en région Paris. RDS transfère les journaux de transactions toutes les cinq minutes ; surveiller le dernier point restaurable. La réplication ne remplace pas les sauvegardes.
- Tests : créer des signalements horodatés, simuler un incident en recette, restaurer à un instant choisi dans une nouvelle instance, reconnecter Signalo en modifiant le secret de connexion, mesurer la perte et le temps de reprise, tester le parcours utilisateur complet ; RPO <= 1 h et RTO <= 4 h à démontrer. Vérifier également l'isolation test/prod et le basculement. Ni la disponibilité mensuelle ni le RPO/RTO ne sont garantis par le seul choix de RDS.
- PostgreSQL dans EKS peut réduire la facture directe mais nécessiterait au minimum des volumes persistants, une réplication et un mécanisme de basculement pour la production, des sauvegardes de base et archivage WAL, des tests et maintenance à notre charge. Éviter cette complexité pour l'équipe de trois personnes.

## D-03 — Configuration retenue, conditions et limites

- Redis OSS 7.1, vérifier le support standard à la création. Utiliser ElastiCache avec nœuds (pas Serverless ni sharding) et mode cluster désactivé, compatible avec redis.Redis.from_url() et les commandes LPUSH, BRPOP, LLEN et PING de jobs.py.
- Deux groupes distincts, cache.t4g.micro (0,5 Gio par nœud) : recette un nœud, production une primaire et une réplique dans deux zones avec basculement automatique. Configurations applicatives identiques, différence de redondance assumée. Dimensionnement à valider en charge.
- Accès par endpoint primaire (6379) depuis web/worker autorisés, sous-réseaux privés, groupes de sécurité et politiques réseau ; chiffrement au repos et TLS avec vérification du certificat, authentification propre à chaque environnement, REDIS_URL (rediss://) injectée depuis un secret. Aucune exposition publique. Le processus migrate n'a pas besoin de Redis.
- Politique maxmemory-policy=noeviction pour éviter de supprimer des tâches sous pression mémoire ; alerter sur consommation mémoire/CPU, crédits CPU, réplication, erreurs d'écriture et longueur de file. Surveiller les tâches et la réussite réelle du traitement des photos.
- Prévoir sauvegarde quotidienne avec rétention d'un jour en production (hypothèse initiale) ; restaurer uniquement après vérification de cohérence avec PostgreSQL, pour ne pas rejouer aveuglément d'anciennes tâches. Une sauvegarde de la file ne couvre pas le RPO de la base, qui relève de D-02.
- Limite : la réplication Redis OSS standard est asynchrone et une panne peut perdre des tâches. L'analyse statique de Signalo 1.0.0 révèle que BRPOP retire une tâche avant son traitement, sans accusé de réception ni remise en file ; le signalement est enregistré dans PostgreSQL avant le push Redis. Un crash ou une erreur d'enfilement peut donc laisser une miniature en attente ou une notification manquante. Les signalements restent dans PostgreSQL selon son propre mécanisme de reprise. Tester ces scénarios en recette, consigner toute anomalie reproduite pour Studio Ardoise, prévoir une procédure de rapprochement contrôlée des signalements non traités et ne pas modifier le code métier. ElastiCache ne garantit pas un traitement exactement une fois.
- Preuves : séparation des files, contrôle TLS/authentification, dépôt avec/sans photo et notification, panne du worker et reprise, basculement Redis en recette avec réplique temporaire si nécessaire, vérification des alertes EF-06 et des parcours EF-01/EF-02. Si un défaut empêche le respect d'une exigence, bloquer la promotion et documenter le risque.

## D-04 — Configuration retenue, conditions et limites

- Deux buckets S3 Standard privés et distincts en région Paris (eu-west-3), un pour la recette et un pour la production. La mutualisation d'un bucket serait possible avec des préfixes et des permissions distincts, mais Signalo 1.0.0 ne propose pas de préfixe d'environnement configurable : le code utilise directement photos/ et thumbnails/. Deux buckets permettent de changer uniquement S3_BUCKET, simplifient l'isolation IAM et les tests de rétention, sans coût fixe supplémentaire par bucket. Stockage des originaux et des miniatures (préfixes photos/ et thumbnails/), indépendant des pods et accessible à web/worker. Aucun volume Kubernetes partagé ni pilote CSI supplémentaire.
- Signalo 1.0.0 prend en charge S3 via boto3 : STORAGE_BACKEND=s3, S3_BUCKET propre à l'environnement, AWS_REGION=eu-west-3, sans S3_ENDPOINT_URL personnalisé pour AWS. Utiliser des identités IAM de pods distinctes par environnement, selon le mécanisme EKS à définir, sans clés AWS permanentes. Autoriser seulement GetObject, PutObject sur les préfixes nécessaires et ListBucket pour HeadBucket sur le bucket associé ; pas de DeleteObject pour l'application. Les photos sont servies par Signalo via /media, pas par publication du bucket.
- Bloquer l'accès public, imposer HTTPS, chiffrement serveur SSE-S3, désactiver les ACL (propriété Bucket owner enforced). Pas de réplication hors région. Prévoir un endpoint VPC de type gateway pour S3, sans coût horaire, associé aux tables de routage privées. Ne pas bloquer les accès nécessaires à d'autres services utilisant S3 (p. ex. ECR).
- Règles Lifecycle d'expiration des objets des deux préfixes après 1 095 jours, approximation de trois ans, sans transition vers Glacier à ce stade. S3 calcule l'expiration à partir de la date de création de chaque objet avec arrondi UTC et exécution asynchrone ; une miniature produite plus tard ou un objet réécrit peut avoir une échéance différente. Si l'exigence impose l'anniversaire calendaire exact ou la suppression simultanée stricte de tous les objets d'un signalement, valider cette interprétation et adapter le mécanisme. Tester les règles accélérées seulement sur des objets fictifs isolés en recette.
- Décision initiale (historique) : versioning désactivé pour éviter de conserver des versions après expiration. Amendement validé avec D-15 : versioning activé sur les deux buckets, expiration des versions non courantes après 7 jours et purge quotidienne contrôlée à l'échéance absolue de 1 095 jours ; voir conditions, limites et chiffrage D-15. Pas de sauvegarde photo indépendante à ce stade. Empêcher la destruction accidentelle du bucket de production (pas de force_destroy, permissions minimales et protections IaC adaptées).
- La suppression S3 n'efface pas les références aux photos en PostgreSQL. L'analyse statique de web.py montre que /media renvoie une erreur 404 pour un objet manquant ; vérifier le comportement de l'interface après expiration, signaler toute anomalie reproduite à Studio Ardoise, ne pas modifier le code métier sans autorisation.
- Preuves : téléverser une photo, vérifier la génération et l'affichage de sa miniature, remplacer un pod et confirmer la persistance, vérifier l'accès inter-environnements refusé, le chiffrement, le blocage public, les règles de rétention et la suppression effective sur objets fictifs de recette, puis vérifier le parcours avec une référence expirée. Mesurer aussi la disponibilité des sondes et la latence en charge.
- L'alternative EFS Regional fournit un système de fichiers partagé mais nécessite le pilote CSI EFS, des points de montage et des volumes ; les politiques de cycle de vie EFS déplacent les fichiers entre classes de stockage, elles ne les suppriment pas après trois ans. Prévoir un mécanisme de suppression supplémentaire si EFS était retenu.

## D-05 — Configuration retenue, conditions et limites

- Terraform Community Edition (CLI sans abonnement pour cet usage), provider AWS, version de Terraform supportant le verrouillage S3 natif et les arguments write-only (>= 1.11, voir D-11), versions exactes à sélectionner et figer au démarrage de l'implémentation. Conserver .terraform.lock.hcl dans Git et fixer les versions des modules. CloudFormation est également conforme et prend en charge les états sans backend supplémentaire ; Terraform est retenu pour la cohérence du workflow, la lisibilité et la réutilisation des configurations. Ne pas combiner les deux outils pour gérer les mêmes ressources.
- Décrire le réseau, les groupes de sécurité, EKS et ses nœuds, RDS, ElastiCache, buckets photos, IAM, ECR, budget et ressources de supervision via Terraform. Déployer les workloads et la configuration Kubernetes déclarative via manifestes versionnés ; les éventuels add-ons ou charts sont attribués à un seul outil, sans double gestion. Aucun service HCP Terraform payant, ni serveur Terraform dédié.
- Organisation initiale retenue : un dépôt signalo-platform, dossier infra/ avec bootstrap/, shared/, test/ et prod/ ; mutualiser uniquement les modules réellement réutilisés, notamment les services propres aux deux environnements. État de shared pour VPC/EKS et composants partagés ; états de test et prod séparés pour les services propres à chaque environnement. Transmettre les identifiants non sensibles nécessaires par des interfaces explicites, sans accorder à la recette l'accès à l'état de production. Les plans et applications de shared/prod sont protégés et soumis à approbation ; le cluster partagé reste un risque commun.
- Créer un troisième bucket S3, exclusivement pour les états Terraform, distinct des deux buckets photos. Versioning activé, SSE-S3, HTTPS obligatoire, blocage public, permissions minimales pour les administrateurs et le pipeline ; aucune permission pour les pods applicatifs. Clés d'état distinctes par périmètre et accès limités à chaque clé et au verrou associé. Backend S3 avec use_lockfile=true ; pas de table DynamoDB supplémentaire. Le verrouillage protège contre les écritures concurrentes d'un même état, mais pas contre les changements concurrents entre états interdépendants : appliquer dans l'ordre et sérialiser les opérations partagées.
- Bootstrap documenté : vérifier d'abord l'alerte AWS Budgets requise (ET-15), créer le bucket d'état avec une petite configuration Terraform indépendante à état local protégé, puis migrer l'état bootstrap vers une clé dédiée du backend S3. Conserver le backend jusqu'à la fin des opérations de destruction ; documenter la migration finale de son état vers un emplacement local protégé avant suppression éventuelle du bucket et de ses versions, après confirmation. Prévoir protection contre la destruction involontaire et procédure de récupération de version du state. Ne pas appliquer la rétention des photographies au bucket d'état.
- Les états, plans et variables sensibles peuvent contenir des secrets en clair pour qui peut les lire ; chiffrement seul ne suffit pas. Ne jamais les publier dans Git, logs, captures ou artefacts publics. Utiliser des identités temporaires et mettre en place des permissions CI/CD distinctes ; le mode précis d'injection des secrets est à décider ultérieurement. Respecter les contraintes de résidence des données, y compris pour les artefacts sensibles. Ne pas stocker de mot de passe dans le code Terraform.
- Workflow cible : fmt, init, validate, plan, revue puis apply du plan approuvé ; plans sensibles protégés et à durée de vie courte ; nouveau plan si changement de configuration ou état obsolète. Vérifier l'absence de changement inattendu lors d'un second plan après application ; dérive éventuelle investiguée et corrigée dans Git. Ordre création bootstrap, shared, test/prod ; opérations de suppression dans l'ordre inverse, après vérification des sauvegardes et autorisation. Ne pas confondre déploiement IaC et déploiement applicatif ; les migrations sont décrites dans D-06.
- Pas d'Ansible dans l'architecture retenue : EKS Managed Node Groups avec AMI optimisée EKS standard, aucun serveur applicatif autonome ni bastion à configurer ; RDS/Redis/S3 sont des services gérés ; les agents de collecte par nœud seront déployés via Kubernetes (DaemonSet ou add-on adapté). Les mises à jour des nœuds restent à planifier et automatiser via la configuration du groupe géré. Si un serveur nécessitant une configuration spécifique est ajouté ultérieurement, réintroduire Ansible conformément à ET-03, avec preuve d'idempotence.
- Approche pédagogique validée : privilégier des ressources explicites, variables et outputs simples, peu de modules (uniquement si utiles), sans Terragrunt ni HCP Terraform. Le candidat débute avec Terraform, CloudFormation et Ansible ; construire progressivement, expliquer le code et les commandes, vérifier les résultats, collecter les preuves et préparer les questions du jury en français. La maîtrise et la capacité à défendre les choix priment sur la sophistication technique.
- Le kit final exige la compétence CP2 (automatisation du déploiement d'une infrastructure) ; les preuves Terraform la documenteront. CP1 (automatisation de création de serveurs) est à évaluer selon les preuves réelles, sans prétendre avoir utilisé Ansible. Preuves D-05 : code versionné, plan expurgé, application réussie, état distant et verrouillage, second plan sans changement non prévu, test de reconstruction et de destruction contrôlée, README avec prérequis, commandes et vérifications. Aucune ressource n'est créée à ce stade.

## D-06 — Configuration retenue, conditions et limites

- Utiliser la commande native python -m signalo migrate, avec la même image immuable (digest) que celle destinée aux processus web et worker. Un Job batch/v1 dans le namespace concerné, avec une seule réussite attendue et un parallélisme de 1. Pas de CronJob, de serveur supplémentaire ou de nouvel outil de migration. La commande 1.0.0 utilise DATABASE_URL, applique les fichiers SQL manquants dans l'ordre, enregistre leur numéro dans schema_version, les exécute chacun dans une transaction et utilise un verrou consultatif PostgreSQL. Une migration déjà appliquée est ignorée ; la commande n'est pas une procédure de retour arrière.
- Même manifeste paramétré pour test et prod, nom unique par livraison/tentative pour éviter de confondre un ancien Job réussi avec une nouvelle exécution. Identité/secret DATABASE_URL propres à l'environnement, accès réseau uniquement à la base associée, droits DDL limités nécessaires aux migrations (compte distinct du compte applicatif de fonctionnement), pas de privilège administrateur RDS ni de clés AWS pour le Job. Désactiver le montage du jeton Kubernetes si inutile. Les secrets ne sont ni affichés ni stockés dans Git. La commande n'a pas besoin de Redis, de S3 ou de mot de passe agent.
- Configuration initiale retenue : restartPolicy Never, backoffLimit 1, activeDeadlineSeconds 300 (5 min), ressources CPU/mémoire modestes à dimensionner en recette. Une ou plusieurs tentatives techniques peuvent être exécutées par Kubernetes ; ne pas présenter le Job comme une garantie d'exécution exactement une fois. Le pipeline vérifie les états Complete et Failed, avec un délai borné légèrement supérieur au délai du Job, collecte les logs et échoue si le succès n'est pas établi. Conserver les preuves expurgées avant nettoyage automatique (ttlSecondsAfterFinished 86400, 24 h, hypothèse). Adapter ces délais aux migrations réellement fournies.
- Parcours : construire et analyser l'image, publier au registre, exécuter le Job de recette, vérifier son succès, puis déployer web/worker, contrôler rollout, sondes et tests fonctionnels, y compris traitements du worker. Après validation humaine, promouvoir exactement le même digest en production, vérifier compatibilité/sauvegarde, exécuter le Job de production, puis déployer web/worker et vérifier les parcours. Sérialiser les livraisons par environnement. La recette ne déclenche jamais une migration sur la base de production.
- Un échec du Job bloque l'application des nouveaux manifests et la promotion, avec alerte et traces. Cela ne garantit pas que la base est inchangée : chaque migration SQL possède sa propre transaction et une migration antérieure réussie peut rester appliquée. En cas d'échec, examiner le schéma enregistré, les transactions et les journaux, ne pas relancer aveuglément. Tester que la version précédente reste utilisable ; sinon appliquer le plan d'incident.
- Le contrôle /ready de Signalo 1.0.0 refuse un schéma plus ancien que REQUIRED_SCHEMA, mais accepte un numéro plus récent ; il ne suffit donc pas à établir la compatibilité avec une migration ultérieure. Vérifier en recette la compatibilité des versions web et worker avec le nouveau schéma, y compris pendant le déploiement progressif et le rollback. Avant toute migration de production, disposer d'un point de restauration vérifié (D-02). Si incompatible ou destructive, suspendre la promotion et convenir d'une procédure de migration et de reprise avec Studio Ardoise. Éviter la restauration automatique qui pourrait perdre les écritures postérieures à la sauvegarde. Un rollback Kubernetes remet l'image précédente, pas le schéma PostgreSQL ; cible de 15 min uniquement si compatibilité établie, sinon procédure RPO/RTO et réconciliation des écritures.
- Sondes web /health (vivacité) et /ready (disponibilité) ; le worker ne dispose pas de ces routes, vérifier les métriques et le traitement réel. Ne pas s'appuyer sur la sonde seule pour autoriser le lancement du worker.
- Alternative init container : les migrations manquantes sont protégées par le verrou PostgreSQL, mais chaque démarrage de pod relance au minimum la vérification et le contrôle de livraison est dispersé. Alternative manuelle : utile en diagnostic contrôlé, mais ne satisfait pas à elle seule le pipeline automatisé. Préférer un Job dédié, lisible et facile à démontrer.
- Preuves : première migration sur base de recette vide, exécution répétée sans nouvelle migration, logs avec numéro de schéma, échec contrôlé sur base fictive avec configuration erronée, absence de rollout/promotion après cet échec, refus d'accès inter-environnements, test du schéma ancien (/ready 503), puis publication réussie et rollback compatible chronométré. Vérifier le traitement des photos et notifications. Toute anomalie reproduite est consignée et transmise à Studio Ardoise. Analyse statique de la version 1.0.0 uniquement à cette étape ; aucun test d'exécution ou provisionnement.

## D-07 — Configuration retenue, conditions et limites

- Retenir Amazon CloudWatch dans eu-west-3, add-on EKS amazon-cloudwatch-observability en mode OTel Container Insights (OpenTelemetry). Sélectionner une version compatible EKS supportant les ServiceMonitor/PodMonitor (fonction documentée à partir de la version 8.0.0), installer seulement les CRD nécessaires et les cibles de collecte, pas le serveur Prometheus. Collecteurs CloudWatch/OTel et Fluent Bit sur chaque nœud, découverte des pods web (8000/metrics) et worker (9101/metrics) de chaque namespace, intervalle initial 60 s. Une seule collecte par cible ; filtrer les séries inutiles et désactiver la publication Classic en double, Application Signals/traces et enrichissements AWS facturables non requis. Les métriques de base RDS et ElastiCache restent dans leurs namespaces CloudWatch natifs.
- L'ancien collecteur Prometheus CloudWatch de type EMF ignore les histogrammes ; ne pas l'utiliser pour la latence. OTel CloudWatch et PromQL sont documentés en région Paris, y compris les fonctions histogrammes, tableaux de bord et alarmes PromQL. Vérifier en recette la disponibilité de l'add-on/version et du provider Terraform compatible, les six métriques Signalo, leur nom et leurs dimensions après conversion, compteurs, jauges et histogrammes, ainsi que l'agrégation par environnement. Vérifier P95 et proportion de réponses sous 1 s à partir des buckets et des tests de charge ; exclure les requêtes de sondes/collecte du trafic utilisateur, éviter de moyenner les P95 par pod. Si la collecte ou les alarmes indispensables ne fonctionnent pas sans complexité excessive, réouvrir D-07 et évaluer Prometheus/Grafana avec Alertmanager, Fluent Bit et backend de logs.
- Journaux JSON stdout du web, worker et migrations (D-06), Fluent Bit en DaemonSet vers des groupes CloudWatch Logs régionaux distincts test/prod ; vérifier les journaux de contrôle requis, les droits et la résidence UE. Rétention initiale 30 jours pour les logs applicatifs (hypothèse, ajustable) et export des rapports mensuels expurgés ; analyser Logs Insights, filtrer les données sensibles, ne pas collecter corps de requêtes, photos ou secrets. Accès IAM distinct, pas d'accès de recette aux données de prod ; aucun endpoint /metrics ou accès administratif public, autoriser seulement les collecteurs internes. Ne pas publier des captures contenant des données personnelles.
- Deux tableaux de bord versionnés, recette et production, incluant débit HTTP, erreurs 5xx, latence P95, disponibilité synthétique, longueur file Redis, jobs réussis/échoués, CPU, mémoire, stockage, pods indisponibles, état des dépendances et vues de logs web/worker. La jauge de file décrit une file partagée : ne pas sommer les copies par pod ; privilégier la jauge web collectée à chaque scrape, vérifier sa fraîcheur et corréler avec disponibilité Redis et traitement worker. Un worker sans tâche n'est pas nécessairement en panne ; alerter sur absence de worker/metrics, file non vide croissante ou persistante et absence de succès sur une fenêtre adaptée, séparément des tâches en erreur.
- Supervision synthétique indépendante du cluster : CloudWatch Synthetics, un canary par environnement toutes les 5 min, HTTPS vers le parcours public de production sans données personnelles ; recette via accès autorisé, VPC et chemin réseau si nécessaire. Vérifier réponse, certificat et contenu simple du formulaire, et éventuellement une route de disponibilité autorisée qui prouve l'état des dépendances sans rendre les détails internes publics. Aucun dépôt de signalement réel par canary ; tester le parcours complet en recette par CI/CD. Artefacts canary dans un bucket S3 dédié privé Paris, rétention 30 jours ; limiter collecte et traces inutiles. Calculer le taux de succès sur les périodes attendues, distinguer manquants de succès, indiquer la résolution 5 min et les limites de mesure ; ne pas extrapoler une courte démonstration à 99,5 % mensuels.
- Alarmes CloudWatch standard/PromQL vers SNS par e-mail avec environnement, gravité, service, équipe responsable et action à réaliser. Exemples initiaux à confirmer : échec/absence de canary, P95 >= 1 s sous trafic suffisant, hausse erreurs HTTP 5xx, worker indisponible ou erreurs de traitement, backlog sans progrès, saturation CPU/mémoire/disque, RDS stockage/connexions/crédits, Redis mémoire/évictions/réplication. Détecter la perte de télémétrie distinctement des requêtes rares ; calibrer les fenêtres et les seuils en recette. Équipes : exploitation plateforme pour réseau/nœuds/dépendances, Studio Ardoise pour défaut logiciel confirmé, astreinte responsable de qualifier et transmettre. Vérifier abonnement SNS, réception horodatée sous 5 min après détection (OBJ-04), retours OK. Détection elle-même dépend de l'intervalle de collecte et de la fenêtre d'évaluation. Les alarmes et canaries restent hors cluster, mais la perte des agents peut interrompre les données internes.
- IaC Terraform pour add-on, IAM, log groups, tableaux de bord, alarmes, SNS, canaries et stockage artefacts ; manifests des monitors/CRD versionnés selon D-05. Preuves CP10 : présence des agents sur chaque nœud, métriques natives, logs web/worker, preuve de séparation et test de charge P95, panne simulée en recette (web/worker/file), alerte e-mail et retour au service, test externe d'indisponibilité, rapport mensuel trafic/temps de réponse/erreurs et fiche d'anomalie. Ne pas confondre /health (processus en vie) avec service utilisable.
- Alternative Prometheus/Grafana auto-hébergée : compatible nativement avec les histogrammes ; chart kube-prometheus-stack, node-exporter DaemonSet, stockage persistant, Alertmanager, collecte/stockage des logs supplémentaire et contrôle externe de disponibilité nécessaires. Coût logiciel direct nul, mais nœuds, EBS, maintenance et risque de perte de supervision lors d'une indisponibilité du cluster. CloudWatch est retenu pour réduire les composants à exploiter ; le choix reste conditionné à la validation du budget et des fonctionnalités. Analyse et estimation seulement, aucun déploiement.

## D-08 — Configuration retenue, conditions et limites

- Utiliser un domaine ou sous-domaine contrôlé par le candidat ; noms illustratifs signalo.example.com (prod), signalo-test.example.com (recette), exemples documentaires uniquement, non utilisables comme domaines du candidat. Aucun domaine client fictif ni domaine AWS ELB utilisé comme identité du certificat. Domaine réel à confirmer avant achat/provisionnement ; réutiliser un domaine existant si autorisé, sinon budget indicatif de 20 €/an pour un domaine standard non premium. Route 53 zone publique standard et deux enregistrements Alias A vers le même ALB ; si DNS existant externe, CNAME des sous-domaines et validation ACM chez le fournisseur existant. Route 53 résout les noms, ne transporte pas les requêtes applicatives. Ne pas acheter de domaine sans accord du candidat.
- Certificat public ACM non exportable dans eu-west-3, couvrant les deux noms exactement (SAN), avec CNAME de validation maintenus dans DNS pour le renouvellement automatique tant que certificat en usage. Pas de certificat auto-signé ou import manuel, pas de clé privée dans Git ni dans des secrets Kubernetes pour ce TLS. Surveiller échéance et renouvellement. Retenir une politique TLS compatible TLS 1.2/1.3, version à vérifier. Port 443 en HTTPS ; port 80 uniquement pour redirection HTTPS, sans servir l'application en clair, et refuser les noms inconnus en HTTPS.
- Un Application Load Balancer internet-facing de type IPv4, réparti entre deux sous-réseaux publics dans deux AZ, géré par AWS Load Balancer Controller. Deux groupes de cibles distincts, un par service web de recette et de production, cibles IP des pods via VPC CNI, services ClusterIP. Le contrôleur est décrit via configuration versionnée (installation et IAM sous responsabilité de la plateforme) ; il est seul propriétaire de l'ALB et des groupes de cibles créés via Ingress. Terraform gère domaine/DNS, ACM et ressources IAM/réseau, sans double gestion de l'ALB. Créer les enregistrements DNS une fois l'adresse ALB disponible, avec procédure reproductible.
- Routage par host-header (noms exacts), règles par chemin et adresse IP si nécessaire, action par défaut de refus (404/403). L'application web seule est accessible via ALB ; aucun worker, métrique /metrics, /ready ou interface d'administration réseau exposé au public. Autoriser uniquement les routes publiques nécessaires (/, /reports, /reports/*, /api/reports, /api/reports/*, /media/*, /static/* ; vérifier les routes des versions suivantes). Les règles /agents et /agents/* nécessitent filtrage dédié et authentification ; ne pas prévoir de règle générique permettant de contourner ce filtrage. Voir D-09 (validée). En recette, accès via source IP autorisée (testeurs, pipeline et canary de recette) ; définir comment obtenir une source stable ou adapter les tests dans la conception réseau/CI, sans rendre la recette librement publique. Les données de recette restent fictives.
- Partage ALB via IngressGroup uniquement dans un périmètre de confiance commun. Seul le rôle plateforme protégé peut créer/modifier/supprimer les Ingress et ressources donnant accès au groupe, ou les règles ALB et services exposés ; les droits de déploiement applicatif test ne le permettent pas. Vérifier RBAC et permissions AWS, rôles d'accès, gestion des services et des annotations ; toute modification partagée requiert approbation. AWS avertit du risque de détournement des règles si les acteurs autorisés à modifier les Ingress ne sont pas de confiance. Si l'isolation ne peut être assurée simplement, revenir à deux ALB, éventuellement un ALB interne pour la recette, et réévaluer les coûts.
- Le TLS est terminé par l'ALB ; HTTP interne vers les pods sur port 8000, uniquement sur réseau privé et filtré. Ce n'est pas du chiffrement de bout en bout ; si exigence supplémentaire de TLS interne, revoir cette hypothèse. Groupes de sécurité : 443 public (80 redirection), pas de SSH public, trafic web vers les pods/nœuds uniquement depuis le groupe ALB, réseau et politiques de pods adaptés ; pas de NodePort ou autre service public ouvrant un contournement. Accès agents filtré à la couche HTTP et authentifié par l'application.
- Health check du groupe de cibles sur /ready, port 8000 et code 200, distinct du routage public. Sondes Kubernetes D-06, tests synthétiques D-07 et répartition de la capacité web sur deux AZ. Les contrôles ALB peuvent faire du fail-open si toutes les cibles sont déclarées malsaines ; ne pas prétendre qu'ils garantissent seuls la disponibilité. Vérifier les délais de drainage, rollout et contrôle de santé. Risque résiduel : l'ALB constitue un domaine de panne commun à la recette et à la production, notamment en cas de configuration incorrecte, suppression accidentelle, saturation ou indisponibilité du service. Un ALB logique Multi-AZ possède des nœuds gérés dans chaque AZ ; ce n'est pas un serveur physique unique. Le SLA AWS Multi-AZ de 99,99 % ne garantit pas la disponibilité de bout en bout de Signalo. Deux ALB distincts amélioreraient l'isolation mais ne fourniraient pas automatiquement un secours pour la production. Activer la protection contre la suppression, contrôler les permissions et changements, prévoir une désactivation explicite et approuvée de la protection pour la destruction pédagogique, répartir les réplicas web de production et réserver une capacité suffisante en cas de perte d'une AZ. Tester la perte de cibles et surveiller depuis l'extérieur du cluster. Le choix mutualisé est validé sous ces conditions.
- Comparaison : deux ALB publics isolent mieux la configuration et les impacts, mais coûtent au minimum un forfait horaire et deux IPv4 supplémentaires ; un ALB partagé réduit les coûts et évite un deuxième déploiement de réseau d'entrée. Certificat public externe (p. ex. Let's Encrypt) importé possible, sans frais de certificat selon émetteur, mais nécessite gestion de clé et renouvellement/re-import ou automatisation supplémentaire. ACM intégré simplifie la maintenance.
- Preuves : validation DNS et renouvellement, certificat valide avec deux SAN, redirection et protocole HTTPS, test de routage par domaine, test refus host inconnu, test recette/prod et contrôle des accès réseau directs, preuves de séparation RBAC, accès /metrics refusé de l'extérieur, health checks et disponibilité, validation des règles /agents et tests EKS/ALB en charge. Aucun déploiement, DNS ou achat effectué à ce stade.


## D-09 — Configuration retenue, conditions et limites

- Réutiliser l’ALB partagé D-08, IPv4, sans AWS WAF ni modification du code applicatif : le filtrage IP est au niveau de l’ALB et l’authentification au niveau de Signalo. Un groupe de sécurité ne distingue pas les chemins HTTP et bloquerait aussi les habitants s’il était limité aux IP des mairies.
- Sur le listener HTTPS, règles par nom d’hôte exact de production, dans l’ordre : (1) chemins /agents et /agents/* ET IP source 203.0.113.0/24 : transmission au groupe de cibles web de production ; (2) mêmes chemins sans condition IP : réponse fixe 403 ; (3) chemins publics explicitement autorisés (/, /reports, /reports/*, /api/reports, /api/reports/*, /media/*, /static/*) : transmission au groupe de cibles web de production ; action par défaut 404. Pas de règle générique de transmission, d’accès public direct aux pods, de port d’administration ou de route /metrics. HTTP redirigé vers HTTPS selon D-08.
- AWS Load Balancer Controller : conditions source-ip et actions fixed-response, ordre explicite des Ingress (group.order si nécessaire), configuration modifiable uniquement par l’administration habilitée. Ne pas dupliquer la gestion des règles dans Terraform. Vérifier les règles réellement réconciliées et leurs priorités, la normalisation des chemins et l’absence de contournement par des variantes encodées ou des séparateurs répétés.
- La condition source-ip utilise l’IP source de la connexion reçue par l’ALB, pas une valeur X-Forwarded-For fournie par le client. Si un proxy ou CDN est ajouté devant l’ALB, réexaminer cette décision. Maintenir les restrictions réseau et l’isolation des groupes de cibles test/prod de D-08.
- Signalo 1.0.0, signalo/web.py : GET /agents et POST /agents/reports/<int:report_id>/status contrôlent HTTP Basic Authentication (utilisateur agent et secret AGENT_PASSWORD, comparaison hmac.compare_digest). Une IP permise ne dispense pas de s’authentifier (401 si authentification absente ou invalide). Identifiants distincts par environnement, secrets hors Git, captures et URL ; TLS client-ALB (le trafic privé ALB-pods reste HTTP selon D-08). Le journal de modification du statut ne permet pas l’attribution individuelle : compte partagé, pas de gestion nominative ; solliciter Studio Ardoise si cette dernière devient exigée. Vérifier de nouveau les routes et l’authentification des versions ultérieures.
- Limite de démonstration : 203.0.113.0/24 est TEST-NET-3, réservé aux exemples documentaires (RFC 5737), non utilisable comme réseau client public réel. Maintenir exactement ce CIDR dans la configuration de production demandée. L’accès réel des mairies requiert leurs véritables CIDR publics validés ; ne pas prétendre avoir testé l’accès depuis la plage documentaire.
- Démonstration en recette avec données fictives et configuration versionnée distincte : autoriser deux sources de test réelles pour le site de recette (par exemple deux connexions Internet approuvées), mais une seule IP publique /32 dans l’autorisation spécifique agents. Tester les routes publiques depuis les deux sources, 403 sur les routes agents depuis la source non autorisée même avec les bons identifiants, 401 depuis la source autorisée sans authentification ou avec mot de passe erroné, 200 pour GET /agents avec les bons identifiants, et POST de changement de statut autorisé (redirection puis vérification du changement). Vérifier que les POST refusés ne modifient aucune donnée, et qu’un faux X-Forwarded-For, un hôte inconnu ou une variante de chemin ne contournent pas les règles. Tester uniquement son infrastructure autorisée. Les contrôles de recette conservés dans D-08 ne doivent pas empêcher de tester le refus spécifique agents.
- Preuves : règles réelles de production avec le CIDR du scénario, configuration de recette séparée, matrice des résultats et captures anonymisées ; vérifier les refus en production, sans modification ponctuelle de ses règles ni données réelles. Toute démonstration positive réelle en production nécessiterait un CIDR réel approuvé et une procédure de changement/restauration autorisée. Aucun test de fonctionnement n’a encore été réalisé.
- Alternative AWS WAF : utile pour des politiques de sécurité web plus complètes, mais frais et configuration additionnels, non nécessaires au seul filtrage IP demandé. Filtrage applicatif : changement de code et gestion délicate des proxys de confiance. Risque résiduel : modification de règles, panne commune de l’ALB, IP autorisée partagée ou compromise, indisponibilité des accès en cas de changement d’IP publique ; protéger, auditer et versionner la configuration.


## D-10 — Configuration retenue, conditions et limites

- EKS Pod Identity sur les nœuds EC2 Linux des groupes gérés ; installer l’add-on EKS Pod Identity Agent une fois par cluster (DaemonSet par nœud), version compatible à figer. Pas de fournisseur OIDC IAM spécifique à l’application, pas de clés AWS statiques, pas de service tiers ni de modification du code. IRSA est une alternative valable si un composant ne supporte pas Pod Identity ; ne pas cumuler les deux mécanismes pour un même workload.
- Analyse statique de Signalo 1.0.0 : requirements.txt déclare boto3~=1.39, supérieur au minimum 1.34.41 documenté par AWS ; storage.py appelle boto3.client sans identifiants explicites, donc utilise sa chaîne de résolution standard. Vérifier la version réellement installée et les versions suivantes. Aucune variable AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY statique ni montage de ~/.aws dans les pods. EKS fournit et renouvelle des identifiants temporaires par l’agent. Les secrets PostgreSQL, Redis et AGENT_PASSWORD restent nécessaires ; voir D-11.
- Deux ServiceAccounts (signalo-web et signalo-worker) dans chacun des namespaces test et prod, soit quatre associations et quatre rôles IAM (noms indicatifs signalo-test-web, signalo-test-worker, signalo-prod-web, signalo-prod-worker). Un seul modèle Terraform paramétré évite les duplications. Spécifier serviceAccountName dans chaque Deployment. Aucun rôle S3 pour le Job de migration ni pour le ServiceAccount default.
- Permissions sur les seuls ARN du bucket D-04 associé à l’environnement :
  - web : s3:PutObject sur photos/* ; s3:GetObject sur photos/* et thumbnails/* ; s3:ListBucket sur le bucket lui-même pour HeadBucket (sonde de disponibilité). Cette dernière permission permet également de lister les clés de ce bucket ; elle ne permet pas de lire d’autres buckets.
  - worker : s3:GetObject sur photos/* ; s3:PutObject sur thumbnails/* ; aucun ListBucket nécessaire dans le code initial, à réexaminer si une sonde le requiert. Vérifier en recette la génération des miniatures et les sondes.
  - Aucun DeleteObject, s3:* ou accès au bucket d’état Terraform, au stockage des artefacts de supervision ou au bucket de l’autre environnement. L’expiration reste gérée par S3 Lifecycle. SSE-S3 choisi en D-04 : pas de droit KMS applicatif requis.
- Trust policy des rôles : principal pods.eks.amazonaws.com, actions sts:AssumeRole et sts:TagSession ; restreindre cluster (ARN), namespace et ServiceAccount à leurs tags de requête attendus, conserver les tags de session. Seule l’identité d’administration autorisée crée/modifie les associations et dispose d’iam:PassRole limité. RBAC par namespace ; la recette ne peut pas créer de pods en prod ni modifier les rôles ou associations. Protéger les pods à privilèges et les workloads système ; Pod Identity seul ne constitue pas une frontière de sécurité matérielle.
- Rôle IAM EC2 minimal (fonctionnement nœud et eks-auth:AssumeRoleForPodIdentity), sans accès aux photos applicatives. Exiger IMDSv2, hop limit 1, vérifier le refus d’accès IMDS depuis les pods applicatifs ; interdire hostNetwork/hostPID et conteneurs privilégiés pour ceux-ci. Les NetworkPolicies ne doivent pas bloquer l’accès à l’agent local (169.254.170.23:80), au DNS et à S3. Tester les règles en conditions réelles ; agent et workloads système soumis à exceptions strictes.
- L’agent doit joindre l’API EKS Auth. Prévoir un endpoint interface com.amazonaws.eu-west-3.eks-auth dans deux AZ, DNS privé et HTTPS 443 depuis les nœuds, pour renouveler les identifiants indépendamment d’un chemin de sortie Internet. Ajouter le coût à D-10 et ne pas le recompter au réseau. Dans une architecture avec sortie NAT, réévaluer la nécessité de l’endpoint lors de la décision réseau (la documentation EKS Agent recommande l’endpoint pour les nœuds privés, la documentation des clusters privés l’exige sans sortie Internet). L’endpoint gateway S3 de D-04 reste gratuit ; distinct de l’endpoint interface. Les autres endpoints et le NAT seront étudiés séparément.
- Rôles d’infrastructure séparés : AWS Load Balancer Controller, collecte CloudWatch, CI/CD et opérations Terraform ne réutilisent pas les rôles applicatifs ; sélectionner Pod Identity pour les add-ons compatibles et vérifier leurs prérequis. Les permissions Kubernetes (RBAC) sont distinctes des permissions AWS (IAM). Les actions d’administration et les créations d’associations doivent être traçables via CloudTrail et logs d’audit EKS ; les opérations sur les objets S3 ne sont pas incluses dans les événements de gestion CloudTrail et nécessitent une sélection d’événements de données payants si requis, à chiffrer séparément.
- Preuves : inventaire serviceAccounts/associations/roles, inspection de la chaîne de résolution sans afficher les jetons, contrôle IAM des politiques, test fonctionnel de dépôt photo et génération de miniature avec données fictives, refus de lecture/écriture croisée vers l’autre bucket et état Terraform, refus de suppression, contrôle des droits du Job et de l’identité par défaut, redémarrage des pods et vérification du renouvellement des identifiants. Utiliser uniquement des clés d’objet sentinelles sans données réelles pour les tests négatifs, ne jamais afficher les identifiants. Les opérations réelles en prod sont limitées aux personnes habilitées. Aucun test d’exécution réalisé à ce stade.


## D-11 — Configuration retenue, conditions et limites

- AWS Secrets Manager en eu-west-3, chiffrement par clé gérée AWS aws/secretsmanager, sans réplication hors région. Source de vérité des secrets ; quatre secrets applicatifs par environnement (identifiants de connexion PostgreSQL de fonctionnement, identifiants PostgreSQL de migration, jeton AUTH Redis, mot de passe agents), plus un secret maître RDS géré par RDS par environnement : dix secrets au total. Noms indicatifs /signalo/test/db-app, /signalo/test/db-migrate, /signalo/test/redis, /signalo/test/agent-password et équivalents prod. Métadonnées et noms non sensibles versionnés ; les valeurs ne le sont pas. Éviter la suppression involontaire des secrets applicatifs et prévoir leur délai de récupération.
- RDS crée et gère le mot de passe maître (manage_master_user_password=true) avec rotation native, sept jours par défaut. Ne jamais injecter le compte maître dans les workloads ; administration/bootstrap depuis un accès privé habilité, créer rôles et privilèges SQL distincts (fonctionnement DML, migration DDL sur le schéma, aucun superutilisateur) et définir des identifiants forts indépendants en test et prod. Le propriétaire du schéma et les privilèges sur les objets créés par migration doivent être testés. Ne pas confondre rotation du maître avec celle des comptes applicatifs. PostgreSQL TLS avec sslmode=verify-full, CA RDS publique et chaîne valide ; Redis rediss avec validation du certificat.
- Redis OSS D-03 : jeton aléatoire compatible avec les contraintes AUTH ElastiCache, distinct par environnement ; créé avant l’infrastructure et conservé dans Secrets Manager. Utiliser Terraform >= 1.11 et provider AWS compatible auth_token_wo/auth_token_wo_version, variable ephemeral sensitive ou ressource ephemeral de lecture du secret compatible, jamais data source conventionnelle contenant la valeur, ni random_password persistant. Vérifier que plans, états, logs et artefacts ne contiennent pas le jeton ; ne jamais afficher ces artefacts. Utiliser un numéro de version non sensible pour piloter la rotation et fournir la même valeur à plan/apply si nécessaire. Authentification obligatoire dès la mise en service (SET, TLS requis), test de refus sans jeton. Pour la rotation, deux étapes ROTATE (ancien et nouveau jeton) puis SET après validation des clients ; documenter le changement versionné et vérifier le refus de l’ancien, y compris les connexions réétablies. Pas de secret dans les arguments de shell, l’historique, Git, ni les fichiers tfvars persistants.
- Signalo 1.0.0, config.py : DATABASE_URL, REDIS_URL et AGENT_PASSWORD issus de l’environnement. Une procédure administrative versionnée, exécutée depuis un contexte autorisé (MFA/identité temporaire, accès EKS contrôlé), lit seulement les secrets de son environnement via l’API AWS, compose en mémoire les URI avec encodage URL correct des identifiants et renseigne les Secrets Kubernetes via l’API, sans journaux des valeurs, fichiers temporaires persistants, ni arguments contenant les secrets. Utiliser mise à jour API/Server-Side Apply sans annotation last-applied-configuration, éviter debug/traces shell et sorties des corps de requêtes. Les manifestes Git contiennent seulement les références secretKeyRef (nom et clé), pas de ressources Secret avec data/stringData réels, même base64 ; ConfigMap pour configuration non sensible. Aucun CSI Driver, External Secrets Operator, Vault ou modification applicative.
- Répartition dans chaque namespace : secret db-app (DATABASE_URL pour web/worker), db-migrate (DATABASE_URL distinct pour Job), redis (REDIS_URL pour web/worker), agent-password (AGENT_PASSWORD pour web uniquement). Le worker et le Job n’utilisent pas le mot de passe agents dans Signalo 1.0.0 ; attention : la commande globale check-config exige néanmoins AGENT_PASSWORD. Utiliser cette commande pour le web, et des contrôles propres au worker/Job, sans élargir inutilement les droits. Les rôles S3 D-10 n’obtiennent pas GetSecretValue ; la synchronisation administrative est le seul flux de lecture des secrets applicatifs en AWS. Les pods consomment les références lors de leur démarrage.
- EKS >= 1.28 : chiffrement d’enveloppe par défaut des données API avec clé AWS ; aucun CMK supplémentaire imposé. Base64 ne constitue pas un chiffrement. Restreindre les droits IAM/RBAC et l’accès à l’API, séparer identités de synchronisation recette/prod ; empêcher les comptes non autorisés de lire les Secrets, créer ou modifier des pods de prod, exec/ephemeral containers, ou modifier le pipeline de prod. Un droit de déploiement dans un namespace permet indirectement d’utiliser ses Secrets ; donc approbation humaine, protection des branches et identité prod réservée à l’étape approuvée. Le pipeline d’une livraison normale ne récupère pas les valeurs ; vérification d’existence sans afficher les données par procédure autorisée. Audit CloudTrail GetSecretValue/PutSecretValue et EKS audit (vérifier absence de corps Secret et de mots de passe dans logs), captures expurgées et scan Git.
- Synchronisation au bootstrap, après restauration et lors de changements de secrets ; pas de synchronisation périodique ni de rotation automatique des comptes applicatifs dans cette version. Après changement, effectuer un rollout contrôlé des Deployments concernés (une variable d’environnement ne s’actualise pas à chaud), et recréer le Job si nécessaire. Documenter une rotation planifiée (hypothèse initiale 90 jours, rotation immédiate en cas de suspicion), test d’abord en recette, puis fenêtre approuvée de prod, vérification des nouveaux accès, révocation des anciens et procédure de retour arrière coordonnée avec le système cible (ne jamais restaurer seulement la valeur Kubernetes si le système a changé). PostgreSQL : changement de mot de passe et redémarrage coordonnés, ou comptes alternés si besoin de continuité ; mesurer l’impact sur disponibilité et respecter les objectifs. Mot de passe agents : informer les personnes habilitées via canal sécurisé, bascule contrôlée.
- Procédure de restauration : retrouver les secrets par environnement, recréer les Secrets Kubernetes et les rôles/connexions associés, vérifier les endpoints après restauration RDS, sans recopier les données réelles en recette. Préserver la source de vérité lors d’une destruction du cluster, sauf destruction finale explicitement approuvée. Les secrets ne sont pas sauvegardés dans Git, état Terraform ou rapports de preuves.
- Tests : accès Secrets Manager autorisé et refus inter-environnement, refus RBAC, absence de clés AWS permanentes, démarrage du Job/web/worker avec seules variables nécessaires, tests de parcours et refus sans authentification Redis, rotation en recette avec nouveau mot de passe, ancien refusé, redémarrage des pods, reconstruction des Secrets, journaux d’audit sans valeurs, scan historique Git et fichiers IaC. Limites : deux copies des secrets (AWS et Kubernetes), étape administrative et besoin de redémarrage lors d’une rotation ; si une rotation automatique devient exigée, réévaluer ESO/CSI et le déclenchement de rollouts. À ce stade analyse statique uniquement, aucun déploiement ni création de secret effectué.


## D-12 — Configuration retenue, conditions et limites

- Un VPC IPv4 dédié en région Paris, CIDR indicatif 10.20.0.0/16, à vérifier contre les réseaux existants ; deux AZ distinctes, sélectionnées par identifiants stables dans Terraform. Huit sous-réseaux (deux publics, deux applicatifs privés, deux données isolés test et deux données isolés prod). DNS VPC activé (enable_dns_support, enable_dns_hostnames), aucune IP publique automatique pour les nœuds, pods, bases et outils d'administration. Plan indicatif :

| Fonction | AZ A | AZ B | Routage hors VPC |
| --- | --- | --- | --- |
| Public (ALB, NAT) | 10.20.0.0/24 | 10.20.1.0/24 | Internet Gateway |
| Privé applicatif (EKS, accès administratif et CI) | 10.20.16.0/20 | 10.20.32.0/20 | NAT de la même AZ, endpoint S3 |
| Données test | 10.20.64.0/24 | 10.20.65.0/24 | Aucune route Internet par défaut |
| Données prod | 10.20.66.0/24 | 10.20.67.0/24 | Aucune route Internet par défaut |

- Les sous-réseaux applicatifs laissent de la capacité pour les ENI et IP des pods VPC CNI, les mises à niveau et les interfaces de services ; vérifier la capacité et l'absence de conflit avec le CIDR des Services Kubernetes (par exemple 172.20.0.0/16 si libre, choix définitif à confirmer). Tags de découverte ALB corrects sur les sous-réseaux publics ; groupes de sous-réseaux RDS et ElastiCache distincts par environnement, chacun couvrant les deux AZ même si recette Single-AZ. Aucun RDS public. Les routes locales VPC ne sont pas une barrière d'isolation : appliquer SG et NetworkPolicies.
- Internet Gateway attachée au VPC : route publique 0.0.0.0/0 vers IGW, ALB D-08 (80 redirection et 443), deux passerelles NAT publiques zonales, une EIP réservée par AZ, et table privée applicative de chaque AZ vers son NAT local. Un NAT n'accepte pas de nouvelles connexions entrantes d'Internet. RDS et Redis restent dans des sous-réseaux isolés, routes locales seulement. Pas de NAT instance, de bastion SSH, de VPN ou de Transit Gateway à maintenir. Retenir deux NAT zonaux classiques pour simplicité, IP stables et indépendance AZ ; le NAT régional est une alternative avec gestion simplifiée mais coût par AZ également, à considérer lors d'une évolution. Un NAT zonal unique serait moins cher mais sa panne/AZ indisponible ferait perdre la sortie des deux AZ.
- Conserver les endpoints déjà décidés : gateway S3 région Paris (D-04) associé aux deux tables privées applicatives, sans frais horaires ; interface EKS Auth dans les deux AZ (D-10), DNS privé et SG HTTPS 443 depuis les nœuds. Ne pas les recompter. L'endpoint EKS Auth reste retenu pour la connectivité privée de l'agent, même si les NAT rendent les autres API régionales accessibles. ECR API et registry, CloudWatch, STS, EC2/ELB API, Secrets Manager pour administration et dépôts CI par sortie NAT HTTPS lorsque nécessaire ; ECR télécharge ses layers S3 via la route gateway (vérifier politique endpoint). Pas de multiples endpoints interface supplémentaires initialement. Une architecture sans NAT exigerait un inventaire exhaustif d'endpoints (ECR api/dkr, EC2, ELB, STS selon composants, CloudWatch Logs/metrics, etc.) ainsi qu'une solution pour les outils ou services externes ; à évaluer si la politique de sortie se durcit.
- API Kubernetes EKS : endpoint privé activé, endpoint public désactivé ; distinguer l'API AWS EKS régionale de l'API Kubernetes du cluster. Accès humain par AWS CloudShell en environnement VPC Paris, sous-réseau applicatif privé et SG d'administration dédié (aucun inbound, autorisations ponctuelles 443 API cluster et 5432 vers la base de l'environnement autorisé pour le bootstrap/restauration). MFA, identité temporaire, accès EKS et RBAC limités, permissions CloudShell/ENI bornées aux subnets et SG prévus ; session VPC éphémère, outils et scripts reproductibles, pas de secrets persistés. Pas d'instance d'administration permanente. Tester les accès privés avant désactivation de l'accès public si une étape bootstrap l'exige ; configuration finale privée seulement. CI/CD : exécuter les étapes kubectl, migrations, tests depuis un exécuteur pouvant joindre le VPC (p. ex. CodeBuild VPC, à décider dans la décision CI/CD dédiée) ; aucun runner SaaS externe ne doit pouvoir joindre directement l'API privée. Les actions Terraform AWS API peuvent s'exécuter hors VPC avec identité autorisée, celles qui utilisent l'API Kubernetes doivent joindre le VPC.
- Recette D-08/D-09 : sources publiques des testeurs approuvées, plus les deux EIP NAT pour le pipeline et le canary de recette depuis le VPC. Canary recette attaché aux subnets privés et SG dédié, sortie NAT HTTPS vers le hostname public recette ; tester le chemin réel et la source vue par l'ALB, coûts Lambda/CloudWatch D-07 non recomptés. Canary prod reste externe au cluster et non dépendant du VPC. Accès agents recette soumis à une liste d'IP spécifique plus stricte pour les scénarios positifs/négatifs D-09 ; les EIP NAT ne donnent pas accès agents en production. Les EIP NAT sont partagées par les workloads autorisés à sortir, elles ne sont pas une identité utilisateur. Production conserve 203.0.113.0/24.
- SG distincts par rôle : ALB public 80/443 IPv4, cibles web port 8000 depuis SG ALB uniquement ; SG nœuds/pods standard VPC CNI avec flux de contrôle EKS et échanges nécessaires limités conformément à la documentation, aucun SSH ni accès admin public ; SG RDS test/prod 5432 et Redis test/prod 6379 depuis les sources applicatives autorisées (SG nœuds partagé pour les pods, SG administration séparé seulement si besoin validé). La séparation des SG de données ne suffit pas à isoler les namespaces si le SG nœuds est commun : appliquer les NetworkPolicies ci-dessous et les identités distinctes. SG des endpoints avec 443 depuis sources nécessaires. Préférer NACL standard et SG stateful à des NACL personnalisées complexes, sans prétendre qu'un NAT filtre les sorties par application.
- Activer l'application native des NetworkPolicies du VPC CNI sur nœuds Linux EC2, version compatible figée ; mode strict (refus initial) si les politiques des composants système, dont CoreDNS, ont été préparées et validées. Refus par défaut ingress/egress dans test/prod ; flux autorisés explicitement via labels/namespace et CIDR : DNS CoreDNS UDP/TCP 53, ALB depuis CIDR subnets publics sur web 8000 (SG ALB en complément), monitoring depuis collecteurs autorisés sur web 8000 et worker 9101, accès PostgreSQL 5432/Redis 6379 uniquement aux CIDR données de son environnement et aux workloads concernés (Job DB seulement), agent Pod Identity local 169.254.170.23:80 pour web/worker, HTTPS vers les plages S3 de la région à maintenir en cohérence avec la prefix list régionale (génération versionnée/automatisée des CIDR). Pas d'accès inter-namespace applicatif ni sortie Internet générique des pods. Les outils et workloads système ont des règles dédiées ; les flux vers le DNS, le contrôle, la collecte et l'agent doivent être testés. Restreindre les droits de modification des NetworkPolicies, des labels et des workloads, interdire hostNetwork/privileged aux pods applicatifs ; vérifier IMDS inaccessible D-10. Si isolation insuffisante malgré ces contrôles, envisager SG for Pods ou groupes de nœuds dédiés sans changer de cluster. Limite : nœuds, CNI et contrôle partagés, isolation logique et non physique.
- Preuves : diagramme et tables de routage, inventaire IP publiques et SG, API publique EKS désactivée, test kubectl depuis CloudShell VPC et refus externe, test CI et canary, résolution DNS et tirage ECR, uploads S3 sans NAT, test refus réseau test→données prod et inverse dans des jobs/pods de test contrôlés, refus des accès Internet directs aux ports 8000, 5432, 6379 et 22, test de perte d'une AZ et maintien de sortie dans l'autre, disponibilité et basculement RDS/Redis. Vérifier les logs d'audit EKS/CloudTrail, métriques NAT et coûts ; VPC Flow Logs ciblés si besoin de diagnostic/audit réseau, chiffrer avant activation et limiter la rétention. Aucun test ou provisionnement réalisé. Dimensionnement des nœuds, CI, journalisation et budget global restent à confirmer.


## D-13 — Configuration retenue, conditions et limites

- Charge nominale du cahier : 1 500 signalements/mois, 900/48 h en pic (18,75/h en moyenne sur cette fenêtre, pas un maximum instantané), 60 % avec photo moyenne 2,5 Mo, 35 agents. Un volume mensuel ne suffit pas à déduire la concurrence ni les besoins CPU/RAM. Dimensionnement initial à confirmer par mesures et tests, notamment uploads et génération des miniatures, 35 sessions agents simultanées comme hypothèse prudente, et trafic habitants concurrent. Respecter P95 < 1 s et disponibilité >= 99,5 %, sans prétendre les démontrer par le dimensionnement seul.
- Un EKS Managed Node Group commun stateless, dans les deux subnets applicatifs D-12, m6i.large (2 vCPU/8 Gio RAM, architecture x86-64, capacité On-Demand Linux non burstable), minimum 2, désiré 2, maximum 3 en fonctionnement normal. Vérifier qu'au moins un nœud Ready est présent dans chaque AZ ; l'Auto Scaling Group tente l'équilibrage mais une indisponibilité de capacité peut empêcher la répartition attendue. Un groupe multi-AZ suffit en l'absence de StatefulSet/volumes zonaux applicatifs (données D-02 à D-04 externalisées). Pas de Spot pour la capacité de base, pas de GPU ni réservation longue durée. ARM pourrait réduire le prix mais nécessite validation des images et dépendances ARM et de la chaîne de build ; x86-64 est retenu pour simplicité. T3 peut convenir à une charge intermittente mais introduit les crédits CPU et le risque de frais supplémentaires ou de limitation sous charge soutenue.
- AMI EKS optimisée Amazon Linux 2023 x86-64, version maintenue et compatible, sans AMI personnalisée. Terraform : launch template avec 30 Gio gp3 chiffrés par clé gérée EBS, suppression avec instance, IMDSv2/hop limit 1 selon D-10, pas de clé SSH ni IP publique. Le disque ne porte aucune donnée métier ; dimensionner selon images, logs temporaires, kubelet et marge de stockage éphémère. EKS Managed Node Groups n'ajoute pas de forfait au prix des instances. Activer node auto repair si compatible, tester remplacement et alerte ; mises à jour AMI/cluster planifiées, version contrôlée, maxUnavailable=1, marge pour nœuds temporaires (les mises à jour EKS peuvent dépasser le maximum ordinaire).
- Réplicas initiaux : prod 2 web et 2 worker, test 1 web et 1 worker. Un Job de migration ponctuel par livraison/environnement, sérialisé par pipeline. Garder la recommandation Studio Ardoise : un processus Gunicorn et 4 threads par pod web ; augmenter les copies plutôt que le nombre de Gunicorn workers pour préserver les métriques par processus. En prod, topologySpreadConstraints avec preference ScheduleAnyway par zone et par hostname, maxSkew=1, et contrôler la répartition réelle, sans imposer une contrainte bloquant les remplacements en cas de perte d'une AZ. PDB minAvailable=1 pour chacun des Deployments prod (évictions volontaires seulement ; ne garantit pas les pannes ni certains scale-in ASG). Rollout web maxUnavailable=0/maxSurge=1 et sondes startup si nécessaire, liveness /health/readiness /ready D-06/D-08 ; worker redémarré si processus arrêté, métriques 9101 et surveillance du traitement/queue, test de l'arrêt SIGTERM et délai de terminaison. Le BRPOP de la version initiale ne garantit pas la reprise d'un job déjà retiré de file après crash : limite D-03 à démontrer et signaler.
- Requests et limits initiaux identiques par type de pod en test et prod, hypothèses non mesurées :

| Pod | CPU request | RAM request | CPU limit | RAM limit |
| --- | ---: | ---: | ---: | ---: |
| web | 200m | 384 Mi | 500m | 768 Mi |
| worker | 150m | 512 Mi | 500m | 1 Gi |
| migrate | 100m | 256 Mi | 500m | 512 Mi |

- Avec 3 web + 3 worker : 1 050m CPU et 2 688 Mi RAM de requests applicatives au total ; prod seule 700m et 1 792 Mi ; un Job ajoute 100m/256 Mi. Prévoir à titre d'hypothèse 600m CPU et 1,5 Gio RAM par nœud pour les pods système/add-ons (VPC CNI, CoreDNS, kube-proxy, ALB Controller, Pod Identity, agents CloudWatch/OTel/Fluent Bit) et mesurer les requests réelles, en distinguant ressources réservées kubelet/OS déjà exclues de Node Allocatable. Sur un seul nœud, demandes applicatives de service 1 050m + marge système 600m = 1 650m et environ 4,125 Gio RAM ; la capacité brute 2 vCPU/8 Gio n'est pas entièrement allouable et ce calcul ne garantit pas l'exécution ni la latence. La production doit être priorisée, tester toutes les demandes et limites, ressources réelles, pics CPU, OOM, capacité de connections RDS, pods Pending et coût. Pendant une panne, reporter migrations et tests de charge ; si capacité insuffisante, augmenter/dimensionner avant mise en production et revoir budget.
- Isolation ressources : ResourceQuota et LimitRange par namespace, par exemple test requests.cpu <= 700m, requests.memory <= 2 Gio, limits.cpu <= 2, limits.memory <= 4 Gio, pods <= 8 ; prod requests.cpu <= 2, requests.memory <= 5 Gio, limits.cpu <= 5, limits.memory <= 10 Gio, pods <= 12 ; vérifier compatibilité avec rollouts et migrations et adapter en recette. PriorityClass prod supérieure à test et interdite aux workloads test par quota ciblé/admission ; les classes système restent supérieures. La priorité peut évincer des pods test si capacité manque pour prod ; le test est moins critique, prévenir et mesurer. Quotas ne constituent pas une réservation de capacité, les limits sont des plafonds et non des réservations ; ressources de chaque nœud et consommation réelle à contrôler.
- Choix de simplicité : replicas fixes initialement ; l'ASG maintient la capacité désirée et remplace les nœuds selon ses contrôles, mais ne dimensionne pas automatiquement les nodes à partir de la charge des pods. Pas d'HPA, de Cluster Autoscaler ni de Karpenter à l'installation de base, car aucun seuil d'autoscaling explicite n'est imposé et charge attendue faible ; alarmes CloudWatch CPU/mémoire, file, P95, pods Pending/indisponibles (hypothèses de seuils à ajuster en D-07) déclenchent un runbook : augmenter desired_size via Terraform de 2 à 3 après validation et, si nécessaire, augmenter replicas avec manifeste versionné. Si tests montrent besoin de scaling automatique, évaluer HPA avec Metrics Server et Cluster Autoscaler (ou alternative), plafonds et coût mesurés avant activation. La disponibilité dépend de la capacité déjà présente, pas de l'intervention manuelle en cas d'incident : démontrer une perte de nœud/AZ sans intervention préalable ; conserver une réserve et réviser avant mise en production si non satisfaite. Ne pas décrire min/max comme une garantie de coût ni une autoscaling par charge. Protéger les modifications du groupe et suivre coûts/temps de capacité de secours.
- Preuves : inventaire nœuds/AMI/version/AZ, allocatable et requests/limites, placement des pods, ressources quotas et priorités, PDB et stratégie rollout, suppression d'un pod et d'un nœud en recette contrôlée, test perte AZ simulée avec service prod fictif, vérification basculements, remplacement et P95/erreurs depuis canary, test de charge trafic agents et habitants, dépôt photo taille moyenne et maximale, contrôle file/miniatures et ressources, démonstration montée/descente de 2 à 3 après vérification des PDB/placement. Ne pas supprimer un nœud réel de production pour la démonstration. Tester en recette représentative toute version et la reprise avant livraison. Aucun déploiement/test effectué à ce stade. Une panne commune du cluster et une perte simultanée des AZ restent des risques.


## D-14 — Configuration retenue, conditions et limites

- Besoin ET-04, ET-06, ET-07, EF-04/05, OBJ-03, ET-12/13 : un dépôt Git de plateforme, Dockerfile, image privée immuable analysée, recette avec migration et tests, approbation humaine avant production, promotion du même digest, vérification et rollback compatible. Aucune plateforme CI/CD imposée. L’API Kubernetes retenue D-12 est privée. Le dépôt ne contient aucune donnée citoyenne, secret, état Terraform, logs identifiants ni artefact de données réelles ; respecter autorisation de diffusion du code fourni, dépôt privé. GitHub reste le dépôt Git, AWS CodeConnections relie uniquement le dépôt sélectionné, en Paris, sans clé personnelle permanente dans Git. Installation GitHub App et activation de connexion par propriétaire autorisé (étape administrative initiale). Vérifier disponibilité du service et compte GitHub. Pas de publication ou provisionnement à ce stade.
- Option A retenue : un CodePipeline V2 (QUEUED), CodeBuild à la demande, 3 projets distincts build/test/prod. Source depuis branche de livraison protégée si plan le permet, événement sur commit validé, artefact source immuable par exécution. Une étape Build vérifie tests, secrets (Gitleaks ou équivalent), construit image Linux x86-64, réalise analyse de vulnérabilités locale (Trivy ou équivalent versionné, base à jour). Politique initiale à confirmer : échec sur HIGH/CRITICAL non acceptées et échec du scanner ; exceptions documentées et limitées avec approbation sécurité, pas de contournement silencieux. Enregistrer rapport, digest, commit, version, manifeste de livraison. Publier dans un ECR privé Paris, tags non réutilisables (tag version + commit, immutabilité), référencer image par digest sha256 dans tous les manifests. ECR scan basique à la publication en complément si activé ; ne pas assimiler un scan à une absence de vulnérabilité. Conserver au minimum version courante et précédente(s) validées et toutes versions encore déployées, ne supprimer ni retaguer un digest référencé ; nettoyage contrôlé d’images non utilisées. Pas de registre séparé par env : même artefact, contrôle IAM et déploiement par digest. Base image et outils approuvés/versionnés.
- CodePipeline stages Source, Build, Release ; grouper dans le même stage Release par runOrder les actions CodeBuild recette (migration D-06, rollout web/worker, sondes et tests HTTP et traitement photo), approbation manuelle IAM et CodeBuild prod (migration D-06, rollout, vérifications). Un stage verrouille une exécution à la fois ; QUEUED + stage commun évitent qu’une nouvelle livraison modifie la recette pendant que la précédente attend l’approbation. Afficher digest/commit et lien rapport de tests en approbation, notifier SNS, rejet ou absence d’approbation (expiration native 7 j) bloque ce déploiement. Aucun ajout de droit prod dans GitHub. Ne pas relancer uniquement l’action prod après une nouvelle exécution en recette : revalider digest, rapport, état testé et approbation, rejouer stage complet quand nécessaire. Interdire exécutions concurrentes externes, manipulations manuelles de manifests hors procédure d’incident. Contrôler absence d’approbation, rejet, échec de tests/migration/scan et reprise. IAM approbateur dédié, distinct du rôle d’exécution, humain nominatif et MFA D-16 ; en démonstration utiliser une seconde personne habilitée si disponible, sinon indiquer la limite de séparation réelle. Ne pas prétendre avoir exécuté les tests.
- Projet build CodeBuild Linux x86-64 medium à la demande (Docker privilégié uniquement pour build, isolé des données et sans accès EKS/prod, hors VPC si pas nécessaire), test/prod small dans subnets privés D-12 avec SG dédié pour HTTPS API EKS, DNS et NAT pour services/outils autorisés, accès ECR et S3 avec IAM temporaire. Pas d’instance runner persistante, pas d’ouverture API EKS publique, pas de nouveaux NAT. Rôles séparés : build ECR push et artefacts sans droits de déploiement, recette uniquement RBAC namespace test, prod uniquement namespace prod. Les rôles de déploiement ne sont utilisables que via le pipeline approuvé, pas de StartBuild/override buildspec/PassRole/UpdatePipeline accordés aux développeurs ; protéger scripts de déploiement, pipeline, IAM, entrées EKS et politiques réseau par IaC et rôle sécurité (D-05/16). La configuration de déploiement doit être contrôlée et revue, buildspec de prod défini par administrateur dans projet IaC (pas de commandes arbitraires venant de l’artefact source), application des manifests autorisés avec validation allowlist des types/namespaces/images et contrôles de pod (permissions de création de Job/Deployment restent puissantes). Pas de secrets imprimés ni dans artefacts ; injection des Kubernetes Secrets D-11, seul test peut accéder au secret d’agent de recette si nécessaire pour tests. Procédure de rotation à part. Pas de Terraform apply automatique applicatif.
- Tests : syntaxes Docker et manifests, tests projet, scan secrets/images, recette : migrations, /health et /ready internes (pas de publication externe des endpoints privés), formulaire, consultation, upload photo fictive et miniature/worker, parcours agents depuis source autorisée ou test contrôlé adapté D-09 (EIP NAT recette explicitement approuvée si nécessaire, aucun changement des règles prod). Contrôle du service continu et compatibilité schéma ancienne/nouvelle version ; n’autoriser prod qu’après preuve de réussite. En production smoke tests publics non destructifs, contrôle /ready et rollout interne, métriques/alertes. Aucun signalement réel créé automatiquement. Retour arrière documenté vers digest stable précédent (manifests/digest connus, rollout vérifié, chronométrer cible 15 min hors restauration majeure), pas rollback SQL automatique. En cas de migration incompatible ou irréversible, arrêter promotion et convenir de stratégie Studio Ardoise ; D-06 et D-15. Rollback autorisé selon procédure d’incident et tracé, pas nouvelle livraison non approuvée. Archiver preuves sanitizées dans evidence/, journaux et artefacts privés Paris, rétention technique initiale 30 j, conserver preuves utiles anonymisées sans secrets. Lien avec audit D-16 : identité de l’approbateur, exécution, digest, commit, dates, logs CodeBuild et Kubernetes. Bucket artefacts S3 dédié privé Paris (chiffrement serveur et politique de rétention), pas d’artefacts contenant de données réelles dans GitHub.
- Option B : GitHub Actions pour tests/build/scan et push ECR (OIDC avec trust repository/branche exacts, pas de clés statiques, aucun accès EKS), puis CodePipeline/CodeBuild pour recette, approbation IAM, prod. Faisable, et CI externalisée peut coûter moins ; exige transfert fiable du commit/digest/manifests et preuve de scan, déclenchement une fois image publiée, contrôle identité et erreurs entre deux plateformes, deux logs de pipeline. Pas de CD GitHub direct, ni reconstruction après test. Ce compromis peut être choisi si priorité explicite à GitHub Actions, mais plus de configuration pour équipe débutante.
- Option C : workflows GitHub Actions avec runner CodeBuild éphémère dans VPC (webhook et labels de job). Rejoint EKS privé, évite runner permanent. Séparer projets/rôles et empêcher workflow/PR non autorisé de déclencher runner prod. GitHub required reviewers natif non fourni pour dépôt privé sur Free/Pro/Team ; GitHub Enterprise permet protection, coût licences si non souscrit. Sans ce plan, autre modèle possible avec GitHub Team et PR approuvée sur branche de promotion protégée + digest du test, politique stricte des droits de merge, vérification du digest et impossibilité de déclencher prod depuis autres branches ; nécessite conception/test supplémentaire. Une simple exécution manuelle workflow_dispatch par développeur n’est pas une approbation indépendante. Un gate CodePipeline ramène à option hybride. Ne pas rendre dépôt public simplement pour utiliser approbation gratuite. Pas de VPN, runner EC2 permanent ni exposition API EKS pour résoudre accès.
- GitHub privé dans A ne nécessite pas abonnement Enterprise pour l’approbation prod AWS. Pour équipe réelle, prévoir protections de branche/revue de code (GitHub Team si nécessaire pour dépôt privé) ; hypothèse 3 sièges à 4 USD/personne/mois = 11,11 € additionnels, hors coûts AWS, si non souscrits ; nombre réel de contributeurs et licence à confirmer. Si plan Free en démonstration, limiter écriture au mainteneur identifié, protéger pipeline et prod via IAM, documenter absence de protection native branche privée. Aucun abonnement payant engagé. Choix A validé le 06/12/2026, coûts et disponibilité des services à confirmer.

- Adaptation pédagogique validée : GitHub Free (dépôt privé) et AWS Free Tier, sans abonnement payant GitHub ni passage volontaire au plan AWS payant. Le choix cible demeure inchangé et chiffré sans crédits. Développer et vérifier localement Docker, Kind et Terraform (validate/plan selon les prérequis), utiliser CodeBuild general1.small pour les essais légers et limiter les exécutions en fonction des quotas réellement disponibles : CodeBuild 100 min/mois sur types éligibles, CodePipeline V2 100 min d’actions/mois, approbation manuelle non facturée. Les frais liés aux autres services peuvent s’appliquer. Confirmer le type de compte, l’éligibilité aux crédits, leur solde et échéance, les services/fonctionnalités réellement accessibles en Paris (en particulier CodeConnections, VPC, EKS, IAM, accès et audit), avant tout provisionnement. Éviter les fonctions susceptibles de modifier le plan de compte. Ne pas contourner les limites de l’offre ; si un service indisponible bloque une preuve exigée, demander accès pédagogique à l’école ou discuter une alternative avant changement de plan. Enchaîner sessions courtes de test, budget d’exercice et marge, suivi du solde, destruction contrôlée des ressources facturables inutilisées et vérification de leur disparition (y compris NAT, volumes, ALB, bases, snapshots, endpoints et IP) ; ne jamais supprimer les preuves, sauvegarder code et preuves anonymisées localement avant destruction/expiration. Un budget AWS en alerte ne constitue pas un plafond dur. Tests locaux ou à capacité réduite utiles pour préparer mais distincts des tests d’acceptation sur l’architecture cible ; consigner différences et limites. Aucun test, changement de compte, achat ou déploiement réalisé. Ne pas inclure de solde personnel ni de crédits promotionnels dans l'estimation client.
### Amendement du 07/12/2026 — Visibilité du dépôt pédagogique

Le candidat a choisi de rendre public le dépôt GitHub `signalo-platform` afin de faciliter la consultation des travaux et leur revue par d'autres apprenants ou évaluateurs.

Cet amendement remplace les mentions de dépôt privé concernant l'adaptation pédagogique initiale de D-14.

- **Dépôt pédagogique :** public, avec GitHub Free.
- **Plateforme cible de Valombre Agglomération :** dépôt privé recommandé.
- **Protection des informations :** exclusion des secrets, identifiants, états Terraform, données personnelles et configurations sensibles.
- **Code source fourni :** publication uniquement si les droits de diffusion le permettent. À défaut, conservation dans un emplacement privé autorisé et adaptation de la source CI/CD.
- **Contrôles préventifs :** fichier `.gitignore`, analyse Gitleaks et contrôle des documents avant publication.
- **Sécurité CI/CD :** maintien des rôles IAM distincts, du registre ECR privé et de l'approbation humaine avant déploiement en production.

Le choix architectural CodePipeline et CodeBuild reste inchangé. Aucun abonnement supplémentaire n'est engagé et aucune modification de l'estimation AWS du client n'est nécessaire.

**Résultat du contrôle initial :** six commits analysés par Gitleaks v8.30.1, aucun secret détecté.

**Preuve :** `evidence/ET-12-gitleaks.txt`.

### Amendement du 12/12/2026 — CI/CD pédagogique

**Contexte :**

Le dépôt pédagogique GitHub est public et le code applicatif fourni par Studio Ardoise est conservé séparément.

**Décision :**

- Retenir GitHub Actions pour la construction, les tests et les analyses de sécurité de l'environnement training.
- Conserver les archives applicatives originales dans un bucket S3 privé, chiffré et versionné en eu-west-3.
- Identifier chaque livraison par sa version S3 et son empreinte SHA256.
- Prévoir une authentification AWS temporaire par OIDC, sans clé d'accès permanente.
- Réutiliser le Dockerfile, l'image de base référencée par digest et les dépendances verrouillées.
- Conserver le registre ECR privé et immuable.
- Maintenir les contrôles bloquants et documenter explicitement les éventuelles exceptions de sécurité.

**Justification :**

Réduire les coûts de l'environnement training et simplifier la construction des images sans publier les sources applicatives dans le dépôt GitHub public.

**Conditions et limites :**

Le traitement des sources sur les runners externes reste conditionné aux droits d'utilisation applicables.

Les journaux et artefacts publics ne doivent contenir ni sources applicatives ni informations sensibles.

Le rôle CI ne doit disposer d'aucun accès aux données citoyennes, aux secrets applicatifs ou à EKS.

L'API Kubernetes reste privée.

L'automatisation des déploiements et l'approbation humaine avant production seront traitées en S2-02 et S2-03.

Le choix cible CodePipeline et CodeBuild reste inchangé à ce stade. L'estimation financière du client n'est pas modifiée.

**État de validation :**

Le bucket des sources a été déployé et ses protections ont été vérifiées. L'archive Signalo 1.0.0 a été téléchargée depuis S3 et comparée à l'original.

L'authentification OIDC et le pipeline GitHub Actions restent à mettre en œuvre et à valider.


### Suivi du 13/12/2026 — Validation de la chaîne CI pédagogique

**État de réalisation :**

- Stockage privé et versionné des sources : validé.
- Vérification de l'intégrité des archives : validée.
- Authentification AWS temporaire par OIDC : validée.
- Construction Docker et tests applicatifs : validés.
- Analyse Gitleaks : intégrée et validée.
- Analyse Trivy bloquante : intégrée et validée.
- Publication technique dans ECR : validée.
- Publication applicative conditionnelle : implémentée.
- Traçabilité des livraisons : validée par simulation.
- Quinze tests fonctionnels de publication : validés.

**Sécurité :**

Le rôle IAM de la CI conserve un périmètre limité
aux archives de livraison et au registre Signalo.

La permission ecr:BatchGetImage a été ajoutée
avec Terraform après diagnostic d'une erreur HTTP 403.

Aucun accès direct à EKS, aux secrets applicatifs
ou aux données citoyennes n'est accordé au rôle CI.

Le contrôle bloquant des vulnérabilités HIGH et CRITICAL
est maintenu sans dérogation.

**Traçabilité :**

Chaque publication applicative utilise un tag unique
associant version, commit, exécution et tentative.

La référence par digest constitue l'identifiant
de l'image à promouvoir entre les environnements.

**Limites :**

La publication technique réelle et les tests simulés
ne démontrent pas encore la publication positive
d'une livraison Signalo conforme.

Le test négatif réel confirme que l'échec du contrôle
de sécurité empêche la publication applicative.

Les déploiements automatisés et l'approbation humaine
restent à traiter en S2-02 et S2-03.

Le choix architectural cible CodePipeline et CodeBuild
reste inchangé. L'estimation financière du client
n'est pas modifiée.

**Preuves :**

- `evidence/S2-01-validation-ci.txt`
- `evidence/S2-01-validation-publication-ecr.txt`
- `docs/analyse-risques-image-1.0.0.md`

### Validation complémentaire du 13/12/2026 — Intégrité et reproductibilité

**Résultats :**

- Analyse Trivy terminée normalement : 256 vulnérabilités recensées, dont 88 bloquantes.
- Absence de la livraison rejetée vérifiée directement dans ECR.
- Conservation des deux images existantes et de leurs digests.
- Comparaison des digests Docker push et ECR intégrée au script de publication.
- Dix-huit tests fonctionnels réussis localement et dans GitHub Actions.
- Deux constructions Docker indépendantes sans cache réalisées.
- Versions des 87 paquets Debian et des 23 paquets Python identiques.
- Empreintes des 19 fichiers applicatifs identiques.
- Reproductibilité binaire non obtenue : cinq couches sur dix différentes.

**Décision complémentaire :**

Conserver les mises à jour de sécurité du système
et le Dockerfile actuel.

Les versions des composants comparés sont identiques
dans les conditions de l'expérience, sans garantie
d'identité des constructions futures.

La promotion entre les environnements reposera
sur une construction unique par livraison et
sur la réutilisation du même digest immuable.

**Limites :**

Les mises à jour Debian restent dynamiques.
L'origine exacte des différences entre les couches
n'a pas été déterminée.

La publication applicative positive et la vérification
réelle de la concordance des digests restent
à démontrer avec une livraison conforme.

**Preuves :**

- `evidence/S2-01-validation-complementaire.txt`
- `scripts/publish-signalo-image.sh`
- `scripts/tests/test_publish_signalo_image.py`
- Exécution GitHub Actions : `49136057614`.

## D-15 — Configuration retenue, conditions et limites

- Périmètre : RPO <= 1 h (perte de signalements), RTO <= 4 h (retour du service), fenêtre PITR 7 j (ET-09, OBJ-02, EF-09). Protéger également les photos pour rendre la reprise utilisable. Ne pas confondre RPO, RTO, durée de conservation des données et disponibilité mensuelle. Scénarios couverts : panne de pod/nœud/AZ, corruption ou suppression logique récente, restauration de composant. Pas de garantie de reprise après disparition de tout le compte ou de toute la région Paris : aucune réplication régionale indépendante imposée dans le scénario retenu ; si ce risque entre dans le périmètre, revoir la stratégie, la localisation UE et le coût. Aucun déploiement ni mesure réelle.
- RDS PostgreSQL (D-02) : activer backup_retention_period=7, sauvegarde automatique quotidienne et journaux de transactions permettant PITR, fenêtre hors pointe et distincte de maintenance, chiffrement et résidence Paris ; protection suppression prod, accès sauvegarde/restauration via rôle administratif distinct. AWS expédie les journaux de transactions généralement toutes les 5 min ; surveiller LatestRestorableTime, ne pas annoncer un RPO garanti de 5 min. Vérification script périodique 15 min depuis Lambda régionale (DescribeDBInstances seulement, sans accès données) : alerter SNS et CloudWatch si retard > 30 min ou valeur absente sur instance attendue, surveiller échec/absence de contrôle. Auditer événements RDS et CloudTrail. Conservation des snapshots manuels avant opération risquée selon besoin, supprimés après 7 j sauf décision justifiée ; pas de stockage indéfini. Préserver sauvegardes pendant opérations de récupération, vérifier les coûts et permissions.
- En cas de perte logique RDS : arrêter/mettre en maintenance les écritures et les workers via procédure approuvée ; identifier l'heure de dernière donnée valide et incident, conserver l'instance endommagée pour analyse sans l'exposer ni la réutiliser ; restaurer à un instant choisi juste avant incident vers une nouvelle instance privée en Paris, contrôler paramètres/SG/chiffrement/versions, schéma, rôles, données, connectivité TLS. Le point restaurable peut être antérieur au dernier état valide ; si corruption ancienne et écritures valides ultérieures, un PITR seul peut perdre plus d'une heure, rapprocher les données récupérables et déclarer l'objectif non atteint si nécessaire. Pour prod, rétablir Multi-AZ (si possible directement à la restauration ; vérifier impact temps/coût), mettre à jour Secrets Manager et Secrets Kubernetes D-11, redémarrer les pods avec configuration restaurée, valider le parcours complet, synchroniser Terraform (import/état et configuration approuvée, pas de réapplication qui recréerait ou écraserait la base). Ne pas restaurer des données personnelles prod dans la recette. Si basculement Multi-AZ suffit, ne pas déclencher PITR inutilement.
- Redis (D-03) : conserver snapshot automatique quotidien 1 j prod, éventuellement même politique recette pour la répétition du test, chiffrement/région Paris, restauration vers un nouveau groupe, contrôle de l'endpoint, TLS et secret. Ne pas considérer le snapshot quotidien comme compatible avec un RPO d'une heure pour les tâches : Redis n'est pas la source de vérité des signalements. Le SQL initial conserve reports et notifications (notifications sans contrainte unique sur report_id) ; JobQueue BRPOP retire le travail avant exécution. Lors d'un incident, arrêter workers et nouvelles écritures si nécessaire, comparer rapports, photo_status, thumbnail_key, présence d'objets S3, notifications et file, identifier les traitements manquants. Préférer une file propre et un rapprochement contrôlé basé sur l'état PostgreSQL restauré plutôt que rejouer aveuglément un snapshot obsolète (risque d'identifiants invalides/réutilisés, notifications dupliquées et perte de jobs en vol). Tester en recette avec un script administratif versionné et mode dry-run ; re-enfiler seulement les candidats validés, sans doublons, avec accord et traçabilité, mettre de côté les cas ambigus (notification déjà présente mais miniature manquante, etc.), transmettre anomalie à Studio Ardoise. Ne pas promettre exactement une fois ni une reprise automatique des jobs perdus. Toute anomalie empêchant le parcours exigé bloque promotion. Reprendre les workers après validation de cohérence.
- S3 Standard (D-04) résiste à la perte d'une AZ grâce à la redondance AWS, mais la durabilité ne protège pas contre une suppression autorisée ou un écrasement logique. Évolution validée de D-04 : activer versioning sur les deux buckets photos, conserver noncurrentVersionExpiration=7 j pour récupération des versions écrasées/supprimées et suppression des marqueurs expirés ; préserver expiration des versions courantes 1 095 j. S3 conserve une version complète, pas un delta ; stockage facturé en sus en fonction du nombre et de la taille des versions. D-04 avait initialement retenu versioning désactivé pour respecter la rétention ; révision validée par le candidat le 05/12/2026.
- Attention ET-10 : dans un bucket avec versioning, l'expiration courante crée un delete marker ; les versions non courantes sont supprimées selon leur âge depuis le passage noncurrent, PAS selon leur date de création. Une règle de 7 j seule pourrait donc laisser une photo récupérable après 3 ans. Pour ne pas faire cette hypothèse de délai supplémentaire, prévoir un contrôle de purge quotidien par petite fonction Lambda + EventBridge Scheduler, une configuration/rôle dédié par environnement, listant les versions des seuls préfixes photos/ et thumbnails/ et supprimant les versions ayant franchi l'échéance absolue (1 095 j depuis création de chaque version, approximation et arrondi UTC de D-04). Traiter la pagination, conserver les versions non expirées, supprimer d'abord les anciennes versions éligibles, ne jamais réexposer une version ancienne en retirant un marqueur ou en supprimant la version actuelle sans vérifier les versions restantes ; nettoyage marqueurs uniquement s'ils n'ont plus aucune version. Concevoir et tester l'algorithme avant activation, mode dry-run initial, garde-fous sur seuil/date/bucket, journalisation uniquement compteurs et erreurs sans noms de fichiers personnels, alerte sur échec/absence et contrôle des dépassements. Si une copie de restauration ou réécriture réinitialise l'âge, ne pas prolonger artificiellement la conservation : préférer récupération de version d'origine par retrait contrôlé du marqueur, sinon conserver et appliquer date d'échéance d'origine via métadonnée de rétention ou procédure administrative. Vérifier la sémantique métier des miniatures régénérées ; en cas d'exigence date anniversaire calendaire exacte ou suppression simultanée original/miniature, adapter le calcul au signalement et faire valider. Comme les règles Lifecycle S3 asynchrones, la purge quotidienne implique une granularité journalière, pas une promesse de suppression à la seconde ; tester objets fictifs et alerter sur retard. Aucun stockage interrégional ou copies indépendantes non expirables.
- Aucun droit DeleteObject/DeleteObjectVersion ni de modifier lifecycle/versioning pour les pods D-10. Restreindre suppression de versions à l'identité de purge et récupération exceptionnelle approuvée, avec politiques S3 et IAM, audit et protection Terraform (pas de force_destroy, prevent_destroy prod et procédure explicite de destruction). Le rôle de purge ne peut lire les données des objets, seulement lister versions et supprimer ID de versions sur ses préfixes. Les opérateurs autorisés restaurent un objet non expiré en sélectionnant version valide, et vérifient la date de rétention d'origine ; ne jamais restaurer une photo expirée. Évaluer CloudTrail data events ciblés sur suppressions si requis et chiffrer séparément. Versioning est une protection logique dans le même bucket, pas une sauvegarde indépendante isolée d'un compte compromis ; pour risque de suppression privilégiée complète, AWS Backup avec coffre séparé ou copie régionale UE à étudier, en résolvant impérativement la rétention de trois ans.
- EKS et infrastructure : Git versionné, état Terraform S3 versionné D-05 et sauvegarde des secrets D-11, images ECR immuables et version stable à conserver (D-14), aucune donnée métier persistée dans pods ; procédure de reconstruction IaC et réapplication des manifests, resynchronisation des secrets et endpoints, migration selon D-06 et version compatible du schéma. Tester reconstruction sur capacité temporaire et ressources de test. RTO de 4 h pour perte complète du cluster reste à mesurer et ne découle pas de Terraform seul.
- Exercice de restauration en recette avec données fictives : pré-créer des signalements horodatés toutes les 5 à 10 min (avec/sans photo), noter incident UTC T0, dernière transaction valide et latestRestorableTime, simuler corruption contrôlée, restaurer à T0 moins une durée connue avant corruption, comparer références et dernières écritures validées (perte = T0 moins dernière écriture récupérée/point valide, vérifier contenu), réconcilier file/photos/notifications, resynchroniser secrets et vérifier web/worker, HTTPS, création et consultation de signalement, photo/miniature, changement de statut et monitoring ; noter T_fin lorsque service réellement utilisable et RTO=T_fin-T0, incluant détection, décision, restauration et validation. Exemple illustratif : incident 10:00, dernier signalement récupéré 09:50 => perte 10 min ; service fonctionnel 11:35 => 1 h 35, aucun résultat réel encore. Objectif planning : détection/qualification 30 min, restauration 90 min, reconnexion/rapprochement 60 min, validation 30 min, marge 30 min, total 4 h ; mesurer, ajuster et remédier si échec. Conserver preuves anonymisées, dates, rapports de comparaison, cleanup des instances temporaires, et répéter après changements majeurs (fréquence initiale mensuelle pour exercice pédagogique, à valider).
- Alternative AWS Backup : centralisation utile pour plans/coffres et copies avec contrôle renforcé ; non nécessaire pour PITR RDS natif et file reconstruite, sauvegarde S3 continue nécessiterait gestion supplémentaire des copies et rétention. Pas de sauvegarde Kubernetes via Velero à ce stade car workloads stateless et reconstruction depuis Git/états/secrets, vérifier malgré tout les autres ressources/configurations non Git. Une stratégie snapshots manuels seuls ne permet pas de viser RPO 1 h sans automatisation. Contrôler rôles, coûts et résultats avant validation finale.

## D-16 — Configuration retenue, conditions et limites

- Distinguer audit (identité, action, ressource, date, résultat) et supervision D-07 (métriques, disponibilité, erreurs). CloudTrail trace les API AWS, pas les commandes Kubernetes ni les changements de statut métier. EKS exporte les logs de contrôle vers CloudWatch ; audit et authenticator sont les deux types retenus initialement. Pas de nouveau serveur ni SIEM. Prérequis : accès AWS temporaires et nominatifs via fédération/IAM Identity Center si disponible, MFA, rôle exploitation prod séparé de recette et identité CI distincte par environnement (D-14), RBAC EKS et entrées d’accès limités ; conserver identifiant de session ou exécution, ne jamais partager les accès admin. Les actions de service/CI portent l’identité technique, relier exécution, commit, version, approbateur et horodatage dans preuves CI ; pas d’attribution humaine automatique depuis un rôle partagé sans cette corrélation.
- CloudTrail : un trail multi-région avec région d’origine Paris et événements globaux IAM, événements de gestion lecture/écriture (dont accès aux secrets et modifications IAM, EKS, RDS, réseau, ALB). Aucun déploiement applicatif hors Paris ; stockage des journaux en Paris, événements globaux AWS distincts des données citoyennes ; vérifier contraintes UE et régionales. Vérifier si trail existant avant création pour éviter duplication et frais. Historique natif de 90 jours pour événements de gestion consultable par console/CLI ; ne contient pas événements de données. Le trail livre les fichiers dans un bucket S3 privé exclusivement audit distinct des photos, état Terraform et artefacts canaries. Pas de livraison directe CloudTrail vers CloudWatch Logs ni CloudTrail Lake/Insights. Validation d’intégrité activée (digests signés), SSE-S3, HTTPS, blocage public, ACL désactivées, versioning, expiration courante 90 j et non courante 7 j ; expiration asynchrone et conservation de versions potentiellement quelques jours supplémentaires, sans assimiler à la rétention photo. Rétention initiale proposée pour audit, non imposée par cahier des charges ; ajuster après validation DSI. ACL/policy et privilèges : CloudTrail seul écrivain normal, lecture contrôlée au rôle audit, accès modification/suppression réservé au rôle d’administration sécurité ; aucune permission pods ou pipeline de livraison. Gestion Terraform séparée de la livraison applicative, prevent_destroy, pas force_destroy. Vérifier intégrité avant expiration, limiter export ; pas de garantie d’immutabilité contre administrateur du compte (Object Lock/coffre distinct si besoin explicite ultérieur).
- Événements de données S3 ciblés (facturés) : sélecteurs avancés sur ressources AWS::S3::Object et ARN des deux buckets photos, opérations DeleteObject/DeleteObjects ; inclure suppressions de versions, vérifier événement réel et opérations par lot en recette, distinguer suppression d’objet par API et expiration Lifecycle (ne pas promettre capture exhaustive des actions internes S3). Pour état Terraform, cibler les écritures/suppressions d’objets dans son bucket dédié, y compris verrous, sans journaliser contenu des fichiers. Ne pas activer événements de données sur bucket audit (risque d’auto-journalisation), lecture exhaustive des photos ni toutes ressources du compte. Rapports de purge D-15 complémentaires. Attention clés d’objets ou détails de requêtes potentiellement identifiants : accès restreint, collecter seulement métadonnées nécessaires, ne pas exporter noms réels dans preuves, ne jamais enregistrer contenu photos/secrets dans applications. Consultation des données ciblées via fichiers S3 compressés (CLI avec rôle audit) et éventuellement Athena à la demande ; Event History ne les couvre pas.
- EKS : activer audit et authenticator ; log group /aws/eks/<nom-cluster>/cluster précréé par Terraform dans Paris, rétention 90 j, réserver lecture aux personnes habilitées, droits de suppression/rétention au rôle sécurité ; mêmes logs de plan de contrôle pour namespaces test et prod, pas lecture non filtrée accordée aux opérateurs recette. Requêtes Logs Insights sur user.username, verb, objectRef.namespace, objectRef.resource, objectRef.name, responseStatus.code, dates ; examiner aussi ressources cluster-wide. Authenticator associe authentification AWS et identité K8s ; audit trace appels API comme création Job, patch Deployment, suppression Pod et refus, pas toutes commandes exécutées dans un conteneur. EKS applique une politique d’audit gérée, métadonnées pour secrets, mais d’autres objets peuvent inclure corps de requête ; ne jamais mettre secret dans ConfigMap, arguments, annotations ou manifestes ordinaires, restreindre exec et modifications prod. Livraison des logs best effort ; surveiller capacité réseau de sous-réseaux pour activation, coût, fraîcheur et volume. Pas de collecte redondante via agent D-07 pour logs de contrôle.
- Alertes ciblées EventBridge Paris vers SNS D-07 pour modifications/destruction du trail, politique bucket audit ou configuration logs EKS, événements CloudTrail pertinents (UpdateTrail, StopLogging, DeleteTrail, PutEventSelectors, UpdateClusterConfig, DeleteLogGroup, PutRetentionPolicy, etc.) ; filtrer sources et ressources autant que possible, prévoir revue quotidienne en période de projet de l'état du trail, dernier fichier livré et digests, configuration des logs EKS, écart volume et alertes Budgets. Alertes best effort, pas couverture temps réel exhaustive des événements globaux/hors Paris ; consulter historique des régions pertinentes. Tout échec de génération/recherche de preuve déclenche investigation. Budget D-16 distinct D-07/D-15.
- Limite métier D-09 : Signalo 1.0.0 web.py journalise « status changed » avec report_id et status, HTTP Basic Auth utilise identifiant agent partagé ; journal applicatif D-07 permet de constater changement, pas d’identifier la personne. Ne pas prétendre audit nominatif des 35 agents. Si DSI exige attribution métier nominative, demander évolution à Studio Ardoise (identités individuelles et événements adaptés) ; aucun changement code métier décidé. CloudTrail ne trace pas requêtes SQL métier et les opérateurs ne doivent pas modifier SQL en prod hors procédure approuvée ; si exigences d’audit SQL détaillé, réévaluer RDS/pgAudit. Pas d'ALB access logs obligatoires à ce stade ; réévaluer si besoin d’investigation HTTP/IP, coût et minimisation.
- Preuves en recette : action AWS bénigne (tag ressource de test), consulter CloudTrail identité/session/heure/action/ressource ; patch d’un Deployment ou config de test et tentative RBAC refusée, retrouver audit et authenticator ; suppression autorisée d’un objet/version fictif et événement S3, sans afficher clés réelles ; inspecter accès refusé aux logs pour rôle test et pods, durée de conservation, intégrité CloudTrail (validate-logs), tester SNS (événement de test sans désactiver trail actif) ; vérifier logs status changed avec données fictives. Pour prod, preuves de configuration en lecture et événements d’une livraison approuvée D-14. Captures/exports anonymisés, journal des actions, tests de refus et résultat daté ; exclure secrets, jetons, corps complets de requêtes et données personnelles. Démontrer les limites et détecter dérives. Aucun test ni déploiement effectué à ce stade.
- Alternative AWS Config/Security Hub : état de configuration, conformité et agrégation de findings utiles mais distincts de l’audit d’API et ajout de coût/configuration. SIEM autogéré nécessite compute, stockage, maintenance, sécurisation et compétences supplémentaires. Pas de requirement explicite d’un tel système, réévaluer si scope évolue.

## Estimation des coûts

Toutes les estimations de coûts sont présentées en euros (EUR), pour la région AWS Europe (Paris), eu-west-3, sur une base de 730 h/mois en fonctionnement continu, hors taxes, remises et crédits éventuels. Pour comparer les options, appliquer un taux de conversion commun : 1 EUR = 1,0801 USD (BCE, 04/12/2026). Montant EUR = montant USD / 1,0801. Actualiser le taux pour l'estimation finale et conserver la date du taux utilisé. Vérifier également l'impact des taxes applicables et garder une marge sous le plafond.

| Poste (plan de contrôle EKS uniquement) | Coût mensuel estimé |
| --- | ---: |
| 1 cluster (choix retenu) | 67,59 € |
| 2 clusters (option écartée) | 135,17 € |
| Économie estimée avec le choix retenu | 67,59 € |
| Budget disponible après le seul coût du plan de contrôle | 632,41 € |

Calcul : tarif standard 0,10 USD/h/cluster × 730 h, converti au taux BCE ci-dessus. Les nœuds, le stockage, la base, le réseau et les autres composants restent à chiffrer. Le budget complet sera établi lors de la tâche 4 dans AWS Pricing Calculator (Paris), puis comparé au plafond strict de 700 €/mois pour les deux environnements.

### D-02 — RDS (choix retenu, Paris)

Tarifs indicatifs issus de relevés publics du catalogue AWS, vérification directe du fichier régional non disponible ; à confirmer dans AWS Pricing Calculator. Hypothèses : 730 h/mois, PostgreSQL, 20 Gio gp3 par instance logique, support standard, pas d'IOPS supplémentaires. Conversion au taux commun. Montants HT.

| Poste | Coût mensuel estimé |
| --- | ---: |
| Recette : db.t4g.small Single-AZ | 24,33 € |
| Recette : stockage gp3 | 2,46 € |
| Recette : total | 26,79 € |
| Production : db.t4g.small Multi-AZ (primaire et secours) | 48,66 € |
| Production : stockage gp3 répliqué | 4,93 € |
| Production : total | 53,59 € |
| Total RDS | 80,38 € |
| Cumul D-01 + D-02 validées | 147,97 € |
| Budget restant avant autres composants | 552,03 € |

Hypothèses tarifaires en USD pour reproductibilité : 0,036/h Single-AZ, 0,072/h Multi-AZ, gp3 0,133/Gio-mois Single-AZ, 0,266/Gio-mois Multi-AZ. Les dépassements de stockage de sauvegardes, crédits CPU, transferts, instances temporaires de restauration et taxes ne sont pas inclus ; chiffrer/contrôler ces postes au besoin.

Alternative EKS : pour une primaire et une réplique de production et une instance de recette, trois volumes gp3 de 20 Gio à 0,0928 USD/Gio-mois reviendraient à environ 5,16 €/mois pour le stockage seul. Ajouter la capacité des nœuds (si nécessaire), l'archivage des sauvegardes/WAL et les opérations ; le coût complet dépend du dimensionnement EKS et ne peut pas être comparé directement au total RDS.

### D-03 — ElastiCache (choix retenu, Paris)

Tarif indicatif du relevé public : Redis OSS cache.t4g.micro 0,018 USD/nœud/h, 730 h/mois ; conversion au taux commun. Le fichier régional officiel n'est pas accessible directement ; confirmer dans AWS Pricing Calculator.

| Poste | Coût mensuel estimé |
| --- | ---: |
| Recette : 1 nœud | 12,17 € |
| Production : 2 nœuds | 24,33 € |
| Total ElastiCache | 36,50 € |
| Cumul D-01 + D-02 + D-03 validées | 184,47 € |
| Budget restant avant autres composants | 515,53 € |

Cumul obtenu en additionnant les postes arrondis au centime. Montants HT ; stockage de sauvegardes excédentaire, transferts et éventuels postes supplémentaires à vérifier. Redis dans EKS n'entraîne pas de facturation ElastiCache mais nécessite capacité des nœuds, persistance, sauvegardes, réplication et maintenance ; le coût marginal reste à déterminer lors du dimensionnement. Option non retenue pour limiter la complexité.

### D-04 — S3 (choix retenu, Paris)

Hypothèse issue de ET-08 : 1 500 signalements/mois × 60 % avec photo × 2,5 Mo = 2,25 Go/mois d'originaux, soit 81 Go en 36 mois (900 photos/mois). Majoration indicative de 10 % pour les miniatures : 89,1 Go, arrondis à 90 Go en production. Réserver indicativement 5 Go pour la recette ; total 95 Go à régime établi. Le stockage est facturé selon la consommation réelle. Les coûts initiaux devraient être inférieurs.

Hypothèses tarifaires en USD pour reproductibilité : S3 Standard 0,024/Go-mois ; écritures et LIST 0,0053/1 000 requêtes ; lectures GET 0,00042/1 000 requêtes. Prévision prudente : recette 350 000 opérations PUT/LIST/HEAD valorisées au tarif haut et 20 000 GET ; production 650 000 opérations au tarif haut et 80 000 GET. HEAD n'est pas nécessairement facturé au tarif haut : cette hypothèse constitue une marge, pas une affirmation tarifaire. Signalo effectue HeadBucket lors de la sonde de disponibilité ; adapter la prévision au nombre de pods, aux intervalles de sondes et à la consommation observée. Conversion au taux commun, montants HT.

| Poste | Coût mensuel estimé |
| --- | ---: |
| Recette : 5 Go + requêtes | 1,84 € |
| Production : 90 Go + requêtes | 5,22 € |
| Total S3 (dont stockage 2,11 € et requêtes 4,95 €) | 7,06 € |
| Endpoint VPC gateway S3 | 0,00 € |
| Cumul D-01 à D-04 validées | 191,53 € |
| Budget restant avant autres composants | 508,47 € |

Comparaison stockage seul : EFS Standard Regional à 0,33 USD/Go-mois, 95 Go = 29,03 €/mois, contre 2,11 € pour S3 Standard, avant requêtes EFS/S3, débit et éventuelles sauvegardes. Tarifs régionaux indicatifs de relevés publics, à confirmer dans AWS Pricing Calculator. Pas de réplication ni sauvegarde photo indépendante chiffrée, ni option payante de journalisation S3, ni transferts Internet de Signalo (à chiffrer avec le réseau). Les échanges S3–EC2 dans la même région ne sont pas facturés pour le transfert S3 ; vérifier le chemin réseau réel. Le poste stockage seul ne valide pas le plafond total.

### D-05 — Terraform et backend S3 (choix retenu, Paris)

| Poste | Coût mensuel estimé |
| --- | ---: |
| Terraform Community Edition (CLI) | 0,00 € |
| Backend S3 (états, versions et requêtes), enveloppe prudente | 0,10 € |
| Verrouillage S3 natif, sans DynamoDB | Inclus dans les requêtes |
| Ansible (non utilisé) | 0,00 € |
| Total D-05 | 0,10 € |
| Cumul D-01 à D-05 validées | 191,63 € |
| Budget restant avant autres composants | 508,37 € |

Hypothèse indicative : 1 Go de stockage d'état et de versions, 10 000 opérations au tarif haut et 10 000 GET/mois, tarifs S3 de D-04 : (0,024 + 10 × 0,0053 + 10 × 0,00042) / 1,0801 = 0,0752 €, arrondi à une enveloppe de 0,10 €. Aucun abonnement Terraform cloud ni serveur dédié. CI/CD, journalisation payante éventuelle et coûts des autres ressources non inclus ici ; chiffrer séparément. CloudFormation n'ajoute pas de frais pour la gestion de ressources AWS standard ; les coûts d'infrastructure sont communs aux deux solutions. Comparaison non fondée sur une économie significative.

### D-06 — Job Kubernetes de migration (choix retenu, Paris)

| Poste | Coût mensuel incrémental estimé |
| --- | ---: |
| Job sur la capacité EKS existante prévue | 0,00 € |
| Service de migration dédié | Non nécessaire |
| Total D-06 (hors capacité, CI/CD et logs à chiffrer) | 0,00 € |
| Cumul D-01 à D-06 validées | 191,63 € |
| Budget restant avant autres composants | 508,37 € |

Pas de coût fixe supplémentaire pour le Job lui-même. Il consomme temporairement des ressources des nœuds EKS existants ; si le dimensionnement impose une capacité additionnelle ou des journaux payants, les intégrer au chiffrage final. Les CI/CD et la supervision seront estimées séparément.

### D-07 — CloudWatch (choix retenu, Paris)

Enveloppe prévisionnelle HT pour les deux environnements ensemble, sans crédits ni offre gratuite, 730 h/mois. Le fichier officiel des prix régionaux CloudWatch n'a pas pu être consulté directement. Les exemples AWS publics en USD (US East) servent uniquement de référence de calcul, majorés par une réserve ; ce ne sont pas des tarifs Paris vérifiés. Confirmer tous les prix dans AWS Pricing Calculator (eu-west-3) avant approvisionnement. Hypothèses de volume provisoires à réviser selon le nombre final de nœuds/pods, la cardinalité, les attributs, les requêtes et les usages mesurés. À titre d’ordre de grandeur : 5 000 séries infra × 43 800 échantillons/mois × 450 octets = 98,55 Go ; 900 séries applicatives × 43 800 × 500 octets = 19,71 Go. Ces tailles et nombres de séries ne sont pas des mesures.

| Poste | Budget mensuel estimé |
| --- | ---: |
| OTel Container Insights : 100 Go/mois à 0,08 USD/Go | 7,41 € |
| Métriques OTel applicatives : 20 Go/mois à 0,50 USD/Go (hypothèse prudente au tarif custom) | 9,26 € |
| Logs : 10 Go ingérés, 10 Go stockés, 20 Go scannés, tarifs de référence 0,50 / 0,03 / 0,005 USD/Go | 5,00 € |
| 2 tableaux de bord à 3 USD/mois | 5,55 € |
| 20 alarmes standard à 0,10 USD/mois + marge requêtes PromQL (438 millions d'échantillons à 0,01 USD/million) | 5,91 € |
| SNS notifications | 1,00 € |
| Deux canaries, toutes les 5 min ; exécutions, Lambda, métriques, logs et artefacts | 28,31 € |
| Sous-total indicatif | 62,44 € |
| Réserve tarifs Paris et variations de consommation | 12,56 € |
| Total D-07 (enveloppe provisoire) | 75,00 € |
| Cumul D-01 à D-07 validées (enveloppe D-07 provisoire) | 266,63 € |
| Budget restant avant autres composants | 433,37 € |

Calcul canaries : 2 × 730 × 12 = 17 520 exécutions à 0,0012 USD ; Lambda 1 Gio × 20 s × 17 520 à 0,000016667 USD/Gio-s + 0,20 USD/million de requêtes ; logs 0,00015 Go/exécution, stockage 30 jours ; S3 0,001 Go/exécution en moyenne et une requête PUT/exécution, 6 métriques classiques à 0,30 USD chacune ; alarmes déjà comptées. Convertir au taux commun de 1 EUR = 1,0801 USD. Enveloppe indicative, pas de mesure réelle ; logs d'audit EKS, réseau, capacité des nœuds, endpoints, éventuelles fonctions supplémentaires à chiffrer/ajuster dans l'estimation finale sans double comptage. Consommation OTel potentiellement supérieure avec labels volumineux ; limiter et vérifier. L'alternative Prometheus/Grafana n'a pas de licence facturée pour l'édition libre, mais 30 Gio gp3 pour Prometheus + 5 Gio pour Grafana (hypothèse) coûteraient environ 3,01 €/mois au tarif Paris 0,0928 USD/Gio-mois, avant compute, logs, alertes et contrôle synthétique. Le coût total dépend du dimensionnement ; ne pas assimiler licence gratuite à coût nul ni conclure à une économie certaine.

### D-08 — HTTPS, ALB, DNS (choix retenu, Paris)

Tarifs indicatifs régionaux ALB relevés du catalogue public : 0,02646 USD/h et 0,0084 USD/LCU-h ; 730 h/mois, hypothèse prudente moyenne d'une LCU consommée sur les deux environnements (pas une réservation). Deux IPv4 publiques à 0,005 USD/h chacune (une par AZ au minimum ; peut augmenter selon capacité). Zone DNS standard Route 53 0,50 USD/mois, requêtes Alias vers ALB sans frais ; les autres requêtes DNS sont facturables. Domaine indicatif 20 €/an, à confirmer. Certificat public ACM non exportable sans coût supplémentaire. Conversion commune, HT.

| Poste | Coût mensuel estimé |
| --- | ---: |
| ALB : coût fixe | 17,88 € |
| Consommation 1 LCU moyenne | 5,68 € |
| 2 IPv4 publiques | 6,76 € |
| Zone publique Route 53 | 0,46 € |
| Domaine (provision annualisée, 20 €/an) | 1,67 € |
| ACM | 0,00 € |
| Total D-08 | 32,45 € |
| Cumul D-01 à D-08 validées | 299,08 € |
| Budget restant avant autres composants | 400,92 € |

Alternative deux ALB publics avec même volume LCU total et même DNS/certificat : environ 57,09 €/mois, surcoût fixe et IPv4 de 24,64 €/mois. Un ALB interne pour la recette n'aurait pas les frais IPv4 publiques associés, mais conserverait son forfait et demanderait une méthode d'accès privé. Le coût d'ALB réel est déterminé par les dimensions LCU (connexions actives/nouvelles, octets traités, règles), à contrôler en charge. Les tarifs ALB de Paris restent à confirmer, ainsi que domaine, requêtes DNS non Alias, trafic sortant Internet, journaux ALB éventuels, capacité EKS du contrôleur et coûts réseau/NAT/endpoints ; ne pas les compter deux fois. Domaine payé annuellement, provision mensuelle seulement pour comparaison.


### D-09 — Filtrage IP et authentification existante (choix retenu)

| Poste | Coût mensuel HT |
| --- | ---: |
| Règles ALB sur le listener existant, sans nouveau service | 0,00 € de coût fixe supplémentaire |
| Authentification incluse dans Signalo | 0,00 € |
| Cumul D-01 à D-09 validées | 299,08 € |
| Budget restant avant autres composants | 400,92 € |

Région Paris, 730 h/mois, même taux de conversion que les décisions précédentes. Les évaluations de règles peuvent contribuer aux LCU du même ALB ; vérifier en charge et réviser D-08 si nécessaire. Pas de frais WAF, de nouvel ALB ni de nouveaux certificats prévus. Budget de 700 €/mois HT non encore démontré pour l’architecture complète.


### D-10 — EKS Pod Identity et accès privé à EKS Auth (choix retenu)

| Poste | Coût mensuel HT |
| --- | ---: |
| EKS Pod Identity, quatre rôles IAM et associations | 0,00 € |
| Endpoint interface EKS Auth, deux AZ, 730 h/mois | 14,87 € |
| Traitement de données, hypothèse 1 Go/mois | 0,01 € |
| Total D-10 (provision réseau incluse) | 14,88 € |
| Cumul D-01 à D-10 validées | 313,96 € |
| Budget restant avant autres composants | 386,04 € |

Tarif Paris indicatif 0,011 USD/h/AZ (relevé régional à confirmer dans AWS Pricing Calculator), traitement 0,01 USD/Go au premier palier : (2 × 730 × 0,011 + 1 × 0,01) / 1,0801 = 14,88 €. L’agent consomme des ressources sur les nœuds, à inclure dans leur dimensionnement. Provision conservatrice et non mesure réelle ; réévaluer lors de la conception réseau et ne pas compter l’endpoint deux fois. Pas de frais supplémentaires pour les rôles ou l’authentification elle-même. Autres services, trafic, journaux d’audit payants et capacité des nœuds non inclus dans D-10.


### D-11 — Secrets Manager et Secrets Kubernetes (choix retenu)

| Poste | Coût mensuel HT |
| --- | ---: |
| 8 secrets applicatifs (4 × 2 environnements) | 2,96 € |
| 2 secrets maîtres RDS gérés par RDS | 0,74 € |
| Requêtes API, hypothèse 1 000/mois (provision arrondie au centime supérieur) | 0,01 € |
| Secrets Kubernetes et chiffrement EKS par défaut | 0,00 € |
| Total D-11 | 3,71 € |
| Cumul D-01 à D-11 validées | 317,67 € |
| Budget restant avant autres composants | 382,33 € |

Hypothèses de tarification à confirmer en région Paris dans AWS Pricing Calculator : 0,40 USD/secret/mois, 0,05 USD/10 000 appels, 1 EUR = 1,0801 USD ; (10 × 0,40 + 1 000/10 000 × 0,05) / 1,0801 = 3,71 €. Aucun opérateur, Lambda de rotation applicative ou endpoint Secrets Manager dédié prévu : l’administration accède aux API AWS depuis le contexte sécurisé retenu ; si elle s’exécute dans un VPC sans sortie, chiffrer l’endpoint associé à la décision réseau. Les clés gérées AWS sont incluses ; vérifier les éventuels frais de requêtes KMS et d’audit lors du chiffrage global. Aucun crédit gratuit retenu. Le coût RDS maître n’était pas inclus en D-02, donc compté une seule fois.


### D-12 — Réseau VPC et accès privé (choix retenu)

| Poste | Coût mensuel HT |
| --- | ---: |
| VPC, sous-réseaux, routes, SG, Internet Gateway | 0,00 € de coût fixe |
| 2 NAT zonaux (2 × 730 h) | 67,59 € |
| 2 adresses IPv4 publiques NAT (distinctes de l'ALB D-08) | 6,76 € |
| Traitement NAT, hypothèse 20 Go/mois | 0,93 € |
| Trafic Internet sortant total ALB/NAT, hypothèse 20 Go/mois, tarif brut | 1,67 € |
| Transfert inter-AZ, hypothèse 100 Go facturables cumulés à 0,01 USD/Go | 0,93 € |
| CloudShell VPC (hors trafic déjà provisionné) | 0,00 € |
| Gateway S3 et interface EKS Auth | Déjà comptés D-04 et D-10 |
| Total D-12 | 77,88 € |
| Cumul D-01 à D-12 validées | 395,55 € |
| Budget restant avant autres composants | 304,45 € |

Paris, 730 h/mois, tarif indicatif NAT 0,05 USD/h et 0,05 USD/Go, IPv4 0,005 USD/h, Internet sortant 0,09 USD/Go (sans déduction de franchise), transfert inter-AZ 0,01 USD/Go facturable, conversion 1 EUR = 1,0801 USD. Tarifs et volumes à confirmer, arrondis par poste. L'inter-AZ peut facturer les deux côtés d'un transfert et dépend des services ; hypothèse exprimée en volume facturable, pas volume applicatif brut. Données traitées NAT distinctes du trafic sortant Internet (facturation potentiellement cumulative) ; surveiller notamment logs, pull images et canary recette. Une seule NAT zonale économiserait environ 37,17 €/mois fixes mais introduirait un point de dépendance AZ et des frais inter-AZ potentiels. Le NAT régional est facturé par AZ configurée, non comme une seule passerelle zonale. Ne pas compter deux fois l'endpoint auth, la sortie Internet, les IPv4 ALB ou les charges de monitoring. Enveloppe réseau indicative ; coût de runner CI, logs d'audit/flow logs éventuels et nœuds EKS à étudier séparément.


### D-13 — Nœuds EKS et marge de capacité (choix retenu)

| Poste | Coût mensuel HT |
| --- | ---: |
| 2 EC2 m6i.large On-Demand, 730 h/mois chacun | 151,39 € |
| 2 disques gp3 30 Gio | 5,16 € |
| Managed Node Group (pas de forfait supplémentaire) | 0,00 € |
| Total nominal D-13 à 2 nœuds | 156,55 € |
| Provision 3e nœud et disque sur un mois complet | 78,27 € |
| Total D-13 avec réserve | 234,82 € |
| Cumul D-01 à D-13 validées avec réserve | 630,37 € |
| Budget restant pour autres composants avec réserve | 69,63 € |

Nominal sans réserve : 552,10 €/mois pour D-01 à D-13, reste 147,90 €. Paris, tarifs indicatifs à confirmer : m6i.large Linux 0,112 USD/h, gp3 0,0928 USD/Gio-mois, 730 h, 1 EUR = 1,0801 USD. 2 × (730 × 0,112 + 30 × 0,0928) / 1,0801 = 156,55 € ; 3 × même calcul = 234,82 €. La provision d'un mois de troisième nœud n'est pas une dépense certaine ni un plafond de facturation ; les extensions temporaires pendant mises à jour et les surcoûts de métriques/logs/traffic liés à une troisième instance doivent être contrôlés. Le coût EKS control plane est déjà inclus D-01 ; réseau D-12 et monitoring D-07 séparés. Pas de crédit gratuit, remise ni engagement. Vérifier volume gp3, tarifs exacts AWS Calculator et dimensionnement réel ; ne pas provisionner tant que le budget global strictement inférieur à 700 € et les contraintes de disponibilité n'ont pas été démontrés par l'estimation et un plan de test réaliste.


### D-15 — Sauvegardes, contrôle de rétention et exercices (choix retenu ; sous-total historique avant D-14)

| Poste | Coût mensuel HT |
| --- | ---: |
| RDS : sauvegardes automatiques dans l'allocation standard incluse avec stockage RDS | 0,00 € additionnel dans l'allocation |
| RDS : provision 10 Gio excédentaires, hypothèse prudente 0,12 USD/Gio-mois (Paris à confirmer) | 1,11 € |
| Redis : 1 Gio snapshots au tarif 0,085 USD/Gio-mois | 0,08 € |
| S3 : 10 Go versions supplémentaires à 0,024 USD/Go-mois | 0,22 € |
| Lambda/Scheduler/requests S3 contrôle PITR et purge | 0,50 € |
| Logs/métriques/alertes incrémentaux (sans double comptage D-07) | 1,00 € |
| Instances temporaires de restauration d'exercice, provision | 0,50 € |
| Marge tarifs/volume | 1,59 € |
| Total D-15 (enveloppe provisoire) | 5,00 € |
| Cumul prévisionnel D-01 à D-13 et D-15 avec réserve 3e nœud | 635,37 € |
| Budget restant avant intégration D-14 (historique) | 64,63 € |

Nominal avec 2 nœuds : 557,10 €, reste 142,90 €. Paris, 730 h/mois, conversion actuelle 1 EUR=1,0801 USD, HT sans crédits promotionnels. Allocation RDS incluse au tarif normal (100 % du stockage provisionné par compte/région, voir AWS) distincte d'un crédit Free Tier ; dépassements dépendants des variations et du nombre de snapshots. Tarif backup RDS utilisé comme enveloppe prudente, confirmer Paris. Hypothèses non mesurées : versions S3 additionnelles 10 Go, 60 exécutions purge/mois jusqu'à 60 s à 1 Gio, contrôle PITR toutes les 15 min (environ 2 920 exécutions/mois), pagination et requêtes à contrôler ; le coût Lambda/requests/Scheduler devrait rester faible à ces volumes, hors minimums éventuels et journaux. Réserve restauration : quelques heures d'instance recette supplémentaire, à vérifier selon multi-AZ, stockage et temps réel ; destruction après exercice. Ne pas compter deux fois stockage courant S3, RDS ou Redis déjà budgétés, alertes CloudWatch D-07 ni stockage Git/état D-05. Coût complet reste à vérifier avec D-14, suivi d'audit et estimation finale.

### D-16 — Audit et traçabilité (choix retenu ; sous-total historique avant D-14)

| Poste | Coût mensuel HT |
| --- | ---: |
| CloudTrail : première copie événements de gestion vers S3 | 0,00 € |
| CloudTrail : 100 000 événements de données ciblés à 0,10 USD/100 000 | 0,09 € |
| S3 audit : 3 Go conservés à 0,024 USD/Go-mois, 10 000 écritures à 0,0053 USD/1 000, lectures faibles | 0,12 € |
| CloudWatch logs de contrôle EKS : 10 Go ingérés à 0,60 USD/Go | 5,55 € |
| Stockage logs contrôle : 30 Go à 0,033 USD/Go-mois (90 j, estimation prudente sans compression) | 0,92 € |
| Logs Insights : 20 Go scannés à 0,006 USD/Go | 0,11 € |
| Alertes, accès/lectures et SNS incrémentaux | 0,50 € |
| Marge tarifs/volume | 2,71 € |
| **Total D-16 (enveloppe provisoire)** | **10,00 €** |
| Cumul prévisionnel D-01 à D-13, D-15 et D-16 avec réserve 3e nœud | 645,37 € |
| Budget restant avant intégration D-14 (historique) | 54,63 € |

Nominal avec 2 nœuds : 567,10 €, reste 132,90 €. Paris, 730 h/mois, 1 EUR=1,0801 USD (taux de travail commun), HT sans crédits promotionnels. Première copie CloudTrail facturée 0 USD selon barème normal, pas un crédit. Les prix S3 reprennent D-04 ; tarifs CloudWatch indicatifs prudents avec majoration par rapport aux références D-07, à vérifier selon catégorie réelle de logs EKS dans AWS Pricing Calculator Paris. Volumes hypothétiques non mesurés ; journalisation de contrôle potentiellement bien supérieure selon activité (contrôleurs, lectures/écritures API). Vérifier IncomingBytes, stockage, requêtes, événements et coût dès recette, ajuster estimation et non la couverture d'audit sans validation ; aucune garantie de rester dans l’enveloppe. Éviter double comptage avec journaux applicatifs D-07 et alertes D-15. Pas de coûts CloudTrail Lake, Security Hub, AWS Config ou SIEM. Athena non nécessaire pour démonstration ; chiffrer avant usage récurrent. Coût complet reste à vérifier avec D-14, estimateur officiel et budget strict.

### D-14 — CI/CD et registre d’images (choix retenu ; Paris)

| Poste | Coût mensuel HT |
| --- | ---: |
| CodeBuild build medium : 20 × 15 min × 0,012 USD/min (hypothèse Paris) | 3,33 € |
| CodeBuild recette/prod small : 20 × 20 min × 0,006 USD/min (hypothèse Paris) | 2,22 € |
| CodePipeline V2 : 20 × 36 min × 0,002 USD/min (approbation non facturée) | 1,33 € |
| ECR privé : 10 Go à 0,10 USD/Go-mois (hypothèse) | 0,93 € |
| S3 artefacts : stockage 5 Go, requêtes/chiffrement | 0,30 € |
| Logs CodeBuild, rétention et requêtes | 1,24 € |
| NAT trafic additionnel 5 Go, sans nouveau NAT | 0,25 € |
| Marge (arrondis, durées, scans et stockage) | 5,40 € |
| **Total D-14 (enveloppe provisoire)** | **15,00 €** |
| Cumul D-01 à D-16, 3e nœud réservé | **660,37 €** |
| Budget restant | **39,63 €** |

Nominal 2 nœuds : 582,10 €, reste 117,90 €. Paris 730 h/mois, conversion de travail 1 EUR=1,0801 USD, HT sans crédits promotionnels. Hypothèse 20 livraisons complètes, 700 minutes CodeBuild, 720 minutes d’actions CodePipeline, une action source d’1 min, temps de démarrage et marge à ajuster ; pas de facturation compute pendant approbation. CodeBuild tarifs de travail majorés par rapport aux références publiques AWS ; exact Paris non confirmé, vérifier dans AWS Pricing Calculator. Le scan local est inclus dans la durée build ; coût stockage ECR et analyse à confirmer, pas de scanner payant avancé prévu. CodeConnections pas de coût incrémental modélisé, vérifier ; pas de frais de transfert intra-région ECR vers EC2 selon AWS, traitement NAT éventuel déjà compté dans D-12 et supplément CI ; contrôler volumes réels, frais KMS/artefacts, logs D-07/16 sans double comptage. Pas de licence GitHub payante présumée ; si trois sièges GitHub Team à 4 USD/mois chacun, +11,11 €, total 671,48 € HT avec réserve et reste 28,52 € si budget couvre licence. Nombre de sièges réel à confirmer. Pour B, 300 min GitHub Linux x64 à 0,006 USD/min = 1,67 € (avant quota éventuel) au lieu de 3,33 € CodeBuild build, CD AWS 2,22 €, CodePipeline env. 0,78 €, coûts communs similaires et marge de liaison ; enveloppe initiale 10–15 € hors licences. C : runner CodeBuild à la demande et mêmes coûts ECR/logs, tarification GitHub runner et protection à vérifier selon plan ; GitHub Enterprise 3 × 21 USD/mois = 58,33 € avant CI AWS, dépasse à lui seul la marge restante de 54,63 € avec réserve 3e nœud si nouvelle licence, hors crédits et réductions ; pas nécessaire si licence déjà disponible ou autre gate conforme. Les trois options ne sont pas strictement équivalentes en compute/temps ; ces chiffres ne sont pas des devis. Estimation officielle à réaliser tâche 4. D-15 et D-16 coûts historiques précédents restent valables hors D-14.

## Sources

- Cahier des charges Signalo v1.0, notamment ET-02, ET-07, ET-12, ET-15, OBJ-01 et OBJ-04.
- Consignes « Design The Solution », tâche 2, page 3.
- AWS, Amazon EKS Pricing : https://aws.amazon.com/eks/pricing/
- AWS, Tenant Isolation : https://docs.aws.amazon.com/eks/latest/best-practices/tenant-isolation.html
- AWS, Workloads : https://docs.aws.amazon.com/eks/latest/best-practices/scale-workloads.html (recommandation de clusters distincts par environnement).

- BCE, taux de change de référence, 4 décembre 2026 : https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.ga.html

- AWS, RDS PostgreSQL Pricing : https://aws.amazon.com/rds/postgresql/pricing/
- AWS, RDS PITR : https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html
- AWS, RDS Multi-AZ failover : https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.Failover.html
- AWS, classes compatibles : https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.DBInstanceClass.Support.html
- PostgreSQL, archivage continu et PITR : https://www.postgresql.org/docs/15/continuous-archiving.html
- Relevés indicatifs des tarifs régionaux à vérifier : https://costfluent.com/tools/databases/aws/db.t4g.small ; https://www.mathieukerbel.com/blog/aws-rds ; https://aws-pricing.com/eu-west-3.html

- AWS, ElastiCache Pricing : https://aws.amazon.com/elasticache/pricing/
- AWS, versions Redis OSS : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/engine-versions.html
- AWS, réplication et disponibilité : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/Replication.html
- AWS, types de nœuds : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/CacheNodes.SupportedTypes.html
- AWS, compatibilité Serverless : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/wwe-troubleshooting.html
- AWS, sauvegardes : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/backups-automatic.html
- AWS, chiffrement et AUTH : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/auth.html
- Redis, modèle de file fiable et limites de BRPOP : https://redis.io/docs/latest/commands/rpoplpush/
- Relevé tarifaire Paris, à confirmer : https://instances.usage.ai/aws/elasticache/cache.t4g.micro
- Signalo 1.0.0 : signalo/jobs.py, signalo/web.py, signalo/worker.py, signalo/db.py ; analyse statique uniquement.

- AWS, S3 Pricing : https://aws.amazon.com/s3/pricing/
- AWS, EFS Pricing : https://aws.amazon.com/efs/pricing/
- AWS, Lifecycle S3 : https://docs.aws.amazon.com/AmazonS3/latest/userguide/intro-lifecycle-rules.html
- AWS, considérations d'expiration : https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-expire-general-considerations.html
- AWS, chiffrement SSE-S3 : https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingServerSideEncryption.html
- AWS, endpoint VPC S3 : https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html
- AWS, Lifecycle EFS : https://docs.aws.amazon.com/efs/latest/ug/lifecycle-management-efs.html
- Relevés indicatifs des tarifs Paris à confirmer : https://costfluent.com/tools/storage/aws/eu-west-3 ; https://cloudcostdb.com/aws/storage/file/standard/
- Signalo 1.0.0 : signalo/storage.py, signalo/web.py, signalo/images.py ; analyse statique uniquement.

- Kit final, project-repository/docs/competences.md et project-repository/README.md (CP2, reproductibilité, destruction contrôlée, secrets).
- HashiCorp, éditions Terraform : https://developer.hashicorp.com/terraform/intro/terraform-editions
- HashiCorp, backend S3 et verrouillage natif : https://developer.hashicorp.com/terraform/language/backend/s3
- HashiCorp, données sensibles : https://developer.hashicorp.com/terraform/language/manage-sensitive-data
- HashiCorp, plan : https://developer.hashicorp.com/terraform/cli/commands/plan
- HashiCorp, verrouillage des dépendances : https://developer.hashicorp.com/terraform/language/files/dependency-lock
- AWS, CloudFormation Pricing : https://aws.amazon.com/cloudformation/pricing/
- AWS, EKS Managed Node Groups : https://docs.aws.amazon.com/eks/latest/userguide/managed-node-groups.html

- Signalo 1.0.0 : README.md (Start Order), signalo/__main__.py, signalo/db.py, signalo/web.py, signalo/worker.py ; analyse statique uniquement.
- Kubernetes, Jobs : https://kubernetes.io/docs/concepts/workloads/controllers/job/
- Kubernetes, Init Containers : https://kubernetes.io/docs/concepts/workloads/pods/init-containers/
- Kubernetes, Deployments : https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
- Kubernetes, Probes : https://kubernetes.io/docs/concepts/workloads/pods/probes/

- Signalo 1.0.0 : signalo/metrics.py, signalo/web.py, signalo/worker.py, README.md, analyse statique.
- AWS, OTel Container Insights : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/container-insights-eks-otel.html
- AWS, add-on et collecte : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/install-CloudWatch-Observability-EKS-addon.html
- AWS, ServiceMonitor et PodMonitor : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/eks-observability-addon-prometheus-monitors.html
- AWS, régions PromQL : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-PromQL.html
- AWS, histogrammes OTel : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/metrics-otel-histograms.html
- AWS, limite histogrammes collecteur Classic : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/ContainerInsights-Prometheus-troubleshooting-EKS.html
- AWS, alarmes PromQL : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarm-promql.html
- AWS, dashboard : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Dashboard-Body-Structure.html
- Terraform provider AWS, alarmes : https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/cloudwatch_metric_alarm.html
- AWS, Synthetics : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Synthetics_Canaries.html
- AWS, tarifs de référence et exemples (US East, à confirmer en région Paris) : https://aws.amazon.com/cloudwatch/pricing/
- Prometheus, stack Helm : https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack
- Fluent Bit, collecte Kubernetes : https://docs.fluentbit.io/manual/installation/downloads/kubernetes
- Relevé EBS Paris : https://aws-pricing.com/eu-west-3.html
- AWS, tarifs OTel : https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-understand-pricing.html

- AWS, ACM tarifs : https://aws.amazon.com/certificate-manager/pricing/
- AWS, ACM DNS et renouvellement : https://docs.aws.amazon.com/acm/latest/userguide/dns-renewal-validation.html
- AWS, EKS ALB : https://docs.aws.amazon.com/eks/latest/userguide/alb-ingress.html
- AWS Load Balancer Controller, IngressGroup et sécurité : https://kubernetes-sigs.github.io/aws-load-balancer-controller/latest/guide/ingress/annotations/
- AWS, règles ALB : https://docs.aws.amazon.com/elasticloadbalancing/latest/application/listener-rules.html
- AWS, health checks ALB : https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html
- AWS, ELB tarifs : https://aws.amazon.com/elasticloadbalancing/pricing/
- Relevés ALB Paris : https://cloudcostdb.com/aws/networking/load-balancers/ ; https://www.mathieukerbel.com/blog/aws-elb
- AWS, IPv4 : https://aws.amazon.com/vpc/pricing/
- AWS, Route 53 tarifs : https://aws.amazon.com/route53/pricing/
- Signalo 1.0.0, signalo/web.py : routes, analyse statique uniquement.
- AWS, fonctionnement des ALB Multi-AZ : https://docs.aws.amazon.com/elasticloadbalancing/latest/application/application-load-balancers.html
- AWS, SLA ELB : https://aws.amazon.com/elasticloadbalancing/sla/

- AWS, conditions des règles ALB et IP source : https://docs.aws.amazon.com/elasticloadbalancing/latest/application/rule-condition-types.html
- RFC 5737, plages IPv4 documentaires : https://www.rfc-editor.org/rfc/rfc5737.html
- AWS WAF, tarification : https://aws.amazon.com/waf/pricing/
- Signalo 1.0.0, signalo/web.py : agent_denied, routes agents et journalisation de changement de statut ; analyse statique uniquement.

- AWS, comparaison Pod Identity et IRSA : https://docs.aws.amazon.com/eks/latest/userguide/service-accounts.html
- AWS, Pod Identity : https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html
- AWS, minimum SDK : https://docs.aws.amazon.com/eks/latest/userguide/pod-id-minimum-sdk.html
- AWS, politique de confiance : https://docs.aws.amazon.com/eks/latest/userguide/pod-id-role.html
- AWS, agent : https://docs.aws.amazon.com/eks/latest/userguide/pod-id-agent-setup.html
- AWS, clusters privés : https://docs.aws.amazon.com/eks/latest/userguide/private-clusters.html
- AWS, permissions S3 : https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html
- AWS, tarifs Pod Identity : https://aws.amazon.com/blogs/aws/amazon-eks-pod-identity-simplifies-iam-permissions-for-applications-on-amazon-eks-clusters/
- AWS, tarifs PrivateLink : https://aws.amazon.com/privatelink/pricing/
- Relevé Paris indicatif à confirmer : https://www.mathieukerbel.com/blog/aws-nat-gateway
- Signalo 1.0.0, requirements.txt, signalo/storage.py, signalo/web.py, signalo/worker.py ; analyse statique uniquement.

- AWS, chiffrement EKS : https://docs.aws.amazon.com/eks/latest/userguide/envelope-encryption.html
- Kubernetes, Secrets : https://kubernetes.io/docs/concepts/configuration/secret/
- Kubernetes, injection et renouvellement : https://kubernetes.io/docs/tasks/inject-data-application/distribute-credentials-secure/
- AWS, tarifs Secrets Manager : https://aws.amazon.com/secrets-manager/pricing/
- AWS, gestion des identifiants maître RDS : https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-secrets-manager.html
- AWS, ElastiCache AUTH : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/auth.html
- HashiCorp, write-only : https://developer.hashicorp.com/terraform/language/manage-sensitive-data/write-only
- Terraform AWS provider, auth_token_wo : https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/elasticache_replication_group.html
- AWS, CloudTrail Secrets Manager : https://docs.aws.amazon.com/secretsmanager/latest/userguide/cloudtrail_log_entries.html
- Signalo 1.0.0, signalo/config.py, signalo/__main__.py, signalo/worker.py, signalo/web.py ; analyse statique uniquement.

- AWS, NAT et disponibilité par AZ : https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-basics.html
- AWS, NAT régional : https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateways-regional.html
- AWS, tarifs VPC : https://aws.amazon.com/vpc/pricing/
- AWS, API EKS privée : https://docs.aws.amazon.com/eks/latest/userguide/cluster-endpoint.html
- AWS, CloudShell VPC : https://docs.aws.amazon.com/cloudshell/latest/userguide/using-cshell-in-vpc.html
- AWS, CloudShell tarifs : https://aws.amazon.com/cloudshell/pricing/
- AWS, NetworkPolicies VPC CNI : https://docs.aws.amazon.com/eks/latest/userguide/cni-network-policy-configure.html
- AWS, sécurité réseau EKS : https://docs.aws.amazon.com/eks/latest/best-practices/network-security.html
- AWS, gateway S3 : https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html
- Relevé tarifaire Paris indicatif à confirmer : https://audit.aws.silamir.com/fr/ressources/cout-nat-gateway-aws ; https://natiffy.com/nat-gateway-pricing/

- AWS, M6i : https://aws.amazon.com/ec2/instance-types/m6i/
- AWS, EKS groupes de nœuds gérés : https://docs.aws.amazon.com/eks/latest/userguide/managed-node-groups.html
- AWS, création et scaling d’un groupe : https://docs.aws.amazon.com/eks/latest/userguide/create-managed-node-group.html
- AWS, réparation nœuds : https://docs.aws.amazon.com/eks/latest/userguide/node-repair.html
- AWS, mises à jour de groupes : https://docs.aws.amazon.com/eks/latest/userguide/managed-node-update-behavior.html
- AWS, launch templates : https://docs.aws.amazon.com/eks/latest/userguide/launch-templates.html
- Kubernetes, requests et limits : https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/
- Kubernetes, quotas : https://kubernetes.io/docs/concepts/policy/resource-quotas/
- Kubernetes, priorités : https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/
- Kubernetes, topology spread et PDB : https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/ ; https://kubernetes.io/docs/concepts/workloads/pods/disruptions/
- Relevé tarifaire Paris indicatif à confirmer : https://instances.usage.ai/aws/ec2/m6i.large ; https://costfluent.com/tools/instances/aws/m6i.large
- Signalo 1.0.0, README.md, processes, ports, recommandations de réplication ; analyse statique uniquement.

- GitHub, environnements et required reviewers : https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- AWS, runners GitHub Actions CodeBuild : https://docs.aws.amazon.com/codebuild/latest/userguide/action-runner-overview.html
- AWS, RDS PITR : https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html
- AWS, RDS allocation stockage backups : https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html
- AWS, ElastiCache snapshots : https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/backups.html
- AWS, prix ElastiCache backups : https://aws.amazon.com/elasticache/pricing/
- AWS, S3 versioning : https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html
- AWS, S3 expiration versions et marqueurs : https://docs.aws.amazon.com/AmazonS3/latest/userguide/intro-lifecycle-rules.html
- AWS, Lambda et Scheduler : https://aws.amazon.com/lambda/pricing/ ; https://aws.amazon.com/eventbridge/pricing/
- Signalo 1.0.0, signalo/jobs.py, signalo/db.py, signalo/worker.py, signalo/migrations/001_initial.sql : analyse statique uniquement.

- AWS, CloudTrail fonctionnement, intégrité et première copie : https://docs.aws.amazon.com/awscloudtrail/latest/userguide/how-cloudtrail-works.html
- AWS, CloudTrail tarification : https://aws.amazon.com/cloudtrail/pricing/
- AWS, CloudTrail historique : https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events-console.html
- AWS, sélecteurs avancés : https://docs.aws.amazon.com/awscloudtrail/latest/userguide/filtering-data-events.html
- AWS, EKS control plane logging : https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html
- AWS, EKS auditing et politique : https://docs.aws.amazon.com/eks/latest/best-practices/auditing-and-logging.html
- AWS, CloudWatch tarification : https://aws.amazon.com/cloudwatch/pricing/
- Signalo 1.0.0, signalo/web.py : analyse statique des routes agents et statut.

- AWS, CodePipeline prix : https://aws.amazon.com/codepipeline/pricing/
- AWS, CodePipeline validation manuelle : https://docs.aws.amazon.com/codepipeline/latest/userguide/approvals.html
- AWS, CodePipeline modes et verrou stage : https://docs.aws.amazon.com/codepipeline/latest/userguide/concepts-how-it-works.html
- AWS, CodeConnections GitHub : https://docs.aws.amazon.com/codepipeline/latest/userguide/connections-github.html
- AWS, CodeBuild VPC et prix : https://docs.aws.amazon.com/codebuild/latest/userguide/vpc-support.html ; https://aws.amazon.com/codebuild/pricing/
- AWS, runners CodeBuild GitHub Actions : https://docs.aws.amazon.com/codebuild/latest/userguide/action-runner-overview.html
- AWS, ECR prix et immutabilité : https://aws.amazon.com/ecr/pricing/ ; https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html
- GitHub, environnements et approbations : https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- GitHub, prix plans et runners : https://github.com/pricing ; https://docs.github.com/en/billing/reference/actions-runner-pricing

- AWS, Free Tier et choix de compte : https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html ; https://aws.amazon.com/free/free-tier-faqs/

### Amendement du 14/12/2026 — Promotion et approbation en production

**Contexte :**

La CI pedagogique repose sur GitHub Actions, OIDC,
un bucket S3 prive et un registre ECR immuable.

Le deploiement et la recette automatises reposent
sur CodeBuild avec acces prive au cluster EKS.

L'issue S2-02 reste ouverte jusqu'a la validation
reelle des scenarios complementaires. Ces controles
seront mutualises avec S2-03 lors du prochain
redemarrage de l'infrastructure.

**Decisions validees :**

| ID | Decision |
|---|---|
| S2-03-D01 | CodePipeline V2 en mode QUEUED. |
| S2-03-D02 | Artefact de deploiement S3 versionne pour la demonstration pedagogique. |
| S2-03-D03 | Recette, approbation et production dans un meme stage Release. |
| S2-03-D04 | Promotion liee au digest exact et aux preuves de recette reussie. |
| S2-03-D05 | Approbation manuelle native CodePipeline avec identite IAM dediee. |
| S2-03-D06 | Roles et projets CodeBuild distincts pour test et prod. |
| S2-03-D07 | Aucune promotion des livraisons training. |
| S2-03-D08 | Conservation des preuves de livraison, approbation et audit. |

**Architecture pedagogique :**

1. GitHub Actions construit, teste et analyse l'image.
2. Une livraison conforme est publiee dans ECR.
3. Le descripteur standard identifie la livraison.
4. CodePipeline charge un artefact de deploiement
   versionne et identifie par son empreinte.
5. CodeBuild execute la migration, le deploiement
   et les tests fonctionnels dans le namespace test.
6. La preuve de recette identifie l'execution,
   le commit, le digest et les resultats.
7. Une personne habilitee approuve la livraison.
8. CodeBuild deploie le meme digest en production.
9. Les resultats et journaux sont conserves.

**Conditions de securite :**

- Aucun rebuild entre recette et production.
- Aucun tag mutable utilise pour le deploiement.
- Controle de provenance et d'integrite des artefacts.
- Artefacts de deploiement publies uniquement
  par une identite autorisee.
- Buildspec de production controle par Terraform.
- Verification des preuves de recette et des
  metadonnees d'execution AWS.
- Approbation liee a une execution et un digest precis.
- Blocage en cas de preuve absente ou incoherente.
- Blocage en cas d'echec de migration, de deploiement,
  de recette ou d'analyse de securite.
- Aucun acces de la CI GitHub aux workloads EKS.
- Aucun droit d'approbation ou de deploiement prod
  accorde au role de recette.
- Interdiction des chemins de deploiement directs
  non autorises et des substitutions de buildspec.
- Verification de l'isolation test/prod.
- Activation de l'audit avant le premier deploiement
  en production, conformement a D-16.

**Gestion des couts :**

L'implementation et les tests hors ligne sont
prioritaires avant le provisionnement.

Les validations reelles S2-02 et S2-03 seront
regroupees dans une meme session AWS.

Le choix cible D-14 avec CodeConnections, CodePipeline
et CodeBuild demeure inchange.

L'estimation financiere client n'est pas modifiee
a ce stade. Sa coherence sera verifiee avant
le provisionnement des ressources de production.

**Limites :**

La separation des roles IAM peut etre demontree
avec un seul candidat, sans pour autant constituer
une approbation humaine independante a deux personnes.

La version 1.0.0 training reste interdite en production.

La demonstration positive de promotion necessite
une version conforme aux controles de securite.

Les decisions ci-dessus sont validees en conception.
Leur implementation et leur validation restent a realiser.
