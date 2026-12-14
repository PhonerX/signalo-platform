# Configuration Kubernetes de production

## 1. Objectifs

La configuration Kubernetes de production de Signalo
repose sur le cluster EKS partage signalo-eks.

Les environnements de recette et de production utilisent
des namespaces, des secrets, des identites applicatives
et des ressources de donnees distincts.

References : S2-03, D-10, D-11, D-13 et D-14.

## 2. Organisation des manifests

La base applicative commune est conservee sans modification.

Les overlays de production sont disponibles dans :

    k8s/app/overlays/prod/workloads/
    k8s/app/overlays/prod/migration/

Kustomize permet de reutiliser la configuration commune
tout en appliquant les specificites de production.

La configuration de recette reste inchangee.

## 3. Disponibilite applicative

La production comporte :

- Deux replicas web.
- Deux replicas worker.
- Deux PodDisruptionBudgets.
- Une priorite Kubernetes signalo-prod.

Les contraintes de repartition utilisent :

- kubernetes.io/hostname
- topology.kubernetes.io/zone
- maxSkew: 1
- whenUnsatisfiable: ScheduleAnyway

La repartition sur plusieurs noeuds et zones est privilegiee.

Le mode ScheduleAnyway permet de maintenir la possibilite
de planifier les pods sur un noeud restant lorsque la
capacite disponible le permet.

Il ne garantit pas une repartition stricte.

Chaque PodDisruptionBudget impose minAvailable: 1
pour les interruptions volontaires.

Ces budgets ne protegent pas contre toutes les pannes
involontaires.

## 4. Mises a jour progressives

Les deployments utilisent la strategie RollingUpdate :

    maxUnavailable: 0
    maxSurge: 1
    minReadySeconds: 10
    progressDeadlineSeconds: 300

Le deploiement doit etre interrompu en cas d'echec
ou de depassement du delai autorise.

Les sondes de demarrage, de disponibilite et de vitalite
sont conservees depuis la base applicative.

Pour le worker, les sondes utilisent le point de terminaison
de metriques. Elles ne constituent pas une preuve autonome
du traitement effectif des taches.

La compatibilite des versions applicatives et du schema
PostgreSQL doit etre verifiee avant une mise a jour.

## 5. Ressources et quotas

Ressources par conteneur :

| Composant | CPU demande | CPU limite | Memoire demandee | Memoire limite |
|-----------|-------------|------------|------------------|----------------|
| Web       | 200m        | 500m       | 256Mi            | 512Mi          |
| Worker    | 100m        | 500m       | 256Mi            | 512Mi          |
| Migration | 100m        | 250m       | 256Mi            | 512Mi          |

Allocation nominale :

- 4 pods.
- CPU demande : 600m.
- CPU limite : 2000m.
- Memoire demandee : 1024Mi.
- Memoire limite : 2048Mi.

Scenario avec deux rolling updates et une migration :

- 7 pods.
- CPU demande : 1000m.
- CPU limite : 3250m.
- Memoire demandee : 1792Mi.
- Memoire limite : 3584Mi.

Quotas du namespace prod :

- 12 pods.
- CPU demande : 2000m.
- CPU limite : 5000m.
- Memoire demandee : 5120Mi.
- Memoire limite : 10240Mi.

Les deux scenarios calcules respectent les quotas.

Les pods en cours de terminaison, les autres jobs
et les composants de supervision ne sont pas inclus
dans ces calculs.

La capacite reelle des noeuds doit etre mesuree.

## 6. Configuration applicative

La configuration de production utilise :

    SIGNALO_ENV: prod
    STORAGE_BACKEND: s3
    AWS_REGION: eu-west-3
    MAX_PHOTO_MB: "8"
    LOG_LEVEL: INFO
    WORKER_METRICS_PORT: "9101"

Le nom du bucket S3 est fourni lors du rendu des manifests.

Le placeholder REPLACE_WITH_PROD_BUCKET ne doit jamais
etre present dans un manifest de livraison final.

Les services web et worker restent de type ClusterIP.

L'exposition HTTPS sera assuree par le point d'entree
ALB autorise.

## 7. Identites et secrets

ServiceAccounts de production :

- signalo-web
- signalo-worker
- signalo-migrate

Le montage automatique du jeton Kubernetes est desactive.

Les identites AWS applicatives web et worker utilisent
les associations EKS Pod Identity configurees par Terraform.

Les secrets Kubernetes sont propres au namespace prod.

| Composant | Secrets references |
|-----------|--------------------|
| Web       | db-app, redis, agent-password |
| Worker    | db-app, redis |
| Migration | db-migrate |

Le secret de migration n'est jamais fourni aux deployments
web et worker.

Les valeurs des secrets ne sont pas integrees aux manifests
du depot Git.

La synchronisation des secrets est une operation administrative
distincte de la generation des manifests.

## 8. Securite des conteneurs

Les protections existantes sont conservees :

- Execution non-root.
- UID et GID 10001.
- Profil seccomp RuntimeDefault.
- Elevation de privileges interdite.
- Systeme de fichiers racine en lecture seule.
- Suppression des capacites Linux.
- Montage du certificat CA RDS en lecture seule.
- Volumes temporaires de taille limitee.

