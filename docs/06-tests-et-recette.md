# 6. Tests et recette

## 6.1 Tests automatisés (backend)

```bash
cd backend
pip install -r requirements-dev.txt
pytest                                   # SQLite (rapide)
DATABASE_URL=postgresql+psycopg2://geststock:geststock@localhost:5432/geststock_test pytest   # PostgreSQL
```

16 tests, tous verts sur SQLite et PostgreSQL 16.

| Critère MVP (cahier des charges §12) | Test |
|---|---|
| 1. Créer un compte et se connecter | `test_register_login_me` |
| 2. Créer et gérer une boutique | `test_register_login_me`, `test_multi_store_when_plan_allows` |
| 3. Ajouter un produit | `Api.create_product` (tous les tests) |
| 4. Scanner un code-barres (unicité, recherche) | `test_duplicate_barcode_rejected` |
| 5–7. Vente hors ligne, stock actualisé, synchronisée | `test_offline_sale_updates_stock_and_is_idempotent` |
| 8. Pas de doublon après nouvelle tentative | `test_offline_sale_updates_stock_and_is_idempotent` |
| 9. Marquer une vente payée + historique | `test_mark_paid_creates_history` |
| 10. Annuler une vente, restaurer le stock | `test_cancel_restores_stock` |
| 11. Plusieurs boutiques selon le forfait | `test_plan_limits_store_count`, `test_multi_store_when_plan_allows` |
| 12. Pas d'accès aux données d'une autre boutique | `test_store_isolation_between_accounts` |
| 14. Aucune donnée acheteur | `test_no_customer_model` |
| Prix figé à la vente | `test_price_change_keeps_old_sale_price` |
| Deux appareils vendent le dernier article | `test_two_devices_sell_last_item` |
| Modifications concurrentes détectées | `test_concurrent_product_edit_conflict` |
| Permissions par rôle | `test_cashier_permissions` |
| Pull incrémental | `test_pull_incremental_cursor` |
| Rapports | `test_report_summary` |
| Meilleures ventes mois / année | `test_top_products_month_and_year` |

Mobile : `npm run typecheck` (TypeScript strict) et `npx expo export --platform android` (bundle complet) passent.

## 6.2 Recette manuelle sur appareils (Android + iOS)

| # | Scénario | Résultat attendu |
|---|---|---|
| R1 | Créer un produit en mode avion | Enregistré, pastille « en attente » |
| R2 | Scanner un produit existant (Produits et Caisse) | Produit retrouvé / ajouté au panier |
| R3 | Scanner un code déjà utilisé dans le formulaire | Proposition d'ouvrir le produit existant |
| R4 | Vente hors ligne | Vente visible, stock baissé immédiatement |
| R5 | Réactiver le réseau | Synchronisation automatique, indicateur « Synchronisé » |
| R6 | Couper le réseau **pendant** une synchronisation, puis le rétablir | Aucune vente en double sur le serveur |
| R7 | Tuer l'application pendant une synchronisation, relancer | Opérations reprises, aucun doublon |
| R8 | Annuler une vente | Stock restauré, vente « Annulée » conservée |
| R9 | Modifier un prix | Les anciennes ventes gardent l'ancien prix |
| R10 | Deux téléphones hors ligne vendent le dernier article | Les deux ventes conservées, avertissement, produit en rupture |
| R11 | Modifier le même produit sur deux téléphones hors ligne | Conflit affiché sur le second, choix de la version |
| R12 | Compte Vendeur | Pas d'accès aux mouvements, à l'annulation ni aux rapports |
| R13 | Changer de boutique | Données de l'autre boutique uniquement |
| R14 | Marquer une vente payée | Historique créé (date, utilisateur, mode) |
| R15 | Déconnexion avec opérations en attente | Avertissement explicite avant perte |
| R16 | Session expirée (30 jours) | Retour à l'écran de connexion |

## 6.3 Tests terrain

Avant publication, faire utiliser l'application par 3 à 5 commerçants (Abidjan : Adjamé, Yopougon, Cocody) pendant une semaine. Observer en priorité la création de produits et le passage en caisse ; mesurer le temps d'une vente.

Premier passage (vingt minutes par commerçant) : [fiche terrain à imprimer](https://claude.ai/artifact/1kEBQZii6qyhyiyoAMXGsQ),
une feuille par commerçant, sans nom ni numéro. Avant de partir :

- installer l'APK de test et se connecter à une boutique de démonstration avec une dizaine de produits,
  tant que le serveur du PC est joignable ; en boutique, l'appli travaillera hors ligne ;
- faire une vente en mode avion pour vérifier, et charger le téléphone ;
- au retour, sur le Wi-Fi du PC, contrôler que toutes les ventes de l'essai sont arrivées au serveur.
