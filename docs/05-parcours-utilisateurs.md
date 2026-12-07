# 5. Parcours utilisateurs

## 5.1 Navigation

```mermaid
flowchart TD
  Start([Ouverture]) --> S{Session ?}
  S -- non --> Welcome[Bienvenue<br/>présentation de l'application]
  Welcome --> Login[Connexion]
  Welcome --> Reg[Créer un compte]
  S -- oui --> Tabs
  Login --> Tabs
  Reg --> Tabs
  subgraph Tabs[Barre d'onglets]
    Home[Accueil<br/>indicateurs, alertes]
    POS[Caisse]
    Prod[Produits]
    Sales[Ventes]
    More[Plus]
  end
  Home --> POS
  POS --> Scan[Scanner]
  Prod --> Scan
  Prod --> PForm[Fiche / formulaire produit]
  PForm --> Stock[Entrée · Sortie · Inventaire]
  Sales --> SDetail[Détail vente<br/>Marquer payée · Annuler]
  More --> SyncScreen[État de la synchronisation<br/>conflits]
  More --> NewStore[Nouvelle boutique]
  More --> Top[Meilleures ventes<br/>mois / année]
  Home --> Top
  Home -. indicateur de synchro .-> SyncScreen
```

## 5.2 Parcours prioritaire (à développer en premier, de bout en bout)

1. **Créer un produit** — Produits → Ajouter → scanner le code-barres (ou saisir) → nom, prix de vente, quantité initiale → Enregistrer. Le produit apparaît immédiatement, avec une pastille « en attente ».
2. **Ajouter au stock** — Fiche produit → Entrée / sortie → Entrée, 20 → Enregistrer.
3. **Vendre hors ligne** — Mode avion → Caisse → toucher le produit (ou scanner) → Panier → Valider · Payée (Espèces). Le stock baisse aussitôt ; l'indicateur affiche « Hors ligne · n en attente ».
4. **Synchroniser** — Désactiver le mode avion → l'indicateur passe à « Synchronisation… » puis « Synchronisé » sans action.

## 5.3 Vente (caisse)

```mermaid
flowchart LR
  A[Rechercher / scanner] --> B[Toucher = +1 au panier]
  B --> C{Panier}
  C -->|+ / −| C
  C --> D[Choisir le mode de règlement<br/>informatif]
  D --> E{Payée ?}
  E -->|Valider · Payée| F[PAID]
  E -->|Valider · Non payée| G[UNPAID]
  F --> H
  G --> H[Enregistrement local<br/>vente + mouvements + outbox]
  H --> I{Stock local insuffisant ?}
  I -->|oui| J[Avertissement, validation possible]
```

Objectif : **une vente en moins de 10 secondes** pour un article connu.

## 5.4 Cycle de vie d'une vente

```mermaid
stateDiagram-v2
  state "Validée · non payée" as Unpaid
  state "Validée · payée" as Paid
  state "Annulée" as Cancelled
  [*] --> Unpaid : Valider · Non payée
  [*] --> Paid : Valider · Payée
  Unpaid --> Paid : Marquer comme payée (historique)
  Unpaid --> Cancelled : Annuler (stock restauré)
  Paid --> Cancelled : Annuler (stock restauré)
  Cancelled --> [*]
```

Une vente n'est jamais supprimée.

## 5.5 Scan d'un code-barres

| Écran | Code connu | Code inconnu |
|---|---|---|
| Produits | Ouvre la fiche | Ouvre « Nouveau produit » avec le code prérempli |
| Formulaire produit | Propose d'ouvrir le produit existant (pas de doublon) | Remplit le champ |
| Caisse | Ajoute 1 au panier | Message « Produit inconnu » |

Le scan fonctionne hors ligne : seule la valeur est lue puis cherchée dans SQLite. Aucune photo n'est conservée.
