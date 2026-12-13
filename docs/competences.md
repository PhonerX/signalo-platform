# Compétences du référentiel couvertes par le projet

> Fill in the rows as the project advances. In the column **Dans le projet**, write Oui, En partie or Non. In the column **Preuves**, give the files and screenshots of this repository that prove the competence. The three competences marked ★ must be covered by the project. The jury questions you on the other competences during the technical interview if the project does not cover them.

| Bloc | CP | Compétence | Dans le projet | Preuves |
| --- | --- | --- | --- | --- |
| 1 | CP1 | Automatiser la création de serveurs à l'aide de scripts | | |
| 1 | CP2 ★ | Automatiser le déploiement d'une infrastructure | | |
| 1 | CP3 | Sécuriser l'infrastructure | En partie | `infra/shared/iam-ci-permissions.tf`, `evidence/ET-12-gitleaks.txt`, `evidence/S2-01-validation-ci.txt`, `docs/analyse-risques-image-1.0.0.md` |
| 1 | CP4 | Mettre l'infrastructure en production dans le cloud | | |
| 2 | CP5 | Préparer un environnement de test | | |
| 2 | CP6 | Gérer le stockage des données | | |
| 2 | CP7 ★ | Gérer des containers | Oui | `container/Dockerfile`, `k8s/`, `evidence/ET-14-terraform-eks.txt`, `evidence/S2-01-validation-publication-ecr.txt`, `evidence/S2-01-validation-ci.txt` |
| 2 | CP8 | Automatiser la mise en production d'une application avec une plateforme | En partie | `.github/workflows/ci-application.yml`, `.github/workflows/ci-platform.yml`, `scripts/publish-signalo-image.sh`, `evidence/S2-01-validation-ci.txt`. Déploiement automatisé en production restant à valider. |
| 3 | CP9 | Définir et mettre en place des statistiques de services | | |
| 3 | CP10 ★ | Exploiter une solution de supervision | | |
| 3 | CP11 | Echanger sur des réseaux professionnels éventuellement en anglais | | |

Bloc 1 : Automatiser le déploiement d'une infrastructure dans le cloud. Bloc 2 : Déployer en continu une application. Bloc 3 : Superviser les services déployés.
