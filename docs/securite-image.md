# Analyse de securite de l'image Signalo 1.0.0

## Perimetre

Le code source et les dependances de l'application
Signalo fournie sont conserves.

Les modifications portent uniquement sur la
construction et le durcissement du conteneur.

## Mesures appliquees

- Image Python 3.12 identifiee par digest.
- Versions des dependances Python figees.
- Execution avec un utilisateur non-root.
- Code applicatif appartenant a root dans l'image.
- Exclusion des outils de test de l'image finale.
- Installation des mises a jour Debian disponibles.
- Analyse des vulnerabilites avec Trivy.

## Resultats

| Severite | Avant | Apres |
|---|---:|---:|
| Critique | 5 | 5 |
| Haute | 92 | 83 |
| Moyenne | 107 | 79 |
| Faible | 90 | 69 |
| Inconnue | 18 | 18 |
| Total | 312 | 254 |

Reduction du nombre de constats : 18,6 %.

Les 13 tests applicatifs passent apres remediation.

## Risques residuels

Pillow 11.3.0 presente encore des vulnerabilites
critiques et hautes selon le rapport Trivy.

La version corrective indiquee pour les constats
critiques depasse la plage de versions declaree
dans les dependances de Signalo 1.0.0.

Une validation par le mainteneur applicatif est
necessaire avant modification de cette dependance.

Certains paquets Debian presentent egalement
des constats sans correctif indique par Trivy.

## Mesures complementaires prevues

- Isolation des conteneurs.
- Interdiction des conteneurs privilegies.
- Restrictions reseau et IAM.
- Systeme de fichiers racine en lecture seule,
  sous reserve de validation fonctionnelle.
- Limitation des ressources.
- Surveillance et nouvelles analyses regulieres.

Ces mesures reduisent certains risques mais ne
corrigent pas les vulnerabilites applicatives.

## Decision de publication

La construction et les tests techniques sont valides.

La recette de securite reste incomplete.

La mise en production est bloquee tant que les
vulnerabilites critiques ne sont pas traitees ou
qu'une derogation formelle n'est pas accordee.

Aucune derogation n'est consideree comme accordee.

## Reproductibilite

L'image de base et les dependances Python sont figees.

Les mises a jour Debian installees depuis les depots
actifs peuvent varier selon la date de construction.

La reproductibilite binaire exacte n'est pas garantie.

## Publication pedagogique dans ECR

Date : 11/12/2026.

L'image Signalo 1.0.0 a ete publiee dans le
registre ECR prive avec le tag 1.0.0-training.

La recuperation par digest et la comparaison
des identifiants Docker ont ete validees.

Le scan ECR rapporte 5 constats hauts et
2 constats moyens.

Ces resultats ne remplacent pas le scan Trivy.

Les cinq constats critiques Trivy restent ouverts.

Le tag pedagogique distingue cet artefact
d'une version approuvee pour la production.

Il ne constitue pas un controle technique
interdisant le deploiement.

Le code source et les dependances d'origine
restent inchanges.
