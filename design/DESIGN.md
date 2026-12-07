# GestStock — Design (v3, Premium Business Dark)

Thèse : une caisse de quartier qui inspire la confiance d'une banque. Chaque écran mène par son chiffre ou sa tâche ; le reste en listes groupées.

## Couleurs
| Rôle | Valeur | Usage |
|---|---|---|
| Fond | #101A30 | 70 % de l'écran |
| Carte | #172640 | cartes, listes, barres |
| Surface | #203451 | champs, pastilles, survol |
| Émeraude | #087F78 | bouton principal, indicateur actif (fond uniquement) |
| Émeraude survol / pressé | #0A746E / #0A6863 | états |
| Émeraude fond | #14413F | élément sélectionné |
| Émeraude texte (dérivé) | #35BDB0 | texte et icônes actifs (7,5:1 sur le fond) |
| Texte / secondaire / désactivé | #F4F6FA / #A9B5C8 / #66758D | désactivé jamais pour une info à lire |
| Succès / Avert. / Erreur / Info | #22C58B / #E5A84B / #EF6262 (#F47C7C en texte sur teinte) / #6CA8FF | statuts |

Règles : #087F78 n'est jamais du texte sur le bleu nuit (3,6:1). Blanc sur émeraude : 4,86:1. Un statut = couleur + icône ou point + mot.

## Typographie
Manrope 800 pour titres d'écran et montants (chiffres tabulaires) ; Inter pour tout le reste. Échelle : 40 / 28 / 24 / 20 / 18 / 16 / 15 / 13 / 12 px.

## Espacement et formes
Marges 20, sections 24, composants 12–16, padding carte 16. Rayons : 12 contrôles, 16 cartes, 26 boutons pleine largeur, 28 feuilles et dialogues. Boutons et champs 52 (M : 44), cibles ≥ 44.

## Structure
Material 3 : barre de navigation 5 entrées (Accueil, Vente, Produits, Ventes, Plus), émeraude sur l'entrée active seulement ; FAB étendu ; feuilles ; dialogues pour les décisions destructives ; snackbars.

## Signature
La piste de synchronisation (Téléphone → En attente → Serveur) : petite sur chaque enregistrement non confirmé, grande sur l'écran Synchronisation et après une vente.

## Règles métier visibles
Paiement informatif (« GestStock n'encaisse aucun paiement ») ; aucune donnée acheteur ; conflits résolus par choix explicite ; fonctionnalités hors offre verrouillées, jamais présentées comme accessibles ; « Bientôt » pour fournisseurs, ticket, exports.

Canevas : https://claude.ai/artifact/4Sbn1DGnCpc1gjeexSsaER
