# Tests de validation S1-06

## D-10 — Identites applicatives

- [ ] Le web peut acceder aux objets S3 autorises.
- [ ] Le worker peut acceder aux objets S3 autorises.
- [ ] Les acces au bucket de l'autre environnement sont refuses.
- [ ] La suppression des objets est refusee.
- [ ] Le Job de migration ne dispose pas de role IAM applicatif.
- [ ] Aucun identifiant AWS permanent dans les pods.

## D-11 — Secrets applicatifs

- [ ] Les quatre secrets existent dans chaque environnement.
- [ ] Les identites administratives sont distinctes.
- [ ] Les acces inter-environnements sont refuses.
- [ ] Le secret maitre RDS reste inaccessible aux workloads.
- [ ] Le compte PostgreSQL applicatif ne peut pas modifier le schema.
- [ ] Le compte de migration peut effectuer les migrations.
- [ ] PostgreSQL utilise TLS avec verification du certificat.
- [ ] Redis utilise TLS avec verification du certificat.
- [ ] Les secrets sont injectes sans afficher leurs valeurs.
- [ ] Aucun secret dans Git.

## Conditions des essais

Utiliser des donnees fictives et des ressources temporaires.
Ne jamais publier de valeurs sensibles dans les preuves.
Supprimer les ressources temporaires apres validation.
