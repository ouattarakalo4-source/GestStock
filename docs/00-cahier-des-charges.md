# GESTSTOCK
## Cahier des charges fonctionnel et architecture technique — V2

**Version :** 2.0  
**Marché cible :** Côte d'Ivoire  
**Plateformes :** Android et iOS  
**Langue :** Français  
**Devise :** FCFA (XOF)

---

# 1. VISION DU PROJET

GestStock est une application mobile de gestion commerciale destinée aux commerçants, boutiques, magasins et petites entreprises.

Elle permet de gérer les produits, les stocks, les ventes, les règlements et les performances commerciales, même en l'absence de connexion Internet.

L'application repose sur quatre principes :

1. Simplicité d'utilisation.
2. Fonctionnement hors ligne avec synchronisation automatique.
3. Gestion flexible d'une ou plusieurs boutiques selon le forfait.
4. Accessibilité gratuite au lancement.

# 2. DÉCISIONS PRODUIT VALIDÉES

| Élément | Décision |
|---|---|
| Fonctionnement hors ligne | Oui |
| Synchronisation | Automatique |
| Gestion des boutiques | Une ou plusieurs selon le forfait |
| Ajout des produits | Manuel et scan code-barres |
| Modèle économique | Gratuit au lancement |
| Plateformes | Android et iOS |
| Identité visuelle | Bleu nuit |
| Logo | Logo fourni et validé |

# 3. FONCTIONNEMENT HORS LIGNE — OFFLINE FIRST

C'est une fonctionnalité fondamentale de GestStock.

L'application doit permettre au commerçant de travailler normalement sans connexion Internet.

## 3.1 Fonctionnalités disponibles hors ligne

L'utilisateur doit pouvoir :

- Consulter les produits déjà synchronisés.
- Ajouter de nouveaux produits.
- Modifier les informations des produits.
- Consulter les quantités disponibles.
- Enregistrer une entrée de stock.
- Enregistrer une sortie de stock.
- Effectuer une vente.
- Consulter l'historique des ventes téléchargées.
- Marquer une vente comme payée.
- Consulter les statistiques calculables à partir des données locales.

## 3.2 Synchronisation automatique

Lorsqu'une connexion Internet est disponible :

1. L'application détecte la disponibilité du réseau.
2. Elle identifie les opérations locales non synchronisées.
3. Elle transmet les opérations au serveur.
4. Le serveur valide les opérations.
5. Il enregistre les modifications dans PostgreSQL.
6. Il renvoie les confirmations.
7. L'application actualise sa base locale.

La synchronisation doit être automatique, sans intervention obligatoire de l'utilisateur.

Prévoir également un bouton « Synchroniser maintenant ».

## 3.3 États de synchronisation

Chaque opération doit posséder un état :

- PENDING : en attente de synchronisation.
- SYNCING : synchronisation en cours.
- SYNCED : synchronisée.
- FAILED : échec de synchronisation.
- CONFLICT : conflit nécessitant un traitement.

Afficher discrètement l'état de synchronisation dans l'interface.

Exemples :

- Synchronisé.
- En attente de connexion.
- Synchronisation en cours.
- Échec de synchronisation.

## 3.4 Gestion des conflits

La synchronisation ne doit jamais écraser silencieusement des données.

Règles :

- Chaque opération possède un identifiant UUID unique.
- Les opérations sont transmises de manière idempotente.
- Les ventes déjà enregistrées ne sont jamais dupliquées lors d'une nouvelle tentative.
- Les mouvements de stock doivent être traçables.
- Les modifications concurrentes doivent être détectées.
- Les conflits sensibles doivent être présentés au serveur pour résolution.

Les opérations commerciales validées doivent être conservées dans un journal d'événements.

Une vente enregistrée hors ligne doit rester visible localement même si sa synchronisation échoue.

**Important :** le fonctionnement hors ligne ne garantit pas à lui seul la disponibilité réelle du stock partagé entre plusieurs appareils. Les ventes simultanées peuvent entraîner un dépassement temporaire du stock. Prévoir des contrôles et alertes lors de la synchronisation.

# 4. GESTION MULTI-BOUTIQUES

GestStock doit prendre en charge les commerçants qui possèdent une boutique unique comme ceux qui possèdent plusieurs établissements.

## 4.1 Fonctionnement

Un compte peut être associé à une ou plusieurs boutiques.

Chaque boutique possède :

- Un identifiant unique.
- Un nom.
- Une adresse facultative.
- Une catégorie d'activité.
- Une liste de produits.
- Son propre stock.
- Ses ventes.
- Ses utilisateurs autorisés.
- Ses statistiques.

Les données de chaque boutique doivent être isolées.

## 4.2 Changement de boutique

Lorsqu'un utilisateur possède plusieurs boutiques, il doit pouvoir changer de boutique depuis l'interface principale.

