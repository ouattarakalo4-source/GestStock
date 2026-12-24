# GestStock : document de départ pour la simulation

Ce document décrit GestStock, une application mobile, et le public auquel elle s'adresse. Il sert
de point de départ à une simulation : des commerçants, leurs vendeurs et leur entourage découvrent
l'application, en parlent entre eux et décident de l'adopter ou non.

Les parties « Faits » décrivent l'application telle qu'elle existe. Les parties « Hypothèses »
sont des choix pas encore faits, que la simulation doit aider à trancher.

## Faits : le produit

GestStock est une application mobile Android pour les petits commerces de Côte
d'Ivoire : boutiques de quartier, superettes, quincailleries, boutiques de cosmétiques, de
vêtements, de pièces détachées, de téléphones et accessoires. Elle remplace le cahier de ventes et
le comptage de tête du stock.

Ce que fait l'application :

- **Caisse** : le vendeur touche les produits ou scanne leur code-barres avec l'appareil photo ;
  la vente est enregistrée en quelques secondes.
- **Stock** : chaque vente retire les articles du stock ; les livraisons, pertes et inventaires
  s'enregistrent à part. Une alerte signale les produits qui vont manquer.
- **Ventes non payées** : une vente peut être marquée « impayée » (crédit au client) puis réglée
  plus tard ; le montant total des impayés est toujours visible.
- **Moyen de paiement noté** : espèces, Wave, Orange Money, MTN MoMo, Moov Money, virement. Le
  paiement se fait entre le commerçant et son client : **GestStock n'encaisse jamais d'argent**.
- **Hors ligne** : tout fonctionne sans Internet ; les données partent au serveur dès que le réseau
  revient. Une coupure de réseau ne bloque jamais la caisse.
- **Équipe** : le propriétaire donne un accès à ses vendeurs. Trois rôles : propriétaire (tout),
  gérant (ventes, annulations, stock, rapports), caissier (ventes seulement, ne peut ni annuler, ni
  toucher au stock, ni voir les rapports). Chaque annulation et chaque mouvement de stock sont
  tracés : le propriétaire voit qui a fait quoi.
- **Rapports** : ventes de la semaine ou du mois, argent encaissé, impayés, produits les plus
  vendus, valeur du stock.
- **Plusieurs boutiques** : un propriétaire peut suivre plusieurs points de vente depuis son
  téléphone.

Ce que l'application ne fait pas :

- elle n'encaisse pas d'argent et ne touche pas aux comptes Mobile Money ;
- elle ne garde **aucune information sur les clients** des boutiques (ni nom, ni numéro) ;
- elle n'imprime pas encore de ticket.

Confidentialité : les données des boutiques seront hébergées en France (Union européenne),
sauvegardées chaque heure, et le propriétaire peut télécharger ou supprimer toutes ses données.

## Faits : les offres

| Offre | Boutiques | Comptes par boutique | Export PDF / Excel | Prix |
|---|---|---|---|---|
| Gratuite | 1 | 2 (propriétaire + 1 vendeur) | Non | Gratuit |
| Premium | jusqu'à 10 | jusqu'à 10 | Oui | **Pas encore fixé** |

## Hypothèses à tester

1. **Prix de l'offre Premium** : 2 000, 5 000 ou 10 000 FCFA par mois.
2. **Moyen de payer l'abonnement** : Mobile Money (Wave, Orange Money) ou carte bancaire.
3. **Export dans l'offre gratuite** : le donner gratuitement (pour séduire) ou le garder dans
   Premium (pour faire payer).
4. **Canal de découverte** : bouche-à-oreille entre commerçants, démonstration en boutique par un
   agent, groupes WhatsApp de commerçants, ou grossistes et fournisseurs qui la recommandent.

## Personnes à faire vivre dans la simulation

Ces profils sont des hypothèses de départ, pas des chiffres mesurés :

- **Propriétaires de petites boutiques** qui tiennent la caisse eux-mêmes, avec un téléphone
  Android d'entrée de gamme, souvent sur données mobiles.
- **Propriétaires absents** qui confient la boutique à un ou plusieurs vendeurs et veulent savoir,
  à distance, ce qui a été vendu et ce qui manque.
- **Vendeurs et caissiers**, qui utiliseraient l'application tous les jours et peuvent la voir
  comme un outil de contrôle sur eux.
- **Commerçants avec plusieurs boutiques** dans des quartiers différents d'Abidjan ou d'autres
  villes.
- **Commerçants méfiants** envers les applications : peur de perdre leurs données, peur que l'État
  ou les impôts voient leurs ventes, peu de temps pour apprendre.
- **Proches et conseillers** : enfants qui aident au commerce, comptables, grossistes, associations
  de commerçants.

## Ce qu'on ne sait pas encore

- Combien de commerçants utilisent déjà une application de caisse ou un tableur.
- Ce qu'ils dépensent aujourd'hui pour leur gestion (cahiers, comptable, logiciel).
- Le prix qu'ils jugent acceptable pour une application de ce type.

Les tests sur le terrain avec de vrais commerçants (prévus avant le lancement) répondront à ces
questions ; la simulation sert à préparer ces tests, pas à les remplacer.
