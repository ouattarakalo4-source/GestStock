# Infrastructure

Serveur, déploiement et sauvegardes des applications (GestStock en premier). Dossier autonome :
il pourra devenir un dépôt séparé sans modification.

| Phase | Guide | État |
|---|---|---|
| 1. Besoins et architecture | [documentation/01-architecture.md](documentation/01-architecture.md), [décisions et coûts](documentation/00-decisions-et-couts.md) | Validée (10/12/2026) |
| 2. Préparer et sécuriser le VPS | [documentation/02-preparation-vps.md](documentation/02-preparation-vps.md) | Prête, à lancer sur le VPS |
| 3. Dokploy, Traefik, Cloudflare | [documentation/03-dokploy-cloudflare.md](documentation/03-dokploy-cloudflare.md) | Prête, à lancer après la phase 2 |
| 4. Déployer GestStock | [documentation/04-deploiement-geststock.md](documentation/04-deploiement-geststock.md) | Prête, à lancer après la phase 3 |
| 5. Sauvegardes, restauration, supervision | — | À venir |
| 6. OpenTofu (OVHcloud, Cloudflare) | — | À venir |
| 7. Simulation de migration | — | À venir |

Démarrage rapide, dans l'ordre :

```bash
# Phase 2, sur le VPS (compte créé par OVHcloud)
bash infrastructure/scripts/preparer-vps.sh --check
bash infrastructure/scripts/preparer-vps.sh
# Phase 3, sur le VPS (compte d'administration)
bash infrastructure/scripts/installer-dokploy.sh
# Phase 3, depuis le PC : réglages Cloudflare (simulation, puis --appliquer)
bash infrastructure/scripts/configurer-cloudflare.sh --domaine <domaine> --ip <IP>
# Phase 4, depuis le PC : secrets, puis configuration dans Dokploy (guide 04), puis contrôle
bash infrastructure/scripts/generer-env-production.sh --domaine <domaine>
bash infrastructure/scripts/verifier-production.sh --domaine <domaine> --ip <IP>
```

Contenu :

```
infrastructure/
├── ansible/            # rôles base, utilisateurs, docker, parefeu, ssh, dokploy ; playbooks et vérifications
├── environments/       # modèles par environnement (admin.yml, api.env, db.env non versionnés)
├── scripts/            # preparer-vps, installer-dokploy, configurer-cloudflare,
│                       # generer-env-production, verifier-production
└── documentation/
```

Aucun secret dans ce dossier : clés privées, mots de passe et jetons restent hors de Git.