Exemple :

- Ma boutique principale.
- Boutique Cocody.
- Boutique Yopougon.
- Boutique Abobo.

Les données affichées doivent automatiquement correspondre à la boutique sélectionnée.

## 4.3 Gestion des forfaits

Prévoir une architecture permettant de limiter le nombre de boutiques en fonction du forfait.

Exemple de structure évolutive :

| Fonctionnalité | Gratuit | Premium futur |
|---|---|---|
| Gestion des produits | Oui | Oui |
| Gestion des ventes | Oui | Oui |
| Gestion du stock | Oui | Oui |
| Scan code-barres | Oui | Oui |
| Fonctionnement hors ligne | Oui | Oui |
| Nombre de boutiques | Limité | Selon forfait |
| Rapports avancés | À définir | À définir |
| Utilisateurs supplémentaires | À définir | À définir |

Les limites exactes doivent être configurables.

Aucun système d'abonnement payant ou d'encaissement ne doit être activé au lancement.

Le modèle doit simplement permettre une évolution commerciale ultérieure.

# 5. GESTION DES PRODUITS ET SCAN CODE-BARRES

## 5.1 Saisie manuelle

Permettre à l'utilisateur d'ajouter un produit avec :

- Nom du produit.
- Référence interne SKU.
- Code-barres facultatif.
- Catégorie.
- Description facultative.
- Prix d'achat.
- Prix de vente.
- Quantité initiale.
- Seuil d'alerte.

## 5.2 Scan code-barres

Intégrer un scanner directement dans l'application.

L'utilisateur doit pouvoir :

1. Ouvrir la caméra depuis l'écran d'ajout de produit.
2. Scanner le code-barres.
3. Récupérer la valeur du code.
4. Vérifier si le produit existe déjà dans la boutique.
5. Créer ou retrouver le produit.

Le scan doit également être disponible dans l'interface de caisse.

Prévoir la prise en charge des formats courants :
- EAN-13.
- EAN-8.
- UPC-A.
- UPC-E.
- Code 128.

Le code-barres sert uniquement à identifier le produit. Il ne doit pas déclencher de collecte de données personnelles.

Le scan doit fonctionner sans Internet pour les produits déjà enregistrés localement.

# 6. MODULES FONCTIONNELS

Les modules précédemment définis sont conservés :

1. Authentification.
2. Tableau de bord.
3. Gestion des boutiques.
4. Gestion des produits.
5. Gestion des stocks.
6. Caisse et ventes.
7. Suivi des règlements.
8. Rapports et statistiques.
9. Gestion des utilisateurs.
10. Notifications et alertes.
11. Synchronisation.

## Règles commerciales conservées

- Aucun profil acheteur.
- Aucune donnée personnelle d'acheteur.
- Aucune API de paiement.
- Aucun encaissement.
- Aucun paiement partiel.
- Statuts UNPAID et PAID.
- Action manuelle « Marquer comme payée ».
- Annulation d'une vente avec restauration du stock.
- Conservation des prix unitaires au moment de la vente.

# 7. ARCHITECTURE TECHNIQUE MISE À JOUR

## 7.1 Frontend mobile

Technologies :

- React Native.
- Expo.
- TypeScript.
- Expo Router.
- Zustand.
- TanStack Query.
- Expo SQLite.
- Expo Camera / Camera APIs.
- Expo SecureStore.

Responsabilités :

- Interfaces mobiles.
- Gestion des formulaires.
- Navigation.
- Gestion de la base locale.
- Enregistrement hors ligne.
- Scanner code-barres.
- Synchronisation.
- Gestion des sessions.

## 7.2 Backend

Technologies :

- Python.
- FastAPI.
- SQLAlchemy.
- Pydantic.
- Alembic.
- JWT.

Responsabilités :

- Authentification.
- Gestion des utilisateurs.
- Gestion des boutiques.
- Gestion des forfaits et limites.
- Gestion des produits.
- Gestion du stock.
- Gestion des ventes.
- Synchronisation.
- Rapports.
- Contrôle des permissions.

## 7.3 Base de données serveur

PostgreSQL.

Modèles principaux envisagés :

- User.
- Organization.
- Store.
- StoreMembership.
- SubscriptionPlan.
- Product.
- Category.
- StockMovement.
- Sale.
- SaleItem.
- PaymentStatusHistory.
- SyncOperation.
- AuditLog.

Aucun modèle Customer ne doit être créé.

## 7.4 Base de données locale

Expo SQLite.

Elle conserve les données nécessaires au fonctionnement hors ligne :

- Utilisateurs et permissions mises en cache.
- Boutiques autorisées.
- Produits.
- Catégories.
- Stocks locaux.
- Ventes.
- Détails des ventes.
- Mouvements de stock.
- File d'attente de synchronisation.

