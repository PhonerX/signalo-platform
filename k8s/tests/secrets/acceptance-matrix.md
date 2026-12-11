# Recette de securite S1-06

## D-10 — Identites applicatives

| ID | Controle | Resultat attendu |
|---|---|---|
| IAM-01 | Identite du composant web | Role web de son environnement |
| IAM-02 | Identite du composant worker | Role worker de son environnement |
| IAM-03 | Identite du composant migration | Aucun role AWS applicatif |
| IAM-04 | ServiceAccount default | Aucun role AWS applicatif |
| IAM-05 | Web : lecture S3 autorisee | Autorisee |
| IAM-06 | Web : ecriture photos | Autorisee |
| IAM-07 | Web : ecriture thumbnails | Refusee |
| IAM-08 | Worker : lecture photos | Autorisee |
| IAM-09 | Worker : ecriture thumbnails | Autorisee |
| IAM-10 | Worker : ecriture photos | Refusee |
| IAM-11 | Suppression des objets | Refusee |
| IAM-12 | Acces au bucket autre environnement | Refuse |
| IAM-13 | Acces au backend Terraform | Refuse |
| IAM-14 | Acces aux secrets AWS par les pods | Refuse |

## D-11 — Administration des secrets

| ID | Controle | Resultat attendu |
|---|---|---|
| SEC-01 | Identite administrative test | Conforme |
| SEC-02 | Metadonnees des quatre secrets test | Autorisees |
| SEC-03 | Secret RDS master | Refuse |
| SEC-04 | Secrets autre environnement | Refuses |
| SEC-05 | Creation des Secrets Kubernetes test | Autorisee |
| SEC-06 | Modification des quatre Secrets attendus | Autorisee |
| SEC-07 | Lecture directe des Secrets Kubernetes | Refusee |
| SEC-08 | Modification des Secrets prod | Refusee |
| SEC-09 | Creation de workloads par le role de synchronisation | Refusee |
| SEC-10 | Connexion PostgreSQL avec verification TLS | Conforme |
| SEC-11 | Connexion Redis avec verification TLS | Conforme |
| SEC-12 | Absence de valeurs sensibles dans Git | Conforme |

## Regles de recette

- Utiliser uniquement des ressources de formation autorisees.
- Utiliser des donnees fictives pour les tests.
- Ne jamais afficher les valeurs des secrets.
- Ne jamais publier les identifiants temporaires.
- Enregistrer uniquement les resultats et statuts.
- Distinguer les tests reels des simulations.
- Supprimer les ressources temporaires apres la recette.
- Ne pas deployer les bases de donnees de production.

## Limites

La recette personnelle ne reproduit pas integralement
la haute disponibilite de l'architecture cible.

Les controles non executes doivent etre identifies
explicitement dans les preuves de validation.
