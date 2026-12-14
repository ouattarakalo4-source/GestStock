# Prochaines étapes (point du 10 décembre 2026, soir)

Liste tenue à jour à chaque étape ; le suivi détaillé est dans Notion (« GestStock — Backlog MVP »).

## Fait ce soir

| Commit | Contenu |
|---|---|
| 8d13977 | Infrastructure phase 2 : Ansible (système, compte admin par clé, Docker, pare-feu limité à Cloudflare, SSH durci, fail2ban), script `infrastructure/scripts/preparer-vps.sh`, guide `infrastructure/documentation/02-preparation-vps.md` |
| 65fcdb3 | Politique 2026-12-2 : sauvegardes (prestataire, durée), Cloudflare, transfert ARTCI conditionné |
| 0cb8bb3 | Statistiques anonymes : ventes et montants toutes boutiques (masqués sous 3 boutiques), compteurs d'utilisation de l'app désactivables, politique 2026-12-3 |
| 6ad9e97 | Classement anonyme des produits les plus vendus (vendus dans au moins 3 boutiques), politique 2026-12-4 |

## Fait le 11 décembre

- Feuilles du bas au-dessus du clavier, bouton retour sans « (tabs) ».
- Mots de passe hachés avec Argon2id (anciens comptes bcrypt convertis à la connexion).
- Création de mot de passe guidée : jauge 5 niveaux, critères en direct, générateur, confirmation,
  mêmes règles vérifiées par le serveur, refus du HTTP dans la version publiée.

## Vérification du 14 décembre

- Serveur : 118 tests passent ; base de données à jour (aucune migration manquante) ; aucune faille
  connue dans les dépendances Python (pip-audit).
- App : types vérifiés, règle des mots de passe identique au serveur (38 cas), expo-doctor 18/20
  (les 2 autres demandent les serveurs d'Expo, injoignables depuis l'environnement de test).
  npm audit : 3 alertes « modérées » dans un outil de construction d'Expo (minimatch), sans effet
  sur l'app installée ; seule « correction » proposée : revenir à Expo 52, à ne pas faire.
- Ansible (phase 2) : ansible-lint sans erreur.
- Corrigé : un test de rapport dépendait de la date du jour (annulation datée « maintenant »).

## Fait le 14 décembre (soir)

- T41 : 72 tests de sécurité automatiques (isolement des boutiques, sessions volées ou expirées,
  données piégées) et 6 corrections côté serveur.
- T47 : guide d'utilisation pour les commerçants (Claude Doc « Guide d'utilisation GestStock »).
- Infrastructure phases 3 et 4 prêtes à lancer :
  - `installer-dokploy.sh` (Dokploy v0.31.12 vérifié par SHA-256, port 3000 fermé, vérifications) ;
  - `configurer-cloudflare.sh` (DNS proxifié, Full strict, TLS 1.2+, HTTPS forcé, limitation sur
    `/api/v1/auth/`), simulation par défaut ;
  - `generer-env-production.sh` (secrets neufs, fichiers hors Git) et modèle `api.env.example` ;
  - `verifier-production.sh` (contrôle complet vu d'Internet, dont l'accès direct refusé) ;
  - image Docker de l'API durcie (compte sans droits, contrôle de santé), `/docs` et
    `/openapi.json` fermés en production ; guides 03 et 04 dans `infrastructure/documentation/`.

## Actions de Koffi (bloquantes)

1. **Acheter le domaine .com** (Porkbun), créer le compte **Cloudflare** et y ajouter le domaine.
2. **Clé SSH** sur le PC (`ssh-keygen -t ed25519`), puis **commander le VPS-2 OVHcloud** (Ubuntu 24.04, France) en collant la clé publique.
3. Sur le VPS : `bash infrastructure/scripts/preparer-vps.sh --check`, puis sans `--check` ; tester `ssh koffi@IP` dans une 2e fenêtre ; envoyer l'IP et le résultat de la vérification (jamais de mot de passe).
   Ensuite, dans l'ordre : `installer-dokploy.sh` (guide 03), Cloudflare (guide 03), déploiement (guide 04).
   Comptes à créer avant : **Backblaze B2** (sauvegardes, région EU), Cloudflare Zero Trust (gratuit).
4. **Reconstruire l'APK** (`npx eas-cli@latest build -p android --profile preview` depuis `mobile`, compte kalo19s-team), puis `git stash drop`.
5. **T44** : nom du responsable du traitement et adresse de contact.
6. **T45** : demande ARTCI sur CERTINUM (transfert hors de Côte d'Ivoire, numéros de téléphone).
7. **Compte Google Play** (25 $) et recrutement de 12 testeurs pour le test fermé de 14 jours.
8. **T06** : inviter les collaborateurs et protéger `main` sur GitHub.

## Décisions en attente

- Export PDF / Excel dans l'offre gratuite (actuellement : non).
- Seuil d'anonymat des statistiques (`PLATFORM_STATS_MIN_STORES`, 3 par défaut).

## Réglages avant le lancement

- `PLATFORM_STATS_TOKEN` (secret), `PLATFORM_STATS_EXCLUDE_ORG_IDS` (organisations de test).
- Valeurs `PRIVACY_*` de production (modèle dans `backend/.env.example`), `TRUST_PROXY=true` et
  `CLIENT_IP_HEADER=CF-Connecting-IP` derrière Cloudflare.

## Suite technique

| Étape | Contenu |
|---|---|
| Infra phases 3 et 4 | Prêtes : à lancer dès que le VPS existe (guides 03 et 04) |
| Infra phase 5 | Sauvegardes horaires configurées en phase 4 ; reste : test de restauration chronométré, sauvegarde de Dokploy lui-même, Authenticated Origin Pulls, procédure qui **refait les effacements** après une restauration, supervision légère |
| Infra phase 6 | OpenTofu (OVHcloud, Cloudflare) |
| Infra phase 7 | Simulation de migration sur un VPS-1 loué un mois, chronométrée |
| Tests | T38 à T43 sur l'APK et avec des commerçants ; test de charge avant le lancement |
| Plus tard | T57 fournisseur SMS et SMTP, T54 composants Figma, T46 publication |
