# Infrastructure

Serveur, déploiement et sauvegardes des applications (GestStock en premier). Dossier autonome :
il pourra devenir un dépôt séparé sans modification.

| Phase | Guide | État |
|---|---|---|
| 1. Besoins et architecture | [documentation/01-architecture.md](documentation/01-architecture.md), [décisions et coûts](documentation/00-decisions-et-couts.md) | Validée (10/12/2026) |
| 2. Préparer et sécuriser le VPS | [documentation/02-preparation-vps.md](documentation/02-preparation-vps.md) | Prête, à lancer sur le VPS |
| 3. Dokploy, Traefik, Cloudflare | — | À venir |
| 4. Déployer GestStock | — | À venir |
| 5. Sauvegardes, restauration, supervision | — | À venir |
| 6. OpenTofu (OVHcloud, Cloudflare) | — | À venir |
| 7. Simulation de migration | — | À venir |

Démarrage rapide (phase 2), sur le VPS :

```bash
bash infrastructure/scripts/preparer-vps.sh --check
bash infrastructure/scripts/preparer-vps.sh
```

Contenu :

```
infrastructure/
├── ansible/            # rôles base, utilisateurs, docker, parefeu, ssh ; playbooks site et verification
├── environments/       # valeurs propres à un environnement (admin.yml non versionné)
├── scripts/            # preparer-vps.sh
└── documentation/
```

Aucun secret dans ce dossier : clés privées, mots de passe et jetons restent hors de Git.
