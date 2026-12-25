# Simulation sans résultat : ne rien en conclure

0 action, 0 réponse au sondage, pas de rapport. L'absence de réaction ne dit rien de l'intérêt des
commerçants : les agents n'ont jamais obtenu de réponse exploitable du modèle.

- Dès la préparation, MiroFish a utilisé ses réglages par défaut pour les horaires et les événements
  (`generation_reasoning` dans `simulation_config.json`), ce qu'il fait quand l'appel au modèle échoue :
  aucun message de départ et 36 agents aux réglages presque identiques.
- 36 agents au lieu de 20 : les vingt personnes sont là, plus 16 doublons ou boutiques (« le patron »,
  « la boutique », « superette »…) que MiroFish a tirés du document v2.
- Cause confirmée par le journal : erreur 429, quota gratuit de `gemini-3.6-flash` épuisé (20 requêtes par
  jour).
