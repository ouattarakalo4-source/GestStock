# Phase 1 — Analyse des besoins et architecture

Statut : **proposition, à valider** avant la phase 2 (préparation et sécurisation du VPS).

**Hébergeur retenu (10/12/2026) : OVHcloud, gamme VPS**, datacenter en France.
Conséquence ARTCI : le serveur est hors de Côte d'Ivoire → **autorisation préalable de transfert**
à obtenir auprès de l'ARTCI (T45, plateforme CERTINUM) **avant d'y mettre les données de vrais
commerçants**. Les tests avec nos propres données de démonstration peuvent commencer avant.

Objectif : héberger GestStock puis d'autres applications sur une infrastructure portable,
reconstructible sur un nouveau VPS avec peu d'interventions, sans perdre de données et sans
dépendre des fonctions propres à un hébergeur.

---

## 1. Besoins

### Ce qu'on héberge au départ

| Élément | Détail | Ressources |
|---|---|---|
| API GestStock | FastAPI (image Docker du dossier `backend/`) | ~150 Mo de RAM |
| Base GestStock | PostgreSQL 16 | ~200 Mo de RAM, quelques Go de disque la première année |
| Plateforme de déploiement | Dokploy (interface, Traefik, sa propre base) | ~1 Go de RAM au repos |
| Plus tard | Autres applications (React/Vite, autres API), Redis si besoin | selon l'app |

L'application mobile est **hors ligne d'abord** : les téléphones gardent les ventes non envoyées
et les renvoient quand le serveur revient. Une coupure courte du serveur (migration, panne) ne fait
donc pas perdre de ventes ; elle retarde seulement la synchronisation.

### Contraintes

1. **Portabilité** : changer d'hébergeur ou de datacenter sans reconstruire les applications.
2. **Données hors du VPS** : sauvegardes chiffrées stockées ailleurs que sur le serveur.
3. **Loi ivoirienne (ARTCI)** : un transfert de données personnelles hors de Côte d'Ivoire demande
   une autorisation préalable. Cela concerne le **serveur** *et* les **sauvegardes** (voir §6).
4. **Petite équipe** : peu de temps d'administration → privilégier un outil qui fait le travail
   courant (déploiements, certificats, sauvegardes), et de l'automatisation pour le reste.
5. **Budget** : un seul VPS au départ (2 à 4 vCPU, 4 Go de RAM).

---

## 2. Architecture retenue

```mermaid
flowchart LR
  subgraph Utilisateurs
    P[Téléphones GestStock<br/>hors ligne d'abord]
    A[Admin : Koffi<br/>SSH par clé + interface Dokploy]
  end

  DNS[(DNS indépendant<br/>de l'hébergeur<br/>TTL court)]

  subgraph VPS["VPS — hébergeur interchangeable (Ubuntu 24.04 LTS)"]
    FW[Pare-feu UFW<br/>22 · 80 · 443]
    subgraph Dokploy["Dokploy (Docker Swarm)"]
      T[Traefik<br/>HTTPS Let's Encrypt]
      API[API GestStock<br/>FastAPI]
      PG[(PostgreSQL 16<br/>volume persistant)]
      UI[Interface Dokploy<br/>accès restreint]
    end
    MON[Agent de supervision<br/>ressources + journaux]
  end

  S3[(Stockage de sauvegardes<br/>compatible S3, chiffré<br/>autre fournisseur)]
  GH[GitHub<br/>code + Actions]
  REG[(Registre d'images<br/>GHCR)]
  UP[Surveillance externe<br/>de disponibilité]

  P -- HTTPS --> DNS --> FW --> T --> API --> PG
  A -- SSH --> FW
  A -- HTTPS --> UI
  GH -- construit et publie --> REG
  GH -- webhook de déploiement --> UI
  REG -- image --> API
  PG -- sauvegarde chiffrée planifiée --> S3
  Dokploy -- sauvegarde de la configuration --> S3
  UP -- vérifie /health --> T
```

### Les couches

