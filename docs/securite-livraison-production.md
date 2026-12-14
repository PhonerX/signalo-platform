# Securisation de la livraison de production

## 1. Objectif

La livraison de production Signalo repose sur le principe du
moindre privilege, la separation des responsabilites et la
validation explicite des versions autorisees.

Les identites de recette et de production sont distinctes.
Une livraison de formation ne peut pas etre promue en production.

Cette configuration est preparee dans le cadre de S2-03.

## 2. Identite IAM de production

Le projet CodeBuild signalo-cd-prod utilise un role IAM dedie.

La politique de confiance est limitee au service CodeBuild,
au compte AWS concerne et au projet de production exact.

La politique de permissions autorise notamment :

- La lecture des descripteurs de livraison valides.
- La verification des images du registre ECR Signalo.
- La decouverte du cluster EKS Signalo.
- La gestion limitee des interfaces reseau necessaires.
- L'ecriture dans les journaux de livraison production.

La lecture des descripteurs de formation fait l'objet
d'un refus explicite.

Le role ne dispose pas de permissions de publication d'images,
de lecture des secrets applicatifs, de lecture des photos,
de modification IAM ou d'administration du pipeline.

Les permissions relatives aux artefacts definitifs seront
completees lors de l'integration du pipeline de production.

## 3. Autorisations Kubernetes

Une entree d'acces EKS associe le role IAM de production
au groupe Kubernetes signalo-deploy-prod.

Les autorisations sont limitees au namespace prod.

Le deployeur peut creer les ressources applicatives necessaires
et modifier les ressources explicitement autorisees.

Il ne peut pas lire les secrets, executer des commandes dans
les pods, modifier les identites applicatives, administrer
les politiques reseau ou modifier les autorisations RBAC.

Les identites de synchronisation des secrets sont distinctes
des identites de deploiement.

## 4. Politiques d'admission

Cinq politiques ValidatingAdmissionPolicy protegent :

- Les Deployments.
- Les Jobs de migration.
- Les Services.
- Les ConfigMaps.
- Les PodDisruptionBudgets.

Les politiques utilisent failurePolicy: Fail.
Les bindings appliquent les actions Deny et Audit.

Le parametre signalo-release-authorization definit notamment
l'image exacte autorisee et le bucket S3 de production.

Le deployeur peut lire ce parametre mais ne peut pas le modifier
ni le supprimer.

L'absence du parametre bloque les operations concernees.

La publication du parametre est reservee a une identite
de confiance, distincte du deployeur, dont l'integration
sera completee avec le pipeline de production.

Les controles couvrent egalement les identites applicatives,
les references de secrets, les commandes, les volumes,
les annotations, les ressources et le placement des workloads.

## 5. Isolation reseau CodeBuild

Deux sous-reseaux prives sont reserves au deploiement production :

- 10.20.68.0/27.
- 10.20.68.32/27.

Ils disposent de tables de routage distinctes sans route
par defaut vers Internet.

Les flux HTTPS sont limites aux destinations suivantes :

- API Kubernetes privee.
- Endpoint S3 regional.
- Endpoints prives des API AWS necessaires.

Quatre endpoints interface sont prepares pour ECR API,
EKS API, STS et CloudWatch Logs.

Le DNS prive global des endpoints interface est desactive
afin de ne pas modifier la resolution DNS des autres clients
du VPC.

Les adresses des endpoints devront etre utilisees explicitement
lorsque necessaire par le pipeline de production.

Aucune passerelle NAT supplementaire n'est necessaire.

## 6. Disponibilite et couts

Les endpoints interface utilisent une seule zone de disponibilite
par defaut pour limiter les couts.

Le mode multi-AZ reste configurable.

Cette decision concerne le plan de livraison et non la
disponibilite des workloads applicatifs deja en execution.

Une indisponibilite de la zone hebergeant les endpoints peut
interrompre une livraison sans interrompre directement le
service applicatif existant.

La compatibilite avec les objectifs de reprise et le budget
global devra etre confirmee avant la validation finale.

## 7. Validation

Les controles deja effectues comprennent :

- 34 tests structurels IAM.
- 46 tests structurels RBAC.
- 34 tests Kubernetes.
- 43 simulations natives IAM.
- Validation des deux politiques IAM par AWS Access Analyzer.
- Validation Terraform hors ligne.
- Tests admission sur un cluster Kubernetes temporaire kind.

Les scenarios IAM simulent des identifiants fictifs et ne
constituent pas une validation des permissions effectives
du role deploye.

Les cinq politiques admission comportent 160 expressions CEL.

La validation sur un cluster Kubernetes temporaire a confirme
67 scenarios admission et trois controles RBAC supplementaires.

Les 70 controles ont reussi lors de l'execution GitHub Actions
49335213801, associee au commit 2a50f91.

Les 18 suites permanentes de non-regression couvrent
316 scenarios de reference et ont ete validees localement.

Le registre des preuves conserve les empreintes SHA256
des journaux et les references des executions CI.

## 8. Limites et validations restantes

Les controles suivants restent necessaires avant toute
livraison effective de production :

- Validation des permissions IAM deployees.
- Creation et suppression effectives des interfaces CodeBuild.
- Verification des communications privees.
- Verification de la recuperation des artefacts et des journaux.
- Verification des mutations et des valeurs par defaut sur EKS.
- Validation des autorisations RBAC effectives.
- Publication controlee du parametre de livraison.
- Verification de l'approbation manuelle et du digest promu.
- Verification de l'isolation des livraisons de formation.
- Validation des politiques S3 et des endpoints.
- Evaluation des communications DNS residuelles.
- Consolidation du cout mensuel de la solution.

L'utilisation d'un groupe de securite ne constitue pas un
filtrage complet des communications DNS vers le resoluteur VPC.

Les controles admission valident les scenarios identifies
mais ne constituent pas une preuve d'absence de toute
possibilite de contournement.

Aucune livraison reelle de production n'est declaree validee
a ce stade.
