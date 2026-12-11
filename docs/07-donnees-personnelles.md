# Données personnelles, conservation et suppression (T28)

Cadre : loi n° 2013-450 du 19 juin 2013 (Côte d'Ivoire) — droits d'accès, de rectification,
d'opposition et de suppression ; durée de conservation limitée. Autorité : ARTCI.

GestStock ne contient **aucune donnée de client des boutiques** (ventes anonymes). Les données
personnelles sont celles des **propriétaires et de leurs employés**.

## Ce qui est stocké

| Donnée | Où | Personnelle | Conservation |
|---|---|---|---|
| Nom, téléphone, e-mail | `users` | Oui | Tant que le compte existe |
| Mot de passe | `users.password_hash` (Argon2id ; anciens comptes bcrypt convertis à la connexion) | Secret | Tant que le compte existe |
| Nom et adresse de la boutique | `organizations`, `stores` | Parfois (commerçant individuel) | Tant que l'organisation existe |
| Journal des actions (annulations, rôles, connexions…) | `audit_logs` | Lié à un compte | `AUDIT_RETENTION_DAYS` (365 j) |
| Tentatives de connexion | `login_attempts` (identifiant en empreinte HMAC, IP) | Oui (IP) | `LOGIN_ATTEMPTS_RETENTION_HOURS` (24 h) |
| Codes de vérification | `password_resets`, `contact_changes` (empreintes) | Lié à un compte | `CODES_RETENTION_HOURS` (24 h) après expiration |
| Journaux techniques | Sortie du conteneur (rotation Docker 5 × 10 Mo) | IP, chemins | Limités par la rotation |

## Droits et où ils s'exercent (app : Plus → Mon compte)

| Droit | Route | Comportement |
|---|---|---|
| Accès / portabilité | `GET /account/export` | JSON versionné (`format_version`). Propriétaire : toute l'organisation. Employé : son compte et son activité. |
| Rectification | `PATCH /account`, `POST /account/contact` + `/contact/confirm`, `POST /account/password` | Nouveau téléphone ou e-mail appliqué seulement après le code reçu à la nouvelle adresse. Mot de passe : autres appareils déconnectés. |
| Suppression (employé) | `POST /account/delete` | Immédiate : nom, téléphone, e-mail effacés, accès retiré, place libérée. Ventes conservées au nom « Ancien membre ». |
| Suppression (propriétaire) | `POST /account/delete` (nom de l'organisation à retaper) | Toute l'organisation, après `ACCOUNT_DELETION_GRACE_DAYS` (30 j). Sessions coupées, organisation verrouillée (423) ; le propriétaire peut se reconnecter pour exporter ou annuler (`POST /account/delete/cancel`). |

## Effacement automatique

`app/jobs/purge.py` tourne dans l'API toutes les `PURGE_INTERVAL_HOURS` heures (24 par défaut ;
0 pour le désactiver et utiliser `python -m app.jobs.purge` dans un cron). Chaque étape est
indépendante, relançable sans effet si rien n'est à effacer, et écrit son bilan dans le journal
(`privacy.purge login_attempts=… audit_logs=…`).

Le registre d'idempotence de la synchronisation (`sync_operations`) n'est pas purgé : un téléphone
resté longtemps hors ligne pourrait renvoyer une vente déjà enregistrée et la créer deux fois.
L'identifiant d'appareil y est effacé quand le compte est supprimé.

## Faire évoluer

- **Changer une durée** : variable d'environnement (voir `backend/.env.example`), sans toucher au
  code. L'app et la politique de confidentialité les lisent via `GET /legal/retention`.
- **Ajouter une colonne à `users`** : la classer dans `USER_FIELDS` (`app/services/privacy.py`).
  Le test `test_every_user_column_is_classified` échoue sinon. Si elle est personnelle, l'effacer
  dans `anonymize_user`.
- **Ajouter une table contenant des données personnelles** : l'ajouter à `erase_organization`
  (ordre des clés étrangères) et, si elle doit expirer, une fonction dans `PURGERS`.
- **Nouvelle politique de confidentialité (T44)** : changer `PRIVACY_POLICY_VERSION`. `/auth/me`
  renvoie `privacy.policy_version` et `privacy.accepted_policy_version` ; l'app demande une
  nouvelle acceptation quand ils diffèrent (`POST /account/policy`).
- **Ajouter des champs à l'export** : ajouter seulement. Si un champ change de sens, augmenter
  `EXPORT_FORMAT_VERSION`.

## Politique de confidentialité (T44)

- Texte : `backend/app/legal/politique-confidentialite.md`, en langage simple. Les durées, le
  responsable, le contact et les prestataires sont des champs `{{…}}` remplis depuis la
  configuration : le texte ne peut pas annoncer une durée différente de celle appliquée.
- Servie par `GET /legal/privacy` (sans connexion). L'app l'affiche dans Plus → Confidentialité
  et depuis l'inscription ; une copie reste sur le téléphone pour la lecture hors ligne.
- Accord : case obligatoire à l'inscription (`accept_policy_version`). Pour les comptes existants
  ou après une nouvelle version, un écran demande l'accord (`POST /account/policy`) ; « Plus tard »
  ne bloque pas la boutique, la demande revient au prochain démarrage.
- **Prestataires annoncés** (version 2026-12-2) : hébergeur (`PRIVACY_HOSTING`, `…_LOCATION`),
  réseau devant le serveur (`PRIVACY_NETWORK`, Cloudflare), sauvegardes (`PRIVACY_BACKUPS`,
  `…_LOCATION`) et leur durée (`BACKUP_RETENTION_DAYS`, égale au réglage Dokploy de la phase 5),
  SMS et e-mail. Valeurs prévues pour la production dans `backend/.env.example`.
- Le texte promet qu'après une restauration de sauvegarde, les effacements demandés entre-temps
  sont refaits : la procédure de restauration (phase 5) doit relancer la purge et ré-anonymiser
  les comptes supprimés depuis la date de la sauvegarde.
- `PRIVACY_HOSTING_ABROAD=true` **seulement après** l'autorisation de transfert de l'ARTCI (T45) :
  le texte affirme alors que l'autorisation a été obtenue.
- **Avant la mise en ligne** : remplir `PRIVACY_CONTROLLER`, `PRIVACY_CONTACT`, les fournisseurs
  SMS et e-mail (T57), et faire relire le texte par un juriste.

### Points à vérifier avec l'ARTCI (T45)

D'après le texte de la loi n° 2013-450 consulté (à confirmer sur la version officielle) :
- un traitement est en principe soumis à **déclaration préalable** à l'ARTCI ;
- une **autorisation préalable** est demandée notamment pour les traitements portant sur des
  **numéros de téléphone** — GestStock utilise le téléphone comme identifiant de connexion ;
- tout **transfert vers un pays tiers** (serveur hébergé hors de Côte d'Ivoire) demande aussi une
  **autorisation préalable**, ce qui pèse sur le choix de l'hébergeur (T27).


## Statistiques anonymes (exploitant)

But : suivre la croissance (nombre de ventes, montant) et l'usage de l'app sans pouvoir
identifier ni contacter personne. Annoncé dans la politique (version 2026-12-4).

**Ventes, toutes boutiques confondues** — `backend/app/services/platform_stats.py`
- Seuls des totaux sortent : ventes validées, montant, payé / impayé, panier moyen, annulations,
  nombre de boutiques actives, évolution, détail par jour, total depuis le lancement, nombre
  d'organisations et d'inscriptions. Aucun identifiant, nom de boutique ou de personne (testé).
- **Anonymat** : un total (période ou jour) qui réunit moins de `PLATFORM_STATS_MIN_STORES`
  boutiques (3 par défaut) est **masqué**. Au début, avec une ou deux boutiques, les montants
  restent donc masqués : c'est voulu.
- **Classement des produits** (20 premiers, par quantité ou par montant avec `--tri montant` /
  `tri=montant`) : un même produit est regroupé entre boutiques par code-barres (EAN/UPC), sinon
  par nom normalisé (« Riz 5 kg », « RIZ-5KG » → même produit) ; un produit sans code-barres
  rejoint le code-barres porté par le même nom ailleurs. Un produit n'apparaît que s'il a été
  vendu par au moins `PLATFORM_STATS_MIN_STORES` boutiques (un produit propre à une boutique la
  désignerait) ; le nombre de produits masqués est indiqué.
- Organisations de test exclues avec `PLATFORM_STATS_EXCLUDE_ORG_IDS` (à régler avant le lancement).
- Les mois terminés depuis 15 jours sont figés dans `platform_monthly_stats` (seulement s'ils
  réunissent assez de boutiques) : l'historique ne baisse pas quand un compte est effacé.
- Consultation :
  - terminal du serveur : `docker compose exec api python -m app.jobs.platform_stats [--period week|day] [--date AAAA-MM-JJ] [--json]` ;
  - ou `curl -H "X-Platform-Token: …" "https://api.<domaine>/api/v1/platform/stats?period=month&format=text"`.

**Utilisation de l'app** — `mobile/src/lib/usage.ts`, table `usage_counts`
- Compteurs par jour et par nom : `app:ouverture`, `ecran:<route>` (nom de route, jamais
  d'identifiant), `action:vente_enregistree_payee|impayee`, `action:vente_reglee`,
  `action:vente_annulee`, `action:scan_ajout_panier`, `action:scan_code_inconnu`,
  `action:rapport_export_pdf|xlsx`, `erreur:<route>:<TypeErreur>` (jamais le message).
- Envoi des jours terminés à l'ouverture et au retour dans l'app ; effacés du téléphone après
  envoi, abandonnés après 30 jours sans envoi. Côté serveur : `day, platform, app_version, name,
  count`, rien d'autre ; conservés `USAGE_STATS_RETENTION_DAYS` (730 j).
- Désactivable par l'utilisateur (Plus → Confidentialité, effet immédiat, compteurs en attente
  effacés, choix gardé après déconnexion) et côté serveur (`USAGE_STATS_ENABLED=false`).