| Couche | Rôle | Outil | Portable ? |
|---|---|---|---|
| **A. Fournisseur** | Créer le VPS, l'IP, le disque | OpenTofu avec le provider officiel OVHcloud (`providers/ovh/`) ; fiche manuelle pour les hébergeurs sans API | Isolée dans `providers/` : seule partie qui change d'un hébergeur à l'autre |
| **B. Serveur** | Ubuntu, utilisateurs, SSH, pare-feu, mises à jour, Docker | Ansible | Oui : n'importe quel Ubuntu 24.04 |
| **C. Plateforme** | Déployer, router, HTTPS, bases, sauvegardes | Dokploy (Traefik + Docker Swarm) | Oui : s'installe partout, se restaure depuis S3 |
| **D. Applications** | Une pile Docker Compose par app, variables d'environnement | Docker Compose dans Dokploy | Oui : fichiers dans Git, images dans un registre |
| **E. Données** | PostgreSQL, volumes, sauvegardes chiffrées hors VPS, tests de restauration | Sauvegardes Dokploy + script de test de restauration | Oui : stockage S3 standard |
| **F. Supervision** | Ressources, journaux, alertes, disponibilité | Supervision Dokploy + surveillance externe ; Prometheus/Grafana/Loki plus tard | Oui |

---

## 3. Choix technologiques justifiés

### Dokploy : la plateforme de déploiement

Dokploy est une plateforme d'hébergement (PaaS) open source qu'on installe sur son propre serveur.
Elle repose sur Docker Swarm et installe Traefik, qui gère le routage et les certificats HTTPS.
Le cœur du code est sous licence Apache 2.0 depuis janvier 2026 ; seules des fonctions
d'entreprise (SSO, journaux d'audit, rôles personnalisés, marque blanche) demandent une licence
payante — aucune ne nous est nécessaire.

