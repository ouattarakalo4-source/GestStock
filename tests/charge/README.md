# Test de charge de l'API (Locust)

`locustfile.py` simule des boutiques complètes. Chaque boutique :

1. crée son compte et sa boutique, puis envoie 40 produits avec leur stock de départ ;
2. pendant tout le test, toutes les 2 à 8 s, fait une action prise au hasard avec ces poids :
   vente (10), synchronisation (4), accueil (2), rapport de la semaine (1).

C'est beaucoup plus intense qu'une vraie boutique, qui fait plutôt une vente toutes les quelques
minutes : 100 boutiques simulées représentent la charge de plusieurs centaines de vraies boutiques.

## Lancer

```powershell
pip install locust
locust -f tests/charge/locustfile.py --host http://localhost:8001
```

Ouvrir http://localhost:8089, choisir le nombre de boutiques et la vitesse d'arrivée : les
graphes (temps de réponse, requêtes par seconde, échecs) s'affichent **en direct**.

Sans interface, avec résultats CSV :

```powershell
locust -f tests/charge/locustfile.py --host http://localhost:8001 --headless -u 100 -r 2 -t 3m --csv tests/charge/resultats/essai
```

Chaque boutique simulée crée un compte : uniquement sur une base de test, ou sur le VPS **avant**
l'ouverture au public, puis on remet la base à zéro.

## Résultats du 24 décembre 2026 (espace de travail de Claude)

Machine de 2 cœurs qui faisait tourner à la fois l'API, PostgreSQL 16 et Locust : le VPS-2 (4 cœurs,
sans Locust) fera mieux. 100 boutiques, arrivée de 2 par seconde, 200 s.

| Configuration | Requêtes | Échecs | Médiane | 95 % sous | Pire cas |
|---|---|---|---|---|---|
| 1 processus, 15 connexions par processus | 1 684 | 77 (4,6 %) | 73 ms | 38 s | 76 s |
| 2 processus, 15 connexions | 3 726 | 1 | 44 ms | 0,5 s | 9,4 s |
| **2 processus, 20 connexions (réglage actuel)** | 3 833 | 2 (coupures côté Locust, aucune erreur serveur) | 42 ms | 0,12 s | 1,9 s |

Ce qu'on en tire :

- **Un seul processus ne suffit pas** : tout passait par un cœur, les requêtes s'empilaient,
  la réserve de connexions à la base s'épuisait (`QueuePool limit … reached`) et les téléphones
  recevaient des erreurs 500 après 30 s d'attente. Corrigé : l'API tourne sur plusieurs
  processus (`WEB_CONCURRENCY`, 3 conseillé sur le VPS-2) et l'effacement automatique est protégé
  par un verrou PostgreSQL pour n'être lancé qu'une fois.
- Réserve de connexions réglable (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`) : une
  requête qui ne trouve pas de connexion échoue après 10 s au lieu de 30, et le téléphone réessaie.
- L'envoi de 40 produits d'un coup (première synchronisation d'une boutique) est l'opération la
  plus lourde : environ 0,7 s à vide, 1,2 s en médiane sous charge (1,9 s au pire).
- Détail des mesures : `resultats/2026-12-24-sandbox-100-boutiques_stats.csv`.
- À refaire sur le VPS avant l'ouverture, avec `verifier-production.sh` au vert.
