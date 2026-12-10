# Phase 1 — Analyse des besoins et architecture

Statut : **validé le 10/12/2026** (options recommandées retenues, voir section 11). Phase 2 : [02-preparation-vps.md](02-preparation-vps.md).

**Hébergeur retenu (10/12/2026) : OVHcloud, gamme VPS**, datacenter en France.
Conséquence ARTCI : le serveur est hors de Côte d'Ivoire → **autorisation préalable de transfert**
à obtenir auprès de l'ARTCI (T45, plateforme CERTINUM) **avant d'y mettre les données de vrais
commerçants**. Les tests avec nos propres données de démonstration peuvent commencer avant.

**Cloudflare ajouté (10/12/2026)** : DNS, proxy devant l'API (HTTPS au plus près des utilisateurs,
point de présence à Abidjan, protection DDoS, pare-feu applicatif) et Cloudflare Access devant
l'interface Dokploy. Les sauvegardes restent **chez un autre fournisseur** que Cloudflare et OVHcloud.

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
    A[Admin : Koffi]
  end

  subgraph CF["Cloudflare (gratuit)"]
    DNS[(DNS du domaine<br/>géré par API)]
    PX[Proxy · point de présence Abidjan<br/>HTTPS · DDoS · WAF]
    ACC[Cloudflare Access<br/>connexion par e-mail]
  end

  subgraph VPS["VPS OVHcloud — France (Ubuntu 24.04 LTS)"]
    FW[Pare-feu UFW<br/>80/443 : Cloudflare seulement<br/>22 : SSH par clé]
    subgraph Dokploy["Dokploy (Docker Swarm)"]
      T[Traefik<br/>certificat d'origine]
      API[API GestStock<br/>FastAPI]
      PG[(PostgreSQL 16<br/>volume persistant)]
      UI[Interface Dokploy]
    end
  end

  S3[(Sauvegardes chiffrées<br/>Scaleway ou Backblaze B2<br/>fournisseur séparé)]
  GH[GitHub<br/>code + Actions]
  REG[(Registre d'images<br/>GHCR)]
  UP[Surveillance externe<br/>de disponibilité]

  P -- HTTPS --> PX
  PX -- HTTPS Full strict --> FW --> T --> API --> PG
  A -- HTTPS --> ACC --> FW --> T --> UI
  A -- SSH par clé --> FW
  DNS -. résout .-> PX
  GH -- construit et publie --> REG
  GH -- webhook de déploiement --> UI
  REG -- image --> API
  PG -- sauvegarde chiffrée planifiée --> S3
  Dokploy -- sauvegarde de la configuration --> S3
  UP -- vérifie /health --> PX
```


### Les couches

| Couche | Rôle | Outil | Portable ? |
|---|---|---|---|
| **A. Fournisseur** | Créer le VPS, l'IP, le disque | OpenTofu avec le provider officiel OVHcloud (`providers/ovh/`) ; fiche manuelle pour les hébergeurs sans API | Isolée dans `providers/` : seule partie qui change d'un hébergeur à l'autre |
| **Réseau** | DNS, HTTPS public, filtrage des attaques, accès admin | Cloudflare (DNS, proxy, Access) | Oui : changer de VPS = changer une IP d'origine dans Cloudflare |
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

### Cloudflare : DNS, proxy et accès administrateur

- **DNS** : gratuit, rapide, piloté par API (module OpenTofu officiel). Le domaine n'est lié ni à
  OVHcloud ni à un autre hébergeur.
- **Proxy devant l'API** (« nuage orange ») : la connexion HTTPS s'établit au point de présence
  Cloudflare d'Abidjan, plus rapide pour les téléphones ; protection DDoS et pare-feu applicatif
  gratuits ; l'adresse IP du VPS n'est pas publique.
- **Migration** : changer de VPS revient à changer l'adresse d'origine dans Cloudflare ; c'est
  immédiat pour les utilisateurs, sans attendre la propagation du DNS.
- **Cloudflare Access** devant `deploy.<domaine>` : il faut s'identifier par e-mail avant même
  d'atteindre l'interface Dokploy (gratuit sous 50 utilisateurs).
- **Mode SSL « Full (strict) »** : chiffré de bout en bout, Cloudflare vérifie le certificat du
  serveur (certificat d'origine Cloudflare installé dans Traefik, valable 15 ans, ou Let's Encrypt).

Ce qu'on **ne** confie **pas** à Cloudflare :
- **les sauvegardes** : si le compte Cloudflare était bloqué ou piraté, on perdrait en même temps
  l'accès au service et les sauvegardes. Elles vont chez un fournisseur séparé ;
- **Cloudflare Tunnel** (aucun port ouvert) pour l'instant : il rendrait l'API entièrement dépendante
  de Cloudflare. À réévaluer plus tard ; le pare-feu limité aux adresses Cloudflare donne déjà
  l'essentiel de la protection.

Points à régler (intégrés aux phases 2 et 3) :
- **Pare-feu** : ports 80/443 ouverts **uniquement** aux plages d'adresses publiées par Cloudflare
  (mises à jour par Ansible), sinon on pourrait contourner Cloudflare et usurper une IP.
- **IP réelle des utilisateurs** : Traefik fait confiance aux en-têtes de Cloudflare seulement ;
  l'API lit `CF-Connecting-IP` (`TRUST_PROXY=true`, `CLIENT_IP_HEADER=CF-Connecting-IP`) pour la
  limitation des tentatives de connexion.
- **ARTCI** : en mode proxy, Cloudflare déchiffre le trafic (dont les identifiants de connexion) :
  c'est un **sous-traitant hors de Côte d'Ivoire**, à inclure dans la demande d'autorisation (T45)
  et dans la politique de confidentialité (`PRIVACY_HOSTING`).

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

- **DNS chez Cloudflare**, indépendant de l'hébergeur : le domaine est acheté chez un bureau
  d'enregistrement, puis ses serveurs de noms sont pointés vers Cloudflare. Changer de VPS =
  changer l'adresse d'origine de l'enregistrement dans Cloudflare.
- Enregistrements **proxifiés** (nuage orange) pour `api` et `deploy` : changement d'origine pris en
  compte immédiatement. Enregistrements non proxifiés (SSH, supervision) avec un TTL court (300 s).
- **Noms prévus** : `api.<domaine>` (API GestStock), `deploy.<domaine>` (interface Dokploy, accès
  restreint), `status.<domaine>` (page de disponibilité, optionnelle).
- **Certificats** : côté public, Cloudflare (automatique). Côté serveur, certificat d'origine
  Cloudflare dans Traefik (copié avec la configuration lors d'une migration, rien à redemander).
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
- Pare-feu UFW : 22 (SSH) ouvert ; **80 et 443 ouverts seulement aux adresses de Cloudflare** ;
  l'interface Dokploy (port 3000) n'est **pas** exposée : elle passe par `deploy.<domaine>`,
  protégé par Cloudflare Access.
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
├── providers/                    # SEULE partie propre à chaque fournisseur
│   ├── ovh/                      # OpenTofu : VPS OVHcloud
│   ├── cloudflare/               # OpenTofu : DNS, réglages SSL, Access
│   └── manuel/                   # fiche de création pour les hébergeurs sans API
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
| Nom de domaine **.com** (bureau d'enregistrement séparé, ex. Porkbun) | ≈ 11 $ par an (≈ 550 FCFA / mois) | DNS confié à Cloudflare ; le prix du .com augmente d'environ 7 % par an jusqu'en 2030 |
| Cloudflare (DNS, proxy, WAF, Access) | 0 FCFA | Offre gratuite |
| Dokploy, GitHub Actions, GHCR, surveillance externe | 0 FCFA | Offres gratuites suffisantes au départ |
| **Total** | **≈ 5 300 FCFA HT / mois** en production (≈ 7 800 avec le VPS de test) | Prix affichés en décembre 2026, 1 € = 655,957 FCFA ; TVA selon le pays du compte OVHcloud |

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

## 11. Décisions

Prises (le détail et les coûts sont dans [00-decisions-et-couts.md](00-decisions-et-couts.md)) :
- **Hébergeur : OVHcloud VPS-2** (France, Ubuntu 24.04). Pas de VPS de test permanent : les phases 2
  à 6 se font sur le VPS-2 tant qu'il ne contient pas de données réelles ; un VPS-1 loué un mois pour
  la simulation de migration (phase 7).
- **Réseau : Cloudflare** pour le DNS, le proxy de l'API et l'accès à Dokploy.
- **Domaine : un .com**, acheté chez un bureau d'enregistrement **séparé** de Cloudflare et
  d'OVHcloud (ex. Porkbun), avec ses serveurs de noms pointés vers Cloudflare.
- **Dokploy** pour les déploiements, **Ansible** pour le serveur, test de restauration indépendant.
- **Dossier `infrastructure/`** dans le dépôt GestStock pour l'instant ; il est autonome (aucun lien
  vers le reste du dépôt) et pourra devenir un dépôt séparé sans modification.
- **Sauvegardes : Backblaze B2** (région UE).
- **Supervision légère au départ**, Prometheus/Grafana/Loki sur un VPS de supervision plus tard.
- **RPO 1 h / RTO 4 h**.
