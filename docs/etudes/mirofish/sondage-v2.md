# Sondage de l'étape 5 (Send survey to the world)

À poser quand la simulation est finie, **sans arrêter `npm run dev`**. Envoyer les questions une par
une, dans cet ordre : le prix libre vient avant tout montant, pour ne pas influencer la réponse.

## 1. Aux 12 patrons et patronnes

> La formule payante permet jusqu'à dix boutiques, dix comptes par boutique et l'envoi des rapports en
> fichier. En as-tu besoin dans ta situation ? Si oui, combien paierais-tu au maximum par mois, en FCFA ?
> Si non, dis simplement pourquoi.

## 2. Un prix différent par groupe

Chaque groupe ne voit **qu'un seul prix**. Sélectionner les quatre personnes, puis envoyer la question
avec le prix du groupe.

| Groupe | Personnes | Prix |
|---|---|---|
| A | Aya Kouassi, Clarisse N'Guessan, Serge Yao, Drissa Bamba | 2 000 FCFA |
| B | Moussa Traoré, Mariam Coulibaly, Rosine Gnahoré, Adjoua Koffi | 5 000 FCFA |
| C | Ibrahim Ouédraogo, Lassina Koné, Kouamé Brou, Fatou Diabaté | 10 000 FCFA |

> La formule payante coûte [PRIX] FCFA par mois. La prendrais-tu le mois prochain : oui, non ou
> peut-être ? Donne une seule raison, liée à ta boutique.

## 3. Aux 12 patrons et patronnes

> Si tu devais payer un abonnement chaque mois, comment voudrais-tu le payer, et qu'est-ce qui te
> gênerait ?

> As-tu déjà eu besoin d'envoyer tes chiffres à quelqu'un ? À qui, et sous quelle forme ?

## 4. Aux 5 vendeurs et vendeuses

> Ton patron installe l'appli demain. Qu'est-ce qui change pour toi, en bien et en mal ? Quelle phrase
> de ton patron te ferait l'accepter, et laquelle te braquerait ?

## 5. À tout le monde (Select All)

> Qu'est-ce qui t'empêcherait d'utiliser cette appli demain matin ? Une seule réponse, la plus
> importante.

## Garder les réponses

MiroFish garde les réponses dans la base de la simulation : `recuperer-resultats.ps1` les copie avec
le reste. Le lancer **avant** de relancer une simulation, car MiroFish efface alors cette base.

Quatre personnes par prix, jouées par le même modèle d'IA : cela montre des **raisons** de dire oui ou
non, jamais un taux d'achat ni « le bon prix ». Le prix se décide avec de vrais commerçants.
