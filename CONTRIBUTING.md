# Conventions de l'équipe

Équipe : développeur frontend (mobile), développeur backend, intégrateur UX/UI & QA.

## Branches

- `main` : toujours stable, protégée. Pas de commit direct.
- `develop` : intégration continue de l'équipe.
- Branches de travail depuis `develop` : `feat/<module>-<sujet>`, `fix/<sujet>`, `docs/<sujet>`, `design/<écran>`.
  Exemples : `feat/mobile-caisse-remise`, `feat/api-export-pdf`, `fix/sync-curseur`.

## Commits (Conventional Commits, en français)

```
<type>(<portée>): <résumé à l'impératif>

feat(caisse): ajouter le scan continu
fix(sync): ne pas écraser un produit modifié localement
docs(api): documenter /reports/summary
```

Types : `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `design`. Portées : `api`, `sync`, `stock`, `ventes`, `caisse`, `produits`, `auth`, `mobile`, `docs`.

## Pull requests

- Une PR = un sujet. Relue par au moins un autre membre.
- Backend : `pytest` vert. Mobile : `npm run typecheck` vert.
- Toute évolution de schéma passe par une migration Alembic (`alembic revision --autogenerate -m "..."`) **et** une migration SQLite mobile (nouvelle entrée dans `MIGRATIONS`, jamais modifier une entrée existante).
- Toute nouvelle écriture métier passe par une opération de synchronisation (`/sync/push`), pas par une route REST dédiée.
- L'intégrateur valide la conformité avec Figma avant fusion d'un écran.

## Règles métier non négociables

- Aucun modèle, champ ou écran lié aux acheteurs.
- Aucune API de paiement, aucun encaissement, aucun paiement partiel.
- On ne modifie ni ne supprime un mouvement de stock ou une vente : on ajoute un mouvement correctif / on annule.
- Les limites de forfait se lisent dans `subscription_plans`, jamais en dur dans le code.
- Les jetons restent dans SecureStore.

## Nommage

- Python : `snake_case`, modèles en `PascalCase` anglais (`StockMovement`).
- TypeScript : composants `PascalCase`, fonctions `camelCase`, écrans en fichiers `kebab-case` sous `src/app/`.
- Textes affichés : français, vouvoiement, montants via `formatFCFA()`.
