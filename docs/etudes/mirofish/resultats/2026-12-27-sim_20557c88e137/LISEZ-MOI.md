# Simulation du 27 décembre 2026 (soir) : elle tourne, mais n'apprend rien sur GestStock

Première simulation complète avec l'offre gratuite (`gemini-3.5-flash-lite` à travers `relais-gemini.py`) :
36 agents, 25 tours, 97 actions (54 + 43), en onze minutes. Le relais tient donc pour une simulation de cette taille.

## Pourquoi elle ne sert pas

- **Personne n'a annoncé l'appli aux agents.** Dans `simulation_config.json`, `initial_posts` et
  `hot_topics` sont vides. La préparation avait été faite à 19 h 30, avant le relais, avec `gemini-3.6-flash` :
  MiroFish note qu'il a pris les réglages par défaut, ce qu'il fait quand l'appel à l'IA échoue. Les
  agents ont donc parlé de leur journée, du cahier et des coupures de courant.
- **16 agents en trop** : « appli de caisse », « application de caisse Android », « le patron »,
  « la boutique »… créés par MiroFish à partir de mots du document, malgré la consigne. Les deux
  premiers parlent comme des publicités, et « le patron » et « le caissier » reprennent leurs arguments.
- Presque tous les messages se répètent (« Bon courage ! »). Aucun refus, aucune question, aucun prix.

## Ce qu'on ne doit pas en conclure

- Que l'appli plaît : elle n'a pas été présentée, et presque tous les éloges viennent d'agents qui
  n'auraient pas dû exister (Nadège et Aminata parlent en bien des applis de caisse en général).
- Que les coupures de courant sont le problème numéro un : le sujet vient de la description de Kouamé
  Brou dans notre document. À poser comme question ouverte sur le terrain.

## Décision

Pas de rapport MiroFish (il commenterait du vide) et pas de nouvelle simulation. Les vingt entretiens
(`../2026-12-25-synthese-entretiens-v2.md`) restent la seule partie utilisable. La suite se fait avec
de vrais commerçants et la fiche terrain.

Si on y revient un jour : refaire l'étape 2 (préparation) avec le relais ouvert, puis vérifier avant de
lancer que `initial_posts` n'est pas vide.
