# Recette operationnelle de synchronisation D-11

## Prerequis

- Cluster EKS disponible.
- Infrastructure de donnees test disponible.
- Quatre secrets applicatifs initialises.
- Role signalo-test-secret-sync disponible.
- Regles RBAC appliquees.
- Endpoints PostgreSQL et Redis issus de Terraform.

## Controles avant synchronisation

- [ ] Identite AWS temporaire autorisee.
- [ ] Compte AWS attendu.
- [ ] Region eu-west-3.
- [ ] Cluster signalo-eks.
- [ ] Namespace test.
- [ ] Quatre sources AWS autorisees.
- [ ] Endpoints conformes aux sorties Terraform.

## Controles fonctionnels

- [ ] Lecture autorisee des quatre secrets applicatifs.
- [ ] Refus de lecture du secret maitre RDS.
- [ ] Refus de lecture des secrets de production.
- [ ] Validation des quatre configurations.
- [ ] Injection Kubernetes sans affichage des valeurs.
- [ ] Mise a jour par server-side apply.
- [ ] Nouvelle execution sans erreur.
- [ ] Connexion PostgreSQL applicative avec TLS.
- [ ] Connexion PostgreSQL migration avec TLS.
- [ ] Connexion Redis avec verification TLS.

## Controles avant destruction

- [ ] Toutes les exigences de recette examinees.
- [ ] Resultats et limitations documentes.
- [ ] Preuves anonymisees enregistrees.
- [ ] Analyse Gitleaks effectuee.
- [ ] Nettoyage des ressources temporaires.

## Etat

Recette operationnelle de bout en bout : en attente.
Les tests unitaires et la recette manuelle ne remplacent
pas cette validation.
