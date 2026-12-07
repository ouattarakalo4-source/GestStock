# Product

<!-- impeccable:product-schema 1 -->

## Platform

android

Application React Native / Expo publiée sur Android et iOS avec un seul langage visuel (pas d'adaptation par système). Android est la cible principale du marché ivoirien ; iOS reçoit le même design.

## Users
Deux publics à égalité (confirmé) :
- Commerçants et gérants de petites boutiques en Côte d'Ivoire : au comptoir pendant les ventes, sur un Android souvent d'entrée de gamme, fréquemment d'une seule main, avec un réseau qui coupe. Peu ou pas habitués aux logiciels de gestion.
- PME à plusieurs boutiques : gestionnaires de stock et équipes commerciales qui suivent plusieurs points de vente, avec des rôles (propriétaire, gérant, vendeur).

## Product Purpose
Savoir ce qu'on a en stock, ce qu'on vend, ce qui reste et ce qu'il faut réapprovisionner, depuis le téléphone, même sans Internet. Succès : une vente enregistrée en quelques secondes, un stock juste, des ventes non payées suivies.

## Positioning
Gestion commerciale offline-first pensée pour les conditions réelles de connexion en Côte d'Ivoire : tout s'enregistre sur le téléphone et se synchronise seul ; le stock local et le stock confirmé par le serveur sont toujours distingués ; les conflits sont présentés, jamais écrasés.

## Operating Context
Boutiques de quartier et commerces (alimentation, cosmétiques, quincaillerie…), comptoir, scan de codes-barres à la caméra, paiements en espèces et Mobile Money (Wave, Orange Money, MTN MoMo, Moov Money) réglés hors de l'application, montants en FCFA (XOF).

## Capabilities and Constraints
- Produits : saisie manuelle et scan (EAN-13, EAN-8, UPC-A, UPC-E, Code 128), SKU et code-barres uniques par boutique, catégories, prix d'achat et de vente, seuil d'alerte, archivage (une vente passée garde son produit).
- Stock : uniquement par mouvements (entrée, sortie, inventaire, vente, annulation) ; jamais modifié directement.
- Ventes : statut payée / non payée, mode de paiement purement informatif, annulation avec restauration du stock, prix figé au moment de la vente. Aucun paiement partiel.
- GestStock n'encaisse, ne reçoit et ne traite aucun paiement. Aucune donnée client (pas de nom, téléphone ni adresse d'acheteur).
- Hors ligne : opérations conservées jusqu'à leur envoi, synchronisation automatique, conflits présentés avec choix explicite (version serveur / version locale).
- Boutiques : une ou plusieurs selon le forfait ; une fonction non incluse dans le forfait n'est jamais présentée comme accessible. Lancement gratuit ; forfaits futurs à présenter sans gêner l'usage.
- Mot de passe oublié (décidé le 07/12/2026, à développer) : code reçu par SMS ou par e-mail selon l'identifiant du compte.
- Non encore développés (à présenter comme « Bientôt ») : fournisseurs, exports PDF/Excel, ticket de caisse.

## Brand Commitments
Nom GestStock, logo officiel fourni (fond blanc, picto orange et calendrier bleu nuit). Direction imposée par le brief du 07/12/2026 : « Premium Business Dark », bleu nuit dominant et vert émeraude réservé aux actions principales et sélections ; palette officielle, Manrope (titres, montants) et Inter (textes). Langue française, vouvoiement.

## Evidence on Hand
Logo : /mnt/user-data/uploads/GestStock/Logo GestStockReminder.png. Aucune photo de produits, aucun témoignage, aucun chiffre réel de clients : ne rien inventer de tel.

## Product Principles
1. Le comptoir d'abord : une vente doit être possible en quelques gestes, d'une main.
2. Jamais de doute sur ce qui est enregistré : téléphone, en attente, confirmé.
3. Rien n'est perdu ni écrasé sans décision explicite.
4. Simple pour le petit commerçant, complet pour la PME.
5. Aucun paiement, aucune donnée client.

## Accessibility & Inclusion
Contraste WCAG AA visé, cibles tactiles de 44 px minimum, textes de 13 px minimum, écrans lisibles en plein soleil sur des téléphones d'entrée de gamme.
