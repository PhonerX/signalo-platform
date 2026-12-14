# Package de livraison Signalo

## Objectif

Le package de livraison permet de transmettre les scripts,
les manifests Kubernetes et les dependances necessaires
au deploiement de Signalo.

La production ne doit pas telecharger ses outils depuis
des services publics pendant une livraison.

## Construction

Le constructeur utilise un commit Git explicite.

Les fichiers sont extraits des objets Git et non du
repertoire de travail courant.

Un inventaire explicite limite les fichiers autorises.

Les archives sont generees dans un ordre deterministe,
avec une date fixe et sans compression.

Deux constructions utilisant les memes entrees doivent
produire une archive strictement identique.

## Metadonnees

Le fichier release.json identifie :

- La version applicative.
- Le commit de construction CI.
- Le commit de deploiement.
- L'execution CI et sa tentative.
- Le depot GitHub autorise.
- Le registre ECR autorise.
- Le tag et le digest immuable de l'image.

Seul le mode standard est accepte.

Les metadonnees ne constituent pas a elles seules
une preuve de reussite de la CI.

## Dependances

Les outils sont verrouilles par version, provenance,
taille et empreinte SHA256.

Le fichier codebuild/release-tools.lock.json constitue
la reference des dependances approuvees.

Les binaires ne sont pas conserves dans Git.

L'installation Python utilise exclusivement les wheels
fournies, sans acces a PyPI et avec verification des hashes.

## Verification

Le verificateur est execute depuis une source de confiance,
distincte du package inspecte.

Il controle notamment :

- L'empreinte externe attendue.
- Le commit de deploiement attendu.
- L'inventaire exact des fichiers.
- Les types et permissions des fichiers.
- Les tailles maximales.
- Les chemins dupliques ou non autorises.
- Les metadonnees de livraison.
- Les empreintes internes.
- Les empreintes independantes des outils.

Aucun script issu du package ne doit etre execute avant
la validation de sa provenance et de son integrite.

Une empreinte interne ne constitue pas une preuve
d'authenticite du package.

## Stockage

Les packages seront conserves dans un bucket S3 prive,
versionne et chiffre dans la region eu-west-3.

Leur publication sera reservee a une identite autorisee.

La version S3 et l'empreinte du package devront etre
associees a une execution de livraison precise.

Les artefacts internes et les preuves disposeront
de regles de retention distinctes.

## Validation

Les tests ont confirme :

- 18 controles du stockage des artefacts.
- 25 controles des metadonnees.
- 32 controles de securite du package.
- 391 scenarios permanents de non-regression.
- La reproductibilite des packages source et complet.
- L'installation hors ligne des outils sous Python 3.12.
- L'execution sans privileges supplementaires.

Les preuves sont referencees dans :

evidence/S2-03-validation-package-livraison.txt

## Limites

Les archives de validation utilisent des identifiants fictifs.

La validation de l'integrite ne remplace pas :

- La verification de l'execution CI.
- La validation de la recette.
- L'authentification du fournisseur du package.
- L'approbation humaine.
- L'autorisation de production.
- La validation des permissions AWS effectives.

L'integration avec CodePipeline et CodeBuild reste
necessaire avant une livraison reelle de production.

La verification devra tenir compte de l'extraction
automatique des artefacts par les services AWS.

La conformite du runtime CodeBuild devra etre verifiee
separement du runtime Docker utilise pour les tests.