Le namespace prod utilise Pod Security Admission
avec le niveau restricted.

## 9. Migration PostgreSQL

La migration est executee dans un Job Kubernetes distinct.

Parametres :

    completions: 1
    parallelism: 1
    backoffLimit: 0
    activeDeadlineSeconds: 300
    restartPolicy: Never

La relance automatique est desactivee afin de ne pas
relancer sans controle une migration potentiellement
partiellement appliquee.

Le Job utilise exclusivement le secret db-migrate.

La commande applicative est :

    python -m signalo migrate

Le Job doit utiliser le meme digest que les workloads.

L'execution avec un seul pod souhaite ne garantit pas
une execution exactement une fois.

La chaine de livraison doit controler les migrations
concurrentes, les echecs et la compatibilite du schema.

Les privileges PostgreSQL effectifs doivent etre valides
avant toute migration de production.

## 10. Isolation reseau

Sept NetworkPolicies sont configurees en production :

- default-deny
- allow-dns
- allow-postgres
- allow-redis
- allow-s3
- allow-pod-identity
- allow-alb-web

Flux autorises :

| Source | Destination | Port |
|--------|-------------|------|
| Pods prod | DNS du cluster | TCP/UDP 53 |
| Web, worker, migration | Sous-reseaux de donnees prod | TCP 5432 |
| Web, worker | Sous-reseaux de donnees prod | TCP 6379 |
| Web, worker | Plages S3 Paris | TCP 443 |
| Web, worker | Agent Pod Identity | TCP 80 |
| Sous-reseaux ALB | Pods web prod | TCP 8000 |

Sous-reseaux de donnees :

    Recette : 10.20.64.0/24 et 10.20.65.0/24
    Production : 10.20.66.0/24 et 10.20.67.0/24

Sous-reseaux autorises par allow-alb-web :

    10.20.0.0/24
    10.20.1.0/24

La politique ingress ALB doit etre completee par
la restriction des groupes de securite AWS.

Le mode de ciblage ALB et les adresses sources effectives
doivent etre verifies lors des essais reels.

La politique S3 autorise des plages IP de service,
et non un bucket particulier.

La restriction au bucket de production releve des
autorisations IAM et des politiques S3.

Les plages IP S3 doivent etre controlees avant les essais.

Les politiques reseau ne constituent pas une frontiere
de securite suffisante face a une identite autorisee
a creer arbitrairement des pods ou des workloads.

Les autorisations Kubernetes et IAM doivent donc etre
limitees et controlees independamment.

## 11. Generation des manifests

Commande :

    scripts/render-signalo-prod.sh \
        "$ECR_URL" \
        "$PROD_BUCKET" \
        "$IMAGE_DIGEST" \
        "$OUTPUT_DIR"

Le repertoire de sortie doit etre nouveau.

Le generateur controle notamment :

- Le format de l'URL ECR.
- La region eu-west-3.
- Le nom du depot signalo.
- Le format du digest SHA-256.
- La convention de nommage du bucket de production.
- Le namespace prod.
- L'inventaire exact des ressources.
- L'identite des conteneurs.
- La priorite des pods.
- Le nombre de replicas.
- L'absence de parametres non resolus.

Les fichiers produits sont :

    migration.yaml
    workloads.yaml

Permissions :

- Repertoire : 700.
- Fichiers : 600.

Les trois conteneurs utilisent la meme reference ECR
immuable par digest.

Le rendu est local et deterministe.

Le generateur ne verifie pas a lui seul :

- La propriete du compte AWS.
- L'existence effective de l'image.
- La provenance de l'image.
- La propriete du bucket.
- Le resultat des analyses de securite.
- La validation de recette.
- L'approbation de production.

Ces controles relevent de la chaine de livraison autorisee.

## 12. Tests automatises

Suite de regression :

    python3 -m unittest discover \
        -s scripts \
        -p 'test_prod_kubernetes.py' \
        -v

Resultats :

- 34 tests automatises reussis.
- Rendu Kustomize reel hors ligne.
- Generation nominale conforme.
- Rejets des parametres invalides conformes.
- Configuration de recette conservee.
- Syntaxe Bash valide.

Total cumule des tests B.5, B.6 et C :

    215 + 84 + 34 = 333 tests distincts.

## 13. Limites et validations restantes

Les controles realises sont structurels et hors ligne.

Restent a valider :

- Admission Kubernetes reelle.
- Repartition effective des replicas.
- Capacite des noeuds.
- Disponibilite pendant un rolling update.
- Gestion de la concurrence des workers.
- Comportement des migrations PostgreSQL.
- Application effective des privileges PostgreSQL.
- Acces ALB et restrictions HTTPS.
- Application effective des NetworkPolicies.
- Acces S3 par Pod Identity.
- Refus des acces inter-environnements.
- Autorisations de deploiement RBAC.
- Synchronisation effective des secrets.
- Promotion du digest valide et approuve.

Les droits RBAC necessaires aux ConfigMaps, Services
et PodDisruptionBudgets seront completes dans la section D.

L'objectif de disponibilite de 99,5 % n'est pas demontre
par ces seuls controles.

Aucune infrastructure AWS n'a ete reactivee
pendant la preparation de cette configuration.
