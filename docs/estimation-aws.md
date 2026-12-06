# Estimation des coûts AWS — Signalo / Valombre Agglomération

**Version 1.0 — 06/12/2026** · Phase : conception, tâche 4 · Référence : cahier des charges v1.0, décisions D-01 à D-16 et schéma `signalo-architecture.drawio`.

## 1. Synthèse et lien officiel

**Estimation AWS Pricing Calculator :** [Signalo — Valombre | Paris — test + production](https://calculator.aws/#/estimate?id=df61ff648f0f5c81657636537570ba87ec2a8e17) (sauvegardée le 06/12/2026 ; lien ouvert et total vérifié). Le lien public est lisible par toute personne qui le détient ; expiration annoncée après un an. Aucun secret ni identifiant de compte n'y figure. Exports officiels associés : `signalo-aws-calculator.pdf` et `signalo-aws-calculator.csv`.

| Indicateur | Mensuel HT | Annuel HT (12 mois) |
| --- | ---: | ---: |
| AWS Pricing Calculator (hors compléments) | 541,01 € | 6 492,07 € |
| Compléments et réserves | 119,33 € | 1 432,00 € |
| **Scénario prudent : capacité de 3 nœuds toute l'année** | **660,34 €** | **7 924,07 €** |
| Scénario nominal : 2 nœuds toute l'année, mêmes enveloppes | 582,07 € | 6 984,82 € |
| Plafond du client | 700,00 € | 8 400,00 € |
| **Marge du scénario prudent** | **39,66 €** | **475,93 €** |
| Marge du scénario nominal | 117,93 € | 1 415,18 € |

Le calculateur affiche 584,34 USD/mois, 0,00 USD de coût initial, 7 012,08 USD sur douze mois. Cette estimation n'est pas le coût complet : elle est complétée par les postes non représentables dans l'interface, les réintégrations prudentes des quotas gratuits et les réserves prévues. Le total prudent inclut le troisième nœud EKS avec son disque pendant un mois entier ; ce nœud n'est pas censé être permanent dans le scénario nominal. Le total reste strictement inférieur à 700 €/mois HT dans les hypothèses retenues ; ce n'est ni un devis contractuel, ni une garantie de consommation. Le plafond est interprété HT comme dans nos estimations antérieures ; faire confirmer le périmètre et la fiscalité par le commanditaire (si le plafond était TTC, revoir le dimensionnement et le budget).

## 2. Périmètre et hypothèses

- Région AWS Europe (Paris), `eu-west-3`, deux zones de disponibilité. Plateforme de recette (TEST) et production (PROD) en fonctionnement continu, 730 h/mois ; prix à la demande, support EKS standard, aucun engagement de durée.
- Conversion commune : 1 EUR = 1,0801 USD (taux de travail de la BCE du 04/12/2026, repris des décisions ; dernière date ouvrée avant l'estimation). Montant EUR = montant USD / 1,0801. Arrondis à deux décimales en présentation ; les totaux sont calculés avant arrondi à partir du total de synthèse du calculateur. Le CSV fournit parfois des décimales supplémentaires et décompose la ligne réseau en deux sous-lignes, d'où de faibles écarts de somme. Le cours de change sera à actualiser avant provisionnement.
- Aucun crédit promotionnel AWS, aucune remise d'engagement, aucune licence GitHub payante ; lorsque des quotas gratuits sont automatiquement appliqués par le calculateur, ils sont compensés dans les enveloppes. Les allocations normales incluses dans un service (p. ex. première copie CloudTrail ou volume de backup RDS inclus) ne sont pas assimilées à un crédit promotionnel.
- Charge de référence : 1 500 nouveaux signalements/mois, 900 en 48 h lors d'un pic, 60 % comportant une photo moyenne de 2,5 Mo, 35 agents. Les volumes, durées et fréquences de facturation ci-dessous sont des hypothèses budgétaires non mesurées. Vérifier en recette (charge, coûts, sauvegardes, temps de réponse et disponibilité).
- Séparation des données/secrets de recette et production ; cluster EKS, ALB, registre, réseau et supervision mutualisés, PostgreSQL, Redis et buckets photos distincts. Etat Terraform, artefacts CI, artefacts de canaries et archives d'audit séparés logiquement des données métier.

## 3. Rapprochement par composant et décision

| Décision / composant | Calculateur USD/mois | Calculateur €/mois | Complément €/mois | Budget €/mois |
| --- | ---: | ---: | ---: | ---: |
| D-01 — Cluster EKS partagé | 73,00 | 67,59 | 0,00 | 67,59 |
| D-13 — EC2 + EBS, 2 permanents + 1 de réserve | 253,63 | 234,82 | 0,00 | 234,82 |
| D-02 — RDS PostgreSQL (hors excédent backups D-15) | 86,82 | 80,38 | 0,00 | 80,38 |
| D-03 — ElastiCache Redis OSS (hors snapshots D-15) | 39,42 | 36,50 | 0,00 | 36,50 |
| D-04 — S3 photos courantes | 7,62 | 7,05 | 0,00 | 7,05 |
| D-08/D-09 — ALB, DNS, IPv4 ALB, ACM, filtrage | 33,25 | 30,78 | 1,67 | 32,45 |
| D-10 — EKS Auth, S3 Gateway Endpoint | 16,07 | 14,88 | 0,00 | 14,88 |
| D-11 — Secrets Manager | 4,01 | 3,71 | 0,00 | 3,71 |
| D-12 — VPC, IP NAT, transferts, 2 NAT zonales | 10,10 | 9,35 | 68,75 | 78,10 |
| D-07 — Supervision | 44,02 | 40,76 | 34,24 | 75,00 |
| D-14 — CI/CD et ECR (hors NAT déjà D-12) | 8,58 | 7,94 | 6,81 | 14,75 |
| D-15 — Sauvegardes et récupération | 1,36 | 1,26 | 3,74 | 5,00 |
| D-16 — Audit | 6,38 | 5,91 | 4,09 | 10,00 |
| D-05 — Backend Terraform | 0,08 | 0,07 | 0,03 | 0,10 |
| D-06 — Job Kubernetes de migration (capacité EKS existante) | 0,00 | 0,00 | 0,00 | 0,00 |
| **Total prudent (avant arrondi des lignes)** | **584,34** | **541,01** | **119,33** | **660,34** |

Notes : D-09 mobilise les règles ALB et l'authentification existante, sans WAF additionnel. D-12 inclut déjà 5 Go de NAT attribuables à D-14 ; la provision CI/CD de 15 € est donc réduite de 0,25 € dans le rapprochement. L'excédent RDS 10 Go (1,00 USD) figure dans la ligne RDS prod du calculateur mais est affecté à D-15 dans le tableau. La version S3 non courante (0,24 USD) appartient à D-15. Les montants affichés par ligne, arrondis, peuvent différer de 0,01 € des totaux. 

## 4. Paramètres des lignes du calculateur

| Description / décision | Paramètres principaux | USD/mois |
| --- | --- | ---: |
| D-01 — EKS | 1 cluster, support standard, 730 h, 0 nœuds hybrides | 73,00 |
| D-13 — EC2/EBS permanents | 2 m6i.large Linux x86 à la demande, 30 Go gp3/nœud, 3 000 IOPS et 125 Mo/s | 169,09 |
| D-13 — EC2/EBS réserve | 1 m6i.large + 30 Go gp3, mois entier | 84,54 |
| D-02 — RDS recette | db.t4g.small PostgreSQL Single-AZ, 20 Go gp3, sauvegardes 7 j | 28,94 |
| D-02/D-15 — RDS production | db.t4g.small Multi-AZ, 20 Go gp3, sauvegardes 7 j + 10 Go au-delà de l'allocation | 58,88 |
| D-03 — Redis recette | 1 cache.t4g.micro Redis OSS | 13,14 |
| D-03 — Redis production | 2 cache.t4g.micro Redis OSS (primaire et réplique) | 26,28 |
| D-04 — S3 photos recette | S3 Standard, 5 Go, 350 000 opérations PUT/COPY/POST/LIST, 20 000 GET | 1,98 |
| D-04 — S3 photos production | S3 Standard, 90 Go à trois ans, 650 000 opérations PUT/COPY/POST/LIST, 80 000 GET | 5,64 |
| D-15 — Versions photos | S3 Standard, 10 Go de versions non courantes | 0,24 |
| D-08 — ALB | 1 ALB, deux AZ, 1 LCU moyenne budgétée | 25,45 |
| D-08 — Route 53 | 1 zone publique, 2 alias ALB | 0,50 |
| D-08 — IPv4 ALB | 2 adresses publiques en service | 7,30 |
| D-08 — ACM | Certificat public non exportable, deux noms DNS, aucun export | 0,00 |
| D-12 — IPv4 NAT et transferts | 2 IP publiques NAT, 50 Go inter-AZ facturés aux deux extrémités, 20 Go sortants Internet | 10,10 |
| D-10 — PrivateLink | 1 interface endpoint EKS Auth, 2 AZ/ENI, 1 Go traité ; Gateway S3 sans coût d'endpoint | 16,07 |
| D-11 — Secrets Manager | 10 secrets (5 par env.) sur un mois, 1 000 appels | 4,01 |
| D-07 — CloudWatch | 12,628 Go logs (10 applicatifs + 2,628 canaries), 20 Go scannés, 6 métriques classiques, 20 alarmes standard, 2 dashboards, 17 520 exécutions canaries | 37,67 |
| D-07 — Lambda canaries | 17 520 exécutions, 20 s, 1 Gio, x86, hors Free Tier | 5,84 |
| D-07 — Artefacts canaries S3 | 17,52 Go, 17 520 PUT, 30 j | 0,51 |
| D-07 — SNS | 1 000 publications et 1 000 e-mails/mois | 0,00 |
| D-14 — CodeBuild build | Linux x86 general1.medium, 20 × 15 min à 0,01 USD/min | 3,00 |
| D-14 — CodeBuild TEST et PROD | Linux x86 general1.small, 40 × 10 min à 0,005 USD/min | 2,00 |
| D-14 — CodePipeline | V2, 720 minutes, 100 minutes automatiquement gratuites, attente d'approbation exclue | 1,24 |
| D-14 — ECR | 10 Go privé, scan basique, pas de transfert interrégional | 1,00 |
| D-14 — S3 artefacts pipeline | 5 Go, 1 000 PUT/LIST et 1 000 GET/mois | 0,13 |
| D-14 — CloudWatch CI | 2 Go de logs CodeBuild, rétention 30 j | 1,21 |
| D-16 — CloudTrail | 1 copie gestion, 100 000 événements de données S3 ciblés, pas de Lake/Insights | 0,10 |
| D-16 — S3 audit | 3 Go, 10 000 PUT/LIST, 1 000 GET | 0,13 |
| D-16 — CloudWatch audit | 10 Go logs contrôle EKS, 20 Go scannés ; l'interface n'évalue qu'un mois de stockage compressé | 6,15 |
| D-05 — S3 état Terraform | 1 Go, 10 000 PUT/LIST, 10 000 GET | 0,08 |
| D-15 — Lambda purge | 60 exécutions de 60 s à 1 Gio, x86 hors Free Tier | 0,06 |
| D-15 — Lambda contrôle PITR | 2 920 exécutions de 10 s à 128 Mio, x86 hors Free Tier | 0,06 |
| D-15 — EventBridge Scheduler | 2 980 invocations/mois (quota gratuit appliqué par l'interface) | 0,00 |
| **Synthèse du calculateur** | 34 entrées (35 sous-lignes dans le CSV), Europe (Paris) | **584,34** |

ALB : l'hypothèse d'une LCU moyenne sert à réserver un coût de capacité ; le paramètre de trafic du calculateur est un proxy, pas une prévision de trafic de 730 Go réels. Les volumes photo comprennent la rétention à trois ans et une marge pour objets/miniatures et requêtes. Les opérations au tarif PUT/LIST sont volontairement majorées. Les nœuds EC2 et bases sont estimés à fonctionnement continu. Support EKS standard : prévoir mise à niveau régulière pour éviter le coût du support étendu ; vérifier également les versions RDS/Redis prises en charge.

## 5. Coûts complémentaires et limites de l'interface

### D-08 — Domaine DNS : 1,67 €/mois

Provision hors calculateur de 20 €/an à répartir sur 12 mois ; extension et prix à confirmer, aucun domaine acheté. La zone Route 53 et les IPv4 ALB sont déjà chiffrées ; certificat ACM public non exportable sans coût incrémental. 

### D-12 — NAT zonales : 68,75 €/mois

L'interface VPC a affiché les calculs des NAT zonales, mais la validation exige aussi des champs de NAT régionales (nombre non nul et données traitées), qui ne correspondent pas au schéma retenu. Aucun NAT régional n'est prévu. Ne pas ajouter de ressources fictives au calculateur pour contourner cette validation ; chiffrer les NAT zonales en complément de l'export :

- 2 × 730 h × 0,05 USD/h = 73,00 USD/mois.
- 25 Go au total (12,5 Go par NAT, dont 5 Go CI/CD) × 0,05 USD/Go = 1,25 USD ; l'interface arrondit à 0,63 USD par NAT, soit 1,26 USD.
- Total affiché du calcul NAT zonales : 74,26 USD = 68,75 €.
- Les 2 IPv4 publiques NAT (7,30 USD) et transferts (2,80 USD, dont 1,00 USD inter-AZ et 1,80 USD Internet) restent dans le calculateur. Aucun double comptage avec les IP ALB ni D-14. VPC, sous-réseaux, routes et Internet Gateway sans coût horaire propre dans ce scénario. S3 utilise son Gateway Endpoint, évitant le traitement NAT de ce trafic.

### D-07 — Supervision : complément 34,24 €/mois

| Élément hors calculateur | Formule | USD/mois |
| --- | --- | ---: |
| Container Insights OTel | 100 Go × 0,08 | 8,00 |
| OTel applicatif | 20 Go × 0,50 | 10,00 |
| PromQL | 438 millions d'échantillons × 0,01 / million | 4,38 |
| Dashboards | 2 × 3,00 (quota gratuit appliqué à l'interface) | 6,00 |
| Canaries | 100 exécutions gratuites × 0,0015 (Paris) | 0,15 |
| Stockage logs | Provision prudente sans compression, (12,628 - 1,894) Go × 0,0315 | 0,34 |
| SNS | 1 000 appels et 1 000 e-mails au tarif hors quota | 0,02 |
| **Compléments techniques** | | **28,89** |

44,02 USD dans l'outil + 28,89 USD hors outil = 72,91 USD, soit 67,50 €. Réserve ≈ 7,50 € pour atteindre 75 €. Les prix OTel/PromQL retenus proviennent du barème public CloudWatch, dont les champs ne sont pas exposés dans ce formulaire ; confirmer le tarif effectif Paris et la disponibilité lors de l'implémentation. Mesurer les volumes OTel et le nombre d'échantillons réellement parcourus, éviter la collecte en double. Les canaries utilisent le tarif Paris de 0,0015 USD par exécution, supérieur à l'hypothèse initiale. La réserve absorbe l'écart. Les logs Lambda des canaries et leur coût Lambda/S3 sont déjà inclus. Deux vérifications synthétiques sont prévues, une par environnement ; 2 × 730 × 60 / 5 = 17 520 exécutions/mois. Les deux tableaux de bord et alarmes sont à ajuster aux exigences de suivi et non à des mesures déjà effectuées.

### D-14 — CI/CD : complément 6,81 €/mois

8,58 USD = 7,94 € (outil) ; réintégration de 100 minutes CodePipeline à 0,002 USD/min = 0,20 USD (0,19 €), plus réserve ≈ 6,62 € pour durées variables, échecs, stockage, requêtes, scans, chiffrement et alertes. Le budget net est 14,75 € ; les 0,25 € restants du budget D-14 de 15 € sont couverts par D-12. GitHub Free, CodeConnections sans frais incrémentaux modélisés, Trivy local, ECR scan basique. Aucun runner permanent ni licence payante. Les 20 livraisons complètes, 700 minutes CodeBuild et 720 minutes CodePipeline sont des hypothèses, pas des exécutions déjà observées. Vérifier restrictions du plan GitHub et disponibilité CodePipeline/CodeBuild au moment du test.

### D-15 — Backups : complément 3,74 €/mois

1,36 USD = 1,26 € déjà dans l'outil (excédent RDS 1 USD + versions S3 0,24 USD + deux Lambda 0,12 USD). Ajouter 1 Gio snapshot Redis à 0,085 USD/Gio-mois ≈ 0,08 €, non paramétrable dans l'interface ; Scheduler à 1 USD/million d'invocations hors quota, 2 980 × 1/1 000 000 ≈ 0,003 USD (moins de 0,01 €). Le solde ≈ 3,66 € couvre opérations de purge S3, logs/alertes incrémentaux, instances de restauration temporaire et marge. L'allocation standard de stockage backup RDS est incluse au tarif normal ; vérifier le dépassement réel. Réaliser puis supprimer les ressources temporaires après les exercices. Les RPO/RTO ne sont pas garantis par le chiffrage : démonstration de restauration requise.

### D-16 — Audit : complément 4,09 €/mois

6,38 USD = 5,91 € (outil) ; le calculateur ne retient qu'un mois de stockage compressé (1,5 Go). Provision prudente pour 30 Go sur 90 jours sans compression : (30 − 1,5) × 0,0315 = 0,89775 USD ≈ 0,83 €. Le reliquat ≈ 3,26 € couvre volumes fluctuants, alertes et lectures. Aucun CloudTrail Lake/Insights ni SIEM payant. Contrôler le classement tarifaire exact des logs EKS lors du provisionnement, et vérifier qu'ils ne dupliquent pas les logs D-07. Journalisation de contrôle potentiellement supérieure aux volumes hypothétiques ; ne pas réduire la couverture d'audit sans validation.

### D-05 — Terraform : complément 0,03 €/mois

Backend S3 estimé 0,08 USD = 0,074 € ; arrondi de prudence à 0,10 € pour stockage état, versions et verrouillage natif. Aucun abonnement Terraform Cloud ni DynamoDB ; Ansible non nécessaire pour les services managés et nœuds gérés sans personnalisation serveur prévue.

## 6. Vérification du budget et actions de maîtrise

- ET-15 / OBJ-06 : 660,34 € HT < 700 € HT en scénario prudent (39,66 € de marge, soit 5,7 %). L'écart avec l'enveloppe préliminaire de 660,37 € est de −0,03 €. Scénario nominal avec deux nœuds : 582,07 € ; le troisième nœud représente 84,54 USD = 78,27 €/mois.
- La totalité des composants obligatoires de la tâche 4 est représentée, y compris les NAT évaluées en complément du calculateur ; les descriptions portent les références D-xx du schéma et des décisions. Les services de sauvegarde et audit sont également inclus. Aucun changement de décision technique nécessaire au regard de cette estimation sous hypothèses.
- Les crédits de l'environnement pédagogique ne sont pas une hypothèse du coût d'exploitation du client. Ne pas déployer cette architecture permanente dans le compte personnel disposant d'environ 100 USD de crédits : définir d'abord un plan de test réduit et éphémère, vérifier disponibilité des services dans le plan Free et durée des crédits, créer AWS Budgets/alertes et plan de destruction, et vérifier les ressources résiduelles et le coût après tests. Une alerte n'est pas un plafond bloquant ; les données de facturation peuvent arriver avec un délai.
- Pour l'exploitation : suivre dépenses par tag/environnement, budget mensuel total, IncomingBytes CloudWatch, métriques OTel, volume S3 et snapshots, débit/LCU ALB, traitements NAT, durée CodeBuild, appels API, support EKS. Comparer les coûts réels au budget à chaque livraison puis mensuellement ; si les hypothèses sont dépassées, revoir la décision ou les volumes avant modification. Ne pas supprimer de protection sécurité/backup pour réduire la facture sans accord. Les tests de performance, résilience, sécurité, rétention et coût restent à réaliser.
- Aucun provisionnement, achat de domaine, exécution de pipeline, test de charge ou exercice de restauration effectué dans cette tâche. Les coûts sont prospectifs et hors taxes ; vérifier prix/FX avant le déploiement. La conformité des objectifs de disponibilité 99,5 %, P95 < 1 s, RPO 1 h et RTO 4 h nécessite les preuves prévues au cahier des charges.

## 7. Sources

- [AWS Pricing Calculator — estimation publique du 06/12/2026](https://calculator.aws/#/estimate?id=df61ff648f0f5c81657636537570ba87ec2a8e17) et exports originaux PDF/CSV.
- [BCE — taux de change USD/EUR](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.ga.html) (taux de travail du 04/12/2026).
- [AWS VPC pricing](https://aws.amazon.com/vpc/pricing/) ; [AWS PrivateLink pricing](https://aws.amazon.com/privatelink/pricing/) ; [Gateway endpoint S3](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html).
- [ALB pricing](https://aws.amazon.com/elasticloadbalancing/pricing/) ; [Route 53 pricing](https://aws.amazon.com/route53/pricing/) ; [ACM pricing](https://aws.amazon.com/certificate-manager/pricing/).
- [CloudWatch pricing (OTel, PromQL, Synthetics)](https://aws.amazon.com/cloudwatch/pricing/) ; [SNS tarifs](https://aws.amazon.com/sns/pricing/) ; [SNS FAQ](https://aws.amazon.com/sns/faqs/).
- [CodeBuild pricing](https://aws.amazon.com/codebuild/pricing/) ; [CodePipeline pricing](https://aws.amazon.com/codepipeline/pricing/) ; [ECR pricing](https://aws.amazon.com/ecr/pricing/).
- [RDS PostgreSQL pricing](https://aws.amazon.com/rds/postgresql/pricing/) ; [RDS automated backups](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html) ; [ElastiCache pricing](https://aws.amazon.com/elasticache/pricing/) ; [EventBridge pricing](https://aws.amazon.com/eventbridge/pricing/) ; [CloudTrail pricing](https://aws.amazon.com/cloudtrail/pricing/).
- Support de formation « Design The Solution », tâche 4, pages 8–11 ; cahier des charges v1.0 ; `decisions.md` et `signalo-architecture.drawio`.
