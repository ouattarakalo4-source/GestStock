# Données personnelles, conservation et suppression (T28)

Cadre : loi n° 2013-450 du 19 juin 2013 (Côte d'Ivoire) — droits d'accès, de rectification,
d'opposition et de suppression ; durée de conservation limitée. Autorité : ARTCI.

GestStock ne contient **aucune donnée de client des boutiques** (ventes anonymes). Les données
personnelles sont celles des **propriétaires et de leurs employés**.

## Ce qui est stocké

| Donnée | Où | Personnelle | Conservation |
|---|---|---|---|
| Nom, téléphone, e-mail | `users` | Oui | Tant que le compte existe |
| Mot de passe | `users.password_hash` (bcrypt) | Secret | Tant que le compte existe |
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
