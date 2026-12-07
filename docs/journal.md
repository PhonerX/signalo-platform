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

## Modèle pour les prochaines séances

### Date — sujet

- **Ce qui a été réalisé :**
- **Décisions et raisons :**
- **Difficulté rencontrée :** erreur exacte, recherches, sources, essais et résultat.
- **Preuves enregistrées :**
- **Compétences :**