Ce qu'il fait à notre place :
- **déploiement** d'applications et de piles Docker Compose, avec historique et retour à une version précédente ;
- **Traefik + HTTPS** automatiques par domaine (remplace l'écriture à la main de la configuration Traefik demandée dans le cahier) ;
- **sauvegardes planifiées** des bases (PostgreSQL) et des volumes vers un stockage compatible S3, avec durée de conservation, et **restauration** depuis l'interface ;
- **sauvegarde de sa propre configuration** (projets, domaines, variables) vers S3 : c'est la pièce clé de la migration ;
- **supervision** de base (processeur, mémoire, disque, réseau) avec seuils d'alerte.

Ce qu'on garde en dehors de Dokploy, pour ne pas en dépendre :
- la **préparation du serveur** (Ansible) : Dokploy ne sécurise pas SSH ni le pare-feu ;
- les **fichiers Compose et `.env.example`** des applications, versionnés dans Git ;
- un **test de restauration automatique** (script indépendant) : une sauvegarde n'existe vraiment que si on sait la relire ;
- la **surveillance externe** : si le VPS tombe, sa propre supervision tombe avec lui.

Si un jour on quitte Dokploy, les applications restent des images Docker et des fichiers Compose :
on peut les relancer avec `docker compose` et un Traefik configuré à la main.

### Ubuntu Server 24.04 LTS
Version longue durée (support standard jusqu'en 2029), proposée par tous les hébergeurs,
recommandée par Dokploy.

### Ansible (couche serveur)
Décrit l'état voulu du serveur (utilisateurs, SSH, pare-feu, mises à jour automatiques, Docker,
Dokploy) ; relançable sans effet si tout est déjà en place. Fonctionne sur n'importe quel VPS
joignable en SSH : c'est ce qui rend la reconstruction rapide.

### OpenTofu (couche fournisseur), seulement là où c'est utile
OpenTofu (version libre de Terraform) crée le VPS par l'API de l'hébergeur. **Les hébergeurs
locaux en Côte d'Ivoire n'ont en général pas d'API ni de module OpenTofu** : pour eux, une fiche
de création manuelle (5 minutes) remplace OpenTofu. Les modules OpenTofu seront écrits pour les
hébergeurs qui en ont (Hetzner, OVHcloud…) si on en utilise un.

### GitHub Actions + GHCR (intégration et déploiement continus)
Les images Docker sont construites **sur GitHub**, pas sur le VPS (4 Go de RAM : une construction
pendant que l'API tourne la ralentirait). Elles sont publiées dans GHCR (registre de GitHub),
puis Dokploy est prévenu par webhook et déploie la nouvelle version. Les images ne contiennent
aucune donnée personnelle.

### Sauvegardes : sauvegardes intégrées de Dokploy + test de restauration
- PostgreSQL : `pg_dump` planifié par Dokploy vers le stockage S3, compressé.
- Volumes et configuration Dokploy : sauvegardes Dokploy vers le même stockage.
- Chiffrement : le stockage est chiffré côté fournisseur, et l'accès se fait en HTTPS avec des clés
  dédiées. Pour un chiffrement que seul nous contrôlons, la phase 5 ajoute Restic (chiffrement
  avant envoi) pour les fichiers de configuration et une copie hebdomadaire de la base.
- Test : un script récupère la dernière sauvegarde, la restaure dans une base PostgreSQL jetable
  et vérifie des comptes de lignes ; il tourne chaque semaine et alerte en cas d'échec.

### Supervision : légère au départ
Prometheus + Grafana + Loki demandent environ 1 à 1,5 Go de RAM : sur un VPS de 4 Go qui fait
déjà tourner Dokploy, l'API et PostgreSQL, ce serait la moitié de la mémoire restante.
Au départ :
- supervision Dokploy (ressources, seuils d'alerte) ;
- surveillance **externe** de `/health` toutes les minutes, avec alerte par e-mail ou Telegram ;
- surveillance des **tâches de sauvegarde** (une alerte si la sauvegarde du jour n'a pas eu lieu) ;
- journaux applicatifs en JSON (déjà en place, T26), rotation Docker.

Prometheus/Grafana/Loki arrivent avec un **deuxième VPS dédié à la supervision** (phase
d'évolution), qui surveille les autres serveurs de l'extérieur.

### Redis
Pas nécessaire pour GestStock aujourd'hui. Dokploy sait en déployer un en un clic quand une
application en aura besoin.

### Secrets
- Jamais dans Git. Dans Git : seulement des fichiers `.env.example`.
- Variables des applications : dans Dokploy (sauvegardées avec sa configuration, chiffrées sur S3).
- Variables d'Ansible (mot de passe d'un compte, jetons) : Ansible Vault.
- Jetons de GitHub Actions : secrets du dépôt GitHub.
- Une copie de secours des secrets essentiels dans un gestionnaire de mots de passe (Bitwarden ou équivalent), hors du serveur.

---

## 4. Objectifs de reprise (RPO / RTO)

| | Objectif | Comment |
|---|---|---|
| **RPO** (données perdues au pire) | **1 heure** côté serveur | Sauvegarde de la base toutes les heures (48 gardées) + une par jour (30 gardées) + une par semaine (12 gardées). Les téléphones gardent en plus leurs opérations non envoyées. |
| **RTO** (temps pour revenir en ligne) | **4 heures** sur un nouveau VPS | Ansible (≈ 20 min) + installation Dokploy + restauration de sa configuration et de la base depuis S3 (≈ 30 min) + changement DNS (TTL de 5 min). La marge couvre la commande du VPS et les imprévus. |

Ces objectifs sont réalistes pour une petite infrastructure à un seul VPS ; ils seront mesurés
lors de la simulation de migration (phase 7).

---

## 5. Réseau, domaine et migrations

- **DNS indépendant de l'hébergeur** : les enregistrements sont gérés chez le bureau
  d'enregistrement du domaine ou un service DNS dédié, jamais chez l'hébergeur du VPS. Changer de
  VPS = changer une adresse IP dans le DNS.
- **TTL court (300 s)** sur les enregistrements de l'API, pour qu'un changement d'IP soit pris en
  compte en quelques minutes.
- **Noms prévus** : `api.<domaine>` (API GestStock), `deploy.<domaine>` (interface Dokploy, accès
  restreint), `status.<domaine>` (page de disponibilité, optionnelle).
- **Certificats** : Let's Encrypt via Traefik ; sur le nouveau VPS, ils sont redemandés
  automatiquement dès que le DNS pointe vers lui.
- **L'app mobile n'utilise que le nom de domaine**, jamais une adresse IP : une migration ne
  demande aucune mise à jour de l'app.

---

## 6. Où stocker les sauvegardes

La sauvegarde quotidienne incluse avec les VPS OVHcloud est utile (restaurer le disque entier
après une erreur), mais elle est répliquée **dans le même datacenter** et liée au même compte :
elle ne protège ni d'un incident du datacenter, ni d'un litige ou d'une suspension de compte, ni
d'une migration vers un autre hébergeur. Les sauvegardes applicatives (base, configuration
Dokploy) vont donc **chez un autre fournisseur**, dans un stockage compatible S3.

Le serveur étant déjà hors de Côte d'Ivoire (transfert à autoriser), le stockage des sauvegardes
est simplement **ajouté à la même demande d'autorisation ARTCI**.

| Option | Commentaire |
|---|---|
| **1. Stockage objet européen d'un autre fournisseur** (Scaleway, Backblaze B2 région UE, Cloudflare R2…) | Recommandé : indépendant d'OVHcloud, dans un pays au niveau de protection comparable, coût faible |
| 2. Second hébergeur ivoirien (petit VPS + MinIO) | Garde une copie en Côte d'Ivoire ; plus de maintenance |
| 3. Object Storage OVHcloud | À éviter comme copie unique : même fournisseur que le serveur |

## 7. Sécurité (vue d'ensemble, détaillée en phase 2)

- SSH **par clé uniquement**, connexion directe en `root` désactivée, utilisateur d'administration dédié.
- Pare-feu UFW : seulement 22 (SSH), 80 et 443 ouverts ; l'interface Dokploy (port 3000) n'est
  **pas** exposée directement : elle passe par `deploy.<domaine>` en HTTPS, avec liste d'IP
  autorisées ou accès par tunnel SSH.
- Attention : Docker modifie lui-même les règles du pare-feu. Les ports des conteneurs ne sont donc
  **jamais publiés** sur l'hôte (sauf 80/443 par Traefik) ; PostgreSQL reste sur le réseau Docker interne.
- Mises à jour de sécurité automatiques (`unattended-upgrades`), redémarrage planifié si nécessaire.
- Fail2ban sur SSH.
- Moindre privilège : jetons GitHub limités à la publication d'images, clés S3 limitées au seul
  compartiment de sauvegarde.
- Côté application, déjà en place : HTTPS, limitation des tentatives de connexion, journaux sans
  secret, `TRUST_PROXY=true` derrière Traefik.

---

## 8. Organisation du dépôt

Proposition : un **dépôt séparé `infrastructure`**, puisqu'il hébergera plusieurs applications.
Le dépôt GestStock garde son `Dockerfile` et le workflow qui construit et publie son image.

```
infrastructure/
├── README.md                     # démarrage rapide, index des guides
├── documentation/
│   ├── 01-architecture.md        # ce document
│   ├── 02-preparation-vps.md     # phase 2
│   ├── 03-dokploy.md             # phase 3
│   ├── 04-deployer-une-application.md
│   ├── 05-sauvegardes-restauration.md
│   ├── 06-supervision.md
│   ├── 07-migration.md
│   └── checklist-securite.md
├── providers/                    # SEULE partie propre à chaque hébergeur
│   ├── manuel/                   # fiche de création pour les hébergeurs sans API
│   └── hetzner/ … ovh/           # modules OpenTofu, si utilisés
├── ansible/
│   ├── ansible.cfg
│   ├── inventories/
│   │   ├── staging/hosts.yml
│   │   └── production/hosts.yml
│   ├── group_vars/               # variables communes ; secrets dans des fichiers Vault
│   ├── roles/
│   │   ├── base/                 # paquets, fuseau, mises à jour automatiques
│   │   ├── utilisateurs/         # compte admin, clés SSH
│   │   ├── ssh/                  # durcissement SSH, fail2ban
│   │   ├── parefeu/              # UFW
│   │   ├── docker/               # Docker Engine officiel
│   │   └── dokploy/              # installation et vérification
│   └── playbooks/
│       ├── site.yml              # tout le serveur
│       └── verification.yml      # contrôles après installation
├── apps/
│   └── geststock/
│       ├── docker-compose.yml    # pile utilisée par Dokploy
│       ├── .env.example
│       └── README.md             # domaines, sauvegardes, réglages Dokploy
├── backups/
│   ├── test-restauration.sh      # restaure la dernière sauvegarde dans une base jetable
│   └── restic/                   # copie chiffrée indépendante (phase 5)
├── monitoring/                   # surveillance externe, puis Prometheus/Grafana/Loki
├── scripts/
│   ├── preflight.sh              # vérifie qu'un nouveau VPS est prêt
│   └── migration/                # étapes de migration VPS A → VPS B
└── environments/
    ├── staging/                  # variables non secrètes par environnement
    └── production/
```

---

## 9. Coût mensuel estimé

| Poste | Estimation | Remarque |
|---|---|---|
| VPS principal OVHcloud **VPS-2** (4 vCores, 8 Go, 75 Go NVMe) | ≈ 4 730 FCFA HT (7,21 € HT) | Recommandé : marge pour Dokploy, l'API, PostgreSQL et la croissance |
| *ou* OVHcloud **VPS-1** (2 vCores, 4 Go, 40 Go NVMe) | ≈ 2 500 FCFA HT (3,81 € HT) | Suffit au départ ; idéal comme **VPS de test** pour la phase 2 |
| Stockage des sauvegardes (option 1) | 0 à ≈ 1 000 FCFA | Quelques Go la première année |
| Nom de domaine | quelques milliers de FCFA par an | Selon l'extension (.ci, .com) |
| DNS, Dokploy, GitHub Actions, GHCR, surveillance externe | 0 FCFA | Offres gratuites suffisantes au départ |
| **Total** | **≈ 5 000 à 7 500 FCFA HT / mois** (production + VPS de test) | Prix OVHcloud affichés en décembre 2026, 1 € = 655,957 FCFA |

---

## 10. Évolution vers plusieurs VPS

1. **Aujourd'hui** : 1 VPS (Dokploy + applications + bases) + stockage de sauvegardes séparé.
2. **Plus de trafic** : base de données sur un VPS dédié ; Dokploy ajoute des serveurs distants
   pour les applications (Docker Swarm), Traefik répartit la charge.
3. **Supervision dédiée** : un petit VPS avec Prometheus, Grafana, Loki et la surveillance de
   disponibilité, qui surveille tous les autres serveurs.
4. **Préproduction** : un VPS `staging` reconstruit avec les mêmes rôles Ansible, pour tester
   les mises à jour avant la production.

---

## 11. Décisions à valider avant la phase 2

1. **Dokploy** comme plateforme de déploiement (au lieu de Traefik et Compose configurés à la main) — avec Ansible pour le serveur et un test de restauration indépendant.
2. **Dépôt séparé `infrastructure`** (recommandé) ou dossier `infrastructure/` dans le dépôt GestStock.
3. **Stockage des sauvegardes** : option 1 (second hébergeur ivoirien), 2 (international + autorisation ARTCI) ou 3.
4. **Supervision légère au départ**, Prometheus/Grafana/Loki avec un VPS de supervision plus tard.
5. **RPO 1 h / RTO 4 h**.
6. ~~Hébergeur~~ : **OVHcloud** (décidé). Commander un **VPS-1 de test** (Ubuntu 24.04) pour la
   phase 2 ; le VPS de production (VPS-2) se commande quand la phase 4 est prête.
