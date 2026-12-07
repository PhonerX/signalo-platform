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

## Modèle pour les prochaines séances

### Date — sujet

- **Ce qui a été réalisé :**
- **Décisions et raisons :**
- **Difficulté rencontrée :** erreur exacte, recherches, sources, essais et résultat.
- **Preuves enregistrées :**
- **Compétences :**
