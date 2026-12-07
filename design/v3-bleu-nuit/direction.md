---
version: 1
slug: "project-app"
primary_target: "project/app"
related_targets: []
---

# Surface : application mobile GestStock (toutes les fenêtres)

Mode : Operate. Plateforme : android (même design sur iOS). Construction : code-led (écrans d'application).
Public : petits commerçants au comptoir et PME multi-boutiques, à égalité. Tâche principale : enregistrer une vente en quelques gestes, suivre stock, impayés et synchronisation.
Contraintes : brief du 07/12/2026 (palette, Manrope + Inter, 20/24/12-16 px, boutons et champs 48-52 px), règles métier de PRODUCT.md, Material 3 pour la structure.

## Direction contract

THESIS: une caisse de quartier qui inspire la confiance d'une banque. Refuse le tableau de bord SaaS générique en grille de cartes identiques : chaque écran mène par son chiffre ou sa tâche, le reste est en listes groupées.

OWN-WORLD: bleu nuit #101A30 qui domine, cartes #172640, surfaces #203451 ; émeraude #087F78 seulement pour l'action principale et la sélection, émeraude clair dérivé #35BDB0 pour le texte et les icônes actives (contraste AA). Montants en Manrope ExtraBold à chiffres tabulaires, « FCFA » en Inter. Arrondis 12 (contrôles) / 16 (cartes) / 28 (feuilles).

STORY: le commerçant voit d'abord ce qu'il a vendu, vend en trois touches, sait toujours si c'est sur son téléphone, en attente ou confirmé, et ne perd jamais une opération.

FIRST VIEWPORT: Accueil : barre d'application (boutique + état de synchro), sélecteur de période, chiffre d'affaires en 40 px avec ventes et répartition payé / non payé, quatre accès rapides, alertes, graphique ; barre de navigation Material à 5 entrées, Vente au centre.

FORM: structure Material 3 (barre de navigation, barre d'application, FAB étendu, feuilles, snackbars, dialogues). Signature : la « piste de synchronisation », trois segments Téléphone, En attente, Serveur, posée sur chaque enregistrement non confirmé et déroulée en grand sur l'écran Synchronisation. seed: none (pinned)

RISK: l'émeraude 700 est trop sombre comme texte sur le bleu nuit (3,6:1) ; il ne sert qu'en fond de bouton et d'indicateur, le texte émeraude utilise la teinte dérivée.