Les informations sensibles d'authentification doivent être stockées dans SecureStore et non en clair dans SQLite.

## 7.5 Moteur de synchronisation

Créer un module indépendant nommé SyncEngine.

Responsabilités :

- Détecter les opérations en attente.
- Transmettre les opérations.
- Gérer les tentatives.
- Identifier les doublons.
- Traiter les réponses serveur.
- Gérer les conflits.
- Actualiser les données locales.

Utiliser un identifiant UUID pour chaque opération et un mécanisme d'idempotence côté serveur.

Prévoir des tentatives progressives avec délai croissant en cas d'échec.

Ne jamais dépendre uniquement d'un événement de changement de réseau : prévoir une synchronisation au démarrage, à la reprise de l'application et lors des actions utilisateur.

# 8. PRINCIPES DE GESTION DU STOCK

Le stock doit être géré par boutique.

Chaque mouvement doit être traçable.

Exemple :

Stock initial : 50 unités.

Vente : 5 unités.

Stock local : 45 unités.

La vente génère automatiquement un mouvement de sortie.

Lors de l'annulation, le système génère un mouvement de retour de 5 unités.

Ne pas modifier directement les anciens mouvements pour corriger un stock : enregistrer des mouvements correctifs.

Lorsqu'un stock est partagé entre plusieurs appareils, le serveur doit contrôler les quantités au moment de la synchronisation.

# 9. DESIGN ET EXPÉRIENCE UTILISATEUR

Toutes les interfaces doivent être conçues et validées dans Figma.

Respecter :

- Bleu nuit dominant.
- Logo officiel.
- Interface mobile-first.
- Navigation simple.
- Typographie lisible.
- Contraste suffisant.
- Composants réutilisables.

Prévoir notamment un indicateur de connexion et de synchronisation facilement identifiable.

L'utilisateur doit comprendre immédiatement si ses données sont enregistrées localement ou synchronisées.

# 10. SÉCURITÉ ET CONFORMITÉ

Conserver les règles précédentes :

- Isolation des boutiques.
- Authentification sécurisée.
- Gestion des rôles.
- Validation serveur.
- Protection des API.
- Hachage des mots de passe.
- Sauvegardes sécurisées.
- Politique de confidentialité.
- Politique de conservation.
- Procédures de suppression et de rectification applicables.
- Analyse des formalités ARTCI.

Les données locales doivent être protégées autant que possible contre les accès non autorisés.

La synchronisation doit utiliser HTTPS.

Les opérations commerciales doivent conserver une traçabilité suffisante.

# 11. ORGANISATION DU DÉVELOPPEMENT

## Phase 1 — Conception
- Cahier des charges.
- Architecture.
- Diagrammes.
- Modèle de données.
- Parcours utilisateurs.

## Phase 2 — Figma
- Design system.
- Écrans mobiles.
- Composants.
- Maquettes.
- Validation.

## Phase 3 — Backend
- Authentification.
- Boutiques.
- Produits.
- Stocks.
- Ventes.
- Synchronisation.
- API.

## Phase 4 — Frontend
- Navigation.
- Authentification.
- Base SQLite.
- Produits.
- Scanner.
- Stocks.
- Caisse.
- Synchronisation.

## Phase 5 — Tests
- Tests hors ligne.
- Tests de synchronisation.
- Tests de conflits.
- Tests multi-boutiques.
- Tests de sécurité.
- Tests Android et iOS.

## Phase 6 — Publication
- Configuration Expo EAS.
- Builds Android et iOS.
- Préparation des stores.
- Icônes.
- Splash screen.
- Documentation.

# 12. CRITÈRES DE VALIDATION DU MVP

Le MVP ne sera considéré comme fonctionnel que si :

1. Un utilisateur peut créer son compte et se connecter.
2. Il peut créer et gérer une boutique.
3. Il peut ajouter un produit manuellement.
4. Il peut scanner un code-barres.
5. Il peut enregistrer une vente hors ligne.
6. Le stock est immédiatement actualisé localement.
7. La vente est automatiquement synchronisée après reconnexion.
8. Une nouvelle tentative de synchronisation ne crée pas de doublon.
9. Il peut marquer une vente comme payée.
10. Il peut annuler une vente et restaurer le stock.
11. Il peut gérer plusieurs boutiques lorsque son forfait l'autorise.
12. Il ne peut pas accéder aux données d'une autre boutique sans permission.
13. L'application fonctionne sur Android et iOS.
14. Aucune donnée personnelle d'acheteur n'est collectée.

**OBJECTIF :** livrer une application GestStock fiable, utilisable même avec une connexion Internet instable, adaptée aux commerçants ivoiriens et capable d'évoluer vers une plateforme SaaS multi-boutiques.