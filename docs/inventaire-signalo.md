# Inventaire des besoins techniques — Signalo 1.0.0

Date : 05/12/2026 · Phase de conception, tâche 1

Sources : README.md de Signalo 1.0.0, contrôles dans signalo/config.py, __main__.py, web.py, worker.py, storage.py et jobs.py ; cahier des charges v1.0 ; consignes Design The Solution, tâche 1.

## 1. Processus et dépendances

Application Python 3.12 ; dépendances décrites dans requirements.txt (requirements-dev.txt pour les tests).

| Processus | Commande fournie | Port | Rôle | Dépendances |
|---|---|---|---|---|
| web | `gunicorn --bind 0.0.0.0:8000 --workers 1 --threads 4 "signalo.web:create_app()"` | TCP 8000 | Formulaire, suivi, espace agents, API, santé et métriques | PostgreSQL, Redis, stockage |
| worker | `python -m signalo worker` | TCP 9101 (métriques) | Miniatures et enregistrement des notifications | PostgreSQL, Redis, stockage |
| migrate | `python -m signalo migrate` | Aucun port d'écoute | Appliquer les migrations puis quitter | PostgreSQL |

Le README préconise un processus Gunicorn par réplique web et plusieurs threads, avec mise à l'échelle par répliques. Le worker peut également être répliqué. Le processus migrate est ponctuel.

| Service | Exigence applicative | Port usuel / accès |
|---|---|---|
| PostgreSQL | Version 15 ou ultérieure ; signalements et notifications | TCP 5432, privé |
| Redis | Version 7 ou ultérieure ; file des tâches | TCP 6379, privé |
| Stockage photos | Répertoire partagé entre web et worker ou Amazon S3 | Montage partagé ou API HTTPS 443 pour S3 |

L'accès public doit être en HTTPS (443), conformément à ET-11. Les ports internes et les métriques ne doivent pas être exposés publiquement. Les choix RDS, ElastiCache, S3, EFS et la topologie réseau relèvent de la tâche 2.

## 2. Parcours d'un signalement

1. Le web reçoit et valide le formulaire ; si une photo est jointe, il la stocke.
2. Le web enregistre le signalement dans PostgreSQL et place une tâche dans Redis.
3. Le worker récupère la tâche, lit le signalement et génère la miniature si nécessaire.
4. Le worker stocke la miniature, met à jour son état dans PostgreSQL et enregistre la notification destinée à l'équipe concernée. La notification est un enregistrement applicatif, pas un envoi SMTP démontré.
5. Le web affiche le suivi, la photo et la miniature.

## 3. Endpoints HTTP

| Méthode et chemin | Port | Usage |
|---|---|---|
| GET / | 8000 | Formulaire |
| POST /reports | 8000 | Dépôt depuis le formulaire |
| GET /reports/<reference> | 8000 | Suivi |
| GET /agents | 8000 | Espace agents, authentification |
| POST /agents/reports/<report_id>/status | 8000 | Modification du statut, authentification |
| POST /api/reports | 8000 | Création par API (201 si succès) |
| GET /api/reports/<reference> | 8000 | Consultation par API |
| GET /media/<key> | 8000 | Photos et miniatures |
| GET /health | 8000 | Vivacité du web : HTTP 200 |
| GET /ready | 8000 | Disponibilité : HTTP 200 si prêt, 503 en cas d'échec des vérifications de configuration, base, schéma, file et stockage |
| GET /metrics | 8000 | Métriques Prometheus du web |
| GET /metrics | 9101 (modifiable) | Métriques Prometheus du worker |

Prévoir le filtrage de tout le périmètre /agents, y compris les routes de modification de statut. Le worker n'expose pas les endpoints /health et /ready du web ; son fonctionnement doit être vérifié par des indicateurs de traitement et des contrôles adaptés. Une réponse de son endpoint de métriques ne suffit pas à démontrer le bon traitement des tâches.

## 4. Configuration

### Secrets et identifiants

| Variable | Usage | Traitement |
|---|---|---|
| DATABASE_URL | Connexion PostgreSQL, obligatoire | Valeur protégée, contient généralement utilisateur et mot de passe |
| AGENT_PASSWORD | Mot de passe de l'utilisateur agent, obligatoire pour le web | Valeur protégée |
| REDIS_URL | Connexion Redis (défaut local : redis://localhost:6379/0) | Protéger toute valeur contenant des identifiants ; définir une adresse adaptée à l'environnement |

Ne pas enregistrer de valeurs secrètes dans Git ou les preuves. Si S3 est retenu, utiliser la chaîne d'identification AWS via un rôle IAM, sans clés persistantes dans le code ou les manifestes. Le README indique s3:PutObject, s3:GetObject sur les objets et s3:ListBucket sur le bucket pour la vérification de disponibilité. La migration n'a besoin que de DATABASE_URL pour sa connexion.

### Configuration non secrète (valeurs ordinaires)

| Variable | Valeur par défaut / comportement |
|---|---|
| STORAGE_BACKEND | local ; s3 si S3 retenu |
| UPLOAD_DIR | /var/lib/signalo/uploads |
| S3_BUCKET | Vide, obligatoire si backend s3 |
| AWS_REGION | eu-west-3 |
| S3_ENDPOINT_URL | Facultatif, autre endpoint pour les tests |
| MAX_PHOTO_MB | 8 |
| SIGNALO_ENV | development ; à adapter par environnement |
| LOG_LEVEL | INFO |
| WORKER_METRICS_PORT | 9101 |

## 5. Ordre de démarrage et contrôles

- Rendre les services dépendants disponibles.
- Valider les variables avec `python -m signalo check-config` (code 1 si configuration incorrecte). Cette commande ne remplace pas les tests de connectivité et de disponibilité.
- Exécuter migrate et contrôler son code de retour avant la mise en service du web et du worker. Les migrations sont protégées par un verrou PostgreSQL et seules les migrations manquantes sont appliquées.
- Vérifier /health et /ready du web, les métriques du worker et un parcours fonctionnel.
- En cas d'échec de migration ou de test, bloquer la promotion en production (ET-06, ET-07). Prévoir le contrôle de compatibilité du schéma pour un retour arrière.

## 6. Observabilité

| Métrique | Processus | Usage |
|---|---|---|
| signalo_http_requests_total | web | Trafic, routes, codes HTTP |
| signalo_http_request_duration_seconds | web | Durée des requêtes, P95 |
| signalo_reports_created_total | web | Signalements créés par catégorie |
| signalo_queue_length | web, worker | Nombre de tâches en attente |
| signalo_jobs_processed_total | worker | Tâches réussies et échouées |
| signalo_job_duration_seconds | worker | Durée de traitement |

Les processus écrivent leurs journaux JSON sur stdout (time, level, logger, message et champs contextuels). Prévoir la collecte par nœud, la surveillance synthétique de disponibilité, les alertes et le rapport mensuel (ET-14, EF-06, EF-08).

## 7. Conclusion

Inventaire statique de la version 1.0.0 ; aucun déploiement, test d'exécution ou provisionnement AWS effectué. Les trois processus, trois services, ports, endpoints et variables de configuration sont identifiés. La tâche suivante consiste à comparer les options d'architecture et consigner les décisions dans docs/decisions.md, en référence au cahier des charges.
