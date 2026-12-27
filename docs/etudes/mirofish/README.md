# Simuler la réaction du marché avec MiroFish

[MiroFish](https://github.com/666ghj/MiroFish) fait vivre des centaines d'agents IA (commerçants,
vendeurs, proches…) à partir d'un document de départ, les laisse discuter entre eux sur deux
réseaux sociaux simulés, puis écrit un rapport de prédiction. On suit la simulation **en direct**
dans le navigateur, et on peut ensuite interroger n'importe quel agent.

**Ce que ce n'est pas** : un test de l'application (pour ça : `backend/tests`, `tests/charge`,
`mobile/.maestro`), ni une étude de marché. Les agents sont des modèles de langage : leurs avis
aident à préparer les tests terrain (T38 à T43), ils ne les remplacent pas.

## Fichiers

| Fichier | Rôle |
|---|---|
| `graine-geststock-v2.md`, `question-v2.md`, `sondage-v2.md` | **À utiliser** : vingt personnes fictives, aucune marque ni administration, aucun prix avancé, sondage à part |
| `entretiens.ps1` | **Avec une clé Gemini gratuite** : interroge les vingt personnes sans MiroFish, une requête par personne, reprend où il s'est arrêté. Résultat : `resultats/entretiens-v2.md` |
| `lancer-gratuit.ps1` | **MiroFish avec Gemini gratuit, en une commande** : règle le `.env` (copie de l'original gardée), ouvre le relais, teste la clé, démarre MiroFish |
| `relais-gemini.py` | Relais ouvert par le script ci-dessus : fait passer les appels un par un pour tenir dans l'offre gratuite (Flash-Lite) |
| `recuperer-resultats.ps1` | Copie activité, réponses aux sondages et rapport dans `resultats/` |
| `graine-geststock.md` | Première version (25 décembre), gardée pour comparer. Le document de départ : ce que fait GestStock, les offres, les hypothèses à tester, les profils |
| `question.md` | Première version. La demande de prédiction à coller dans MiroFish |
| `installer-mirofish.ps1` | Installation sur Windows, dans `Bureau\MiroFish` (hors du dépôt GestStock) |

Le document de départ ne contient **aucune donnée personnelle** ni aucune donnée de boutique : il
part chez le fournisseur d'IA choisi.

## 1. Installer (une fois)

```powershell
cd C:\Users\HP\Desktop\GestStock
git pull
powershell -ExecutionPolicy Bypass -File docs\etudes\mirofish\installer-mirofish.ps1
```

Le script vérifie Git, Node 18+ et uv (il indique la commande `winget` s'il en manque un), installe
Python 3.12 pour MiroFish, crée `.env` sans clés, installe les dépendances et prévient si les
ports sont déjà pris : si le 3000 est occupé (par exemple par FootPredict), il règle l'interface
sur le premier port libre à partir de 3100 et l'affiche à la fin.

## 2. Les deux clés (dans `Bureau\MiroFish\.env`, jamais dans une conversation)

| Variable | Où l'obtenir | Coût |
|---|---|---|
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL_NAME` | Tout fournisseur compatible OpenAI. Par défaut MiroFish propose Qwen (Alibaba Bailian) ; OpenAI ou DeepSeek marchent aussi en changeant l'adresse et le modèle | **Payant à l'usage**, et une simulation fait des milliers d'appels |
| `ZEP_API_KEY` | app.getzep.com (mémoire des agents) | Quota mensuel gratuit, suffisant pour des essais |

Supprimer les trois lignes `LLM_BOOST_…` si on ne les remplit pas (MiroFish l'exige).
Fixer une **limite de dépense** chez le fournisseur d'IA avant le premier lancement.

## 3. Lancer et regarder en direct

```powershell
cd C:\Users\HP\Desktop\MiroFish
npm run dev
```

Ouvrir **http://localhost:3000** (ou le port affiché par le script, par exemple 3100), puis :

1. Déposer `graine-geststock.md` comme document de départ.
2. Coller le texte de `question.md` comme demande de prédiction.
3. **Premier essai court** : 10 tours (la valeur par défaut) ; MiroFish conseille de rester sous
   40 tours au début, la consommation monte vite.
4. Suivre en direct : construction du graphe, création des agents, publications et réponses sur
   les deux plateformes simulées.
5. À la fin : lire le rapport, puis poser des questions à des agents précis (un caissier méfiant,
   un propriétaire de quincaillerie à Yopougon…).

`Ctrl+C` dans PowerShell arrête tout.

### Version 2 : ce qui change

1. Nouveau projet depuis l'accueil avec `graine-geststock-v2.md` et `question-v2.md` : ne pas
   reprendre l'ancien projet, son graphe contient les marques et les administrations.
2. À l'étape 2, vérifier la liste des agents : seulement les vingt personnes du document.
3. Régler **24 tours**. Un tour = une heure et la simulation commence à minuit : avec 10 tours,
   elle s'arrête à 10 h, avant la plupart des échanges.
4. Offre gratuite de Gemini : lancer MiroFish avec `lancer-gratuit.ps1` au lieu de `npm run dev`.
   Quota annoncé pour Flash-Lite : 500 requêtes par jour (source tierce, à vérifier dans AI Studio) ;
   20 par jour relevées pour `gemini-3.6-flash`. Rien ne garantit que 24 tours tiennent dans un jour.
5. Simulation finie : sondage (`sondage-v2.md`) sans arrêter `npm run dev`, rapport, puis
   `recuperer-resultats.ps1`.

## 4. Après la simulation

- Lancer `recuperer-resultats.ps1`, puis pousser le dossier `resultats/`.
- Garder seulement ce qui se vérifie sur le terrain : chaque conclusion devient une question pour
  les tests T38 à T43.
- Refaire une simulation en changeant **une seule** hypothèse à la fois (par exemple le prix),
  sinon les résultats ne se comparent pas.

Licence de MiroFish : AGPL-3.0. On l'utilise comme outil sur le PC ; aucun de ses fichiers n'entre
dans GestStock.
