# Sécurité de la publication des livraisons

## Objectif

Garantir qu'une livraison destinée à la production est
explicitement autorisée et que son contenu ne peut pas être
substitué sans détection.

## Chaîne de confiance

1. Validation CI standard de l'image applicative.
2. Validation CI plateforme du commit de déploiement.
3. Validation CI admission Kubernetes du même commit.
4. Construction déterministe du package de livraison.
5. Revue indépendante du package et de ses empreintes.
6. Signature Ed25519 de l'autorisation de livraison.
7. Publication conditionnelle du package dans S3.
8. Conservation versionnée de la preuve de publication.
9. Vérification indépendante avant toute exécution.
10. Recette et approbation manuelle avant production.

## Autorisation cryptographique

L'autorisation couvre notamment :

- Version applicative.
- Commit applicatif.
- Commit de déploiement.
- Exécution et tentative CI.
- Digest de l'image ECR.
- SHA-256 du package.
- SHA-256 du verrou des dépendances.
- Compte AWS et bucket de destination.
- Dates d'émission et d'expiration.

La clé privée doit rester hors du dépôt Git,
de CloudShell et des environnements de déploiement.

## Amorcage de confiance

Le bundle de vérification est construit séparément
du package applicatif.

Son empreinte externe doit être provisionnée par
une configuration d'infrastructure protégée.

L'amorçage vérifie cette empreinte, l'inventaire ZIP,
les types de fichiers et les empreintes internes
avant toute exécution des scripts.

Une empreinte fournie uniquement par le package
ou par le publisher ne constitue pas une ancre
de confiance indépendante.

## Protection GitHub

Ruleset : Protection-main
Identifiant : 29524427

- Application active sur la branche principale.
- Pull request obligatoire.
- Validation du depot obligatoire.
- Validation admission Kubernetes obligatoire.
- Branche à jour obligatoire.
- Force push interdit.
- Suppression interdite.
- Aucun acteur autorisé à contourner les règles.

## Protection AWS

Le rôle de publication dispose de droits limités.

Les écritures dans releases/ exigent :

- Le rôle de publication dédié.
- Le chiffrement AES256 explicite.
- La condition If-None-Match avec la valeur littérale *.

La suppression des objets et de leurs versions est
interdite par la politique du bucket.

Deux avertissements Access Analyzer
WILDCARD_WITHOUT_LIKE_OPERATOR sont acceptés
uniquement pour les conditions s3:if-none-match.

La valeur * est intentionnellement littérale.
Les opérateurs StringEquals et StringNotEquals
doivent être conservés.

## Gestion des échecs

Une publication partielle peut laisser un package dans S3.

Sans preuve de publication vérifiée, ce package
reste non éligible au déploiement.

Une erreur d'écriture conditionnelle ne doit jamais
entraîner un écrasement ou une suppression automatique.

La récupération exige une vérification indépendante
des versions S3 et des empreintes.

## Résultats acquis

- 575 scénarios de régression permanente réussis.
- 30 suites de régression réussies.
- 10 contrôles d'intégration cryptographique réussis.
- 32 simulations IAM précédemment réussies.
- Configuration Terraform valide.
- Quatre politiques analysées par Access Analyzer.
- Aucune erreur Access Analyzer.
- Protection GitHub confirmée par API.

## Limites et conditions restantes

Les tests d'intégration utilisent des données CI et S3
synthétiques et des clés cryptographiques temporaires.

Les contrôles suivants restent obligatoires avant
l'autorisation d'une livraison réelle :

- Provisionnement de la clé publique opérationnelle.
- Protection de la configuration du bootstrap.
- Téléchargement S3 avec versions explicites.
- Vérification des autorisations AWS effectives.
- Validation de la préparation complète avec une CI réelle.
- Isolation du rôle de publication et du rôle de déploiement.
- Vérification du refus des paramètres non autorisés.
- Recette réelle suivie d'une approbation manuelle.

Le projet étant réalisé individuellement, la séparation
des responsabilités est simulée par des identités et des
configurations distinctes.

Une indépendance humaine réelle entre développeur,
approbateur et administrateur ne peut pas être revendiquée
dans cet environnement de formation.

## Validation de l'amorçage

Sept contrôles d'intégration de l'amorçage ont réussi.

Le bundle contient neuf fichiers pour 35 412 octets.

Empreinte SHA-256 du bundle validé :

`88735352c15e90db55707fd3fde9cc89e939414cc94e1fcb91a13ce77fb68c51`

Cette empreinte constitue une référence de validation.
Elle ne constitue pas encore une ancre de confiance
provisionnée dans AWS.

Les preuves consolidées sont disponibles dans
`evidence/S2-03-validation-securite-publication.txt`.
