# Phase 1 — Analyse des besoins et architecture

Statut : **proposition à valider** (10 décembre 2026). Aucune configuration n'est appliquée à
cette phase : on fixe les choix, puis chaque phase suivante livre des fichiers opérationnels.

## 1. Besoins

### Ce qu'on héberge

| Application | Composants | État |
|---|---|---|
| GestStock | API FastAPI, PostgreSQL 16, tâche d'effacement automatique (intégrée à l'API) | Prête (49 tests) |
| Applications futures | API, front web React/Vite (fichiers statiques), base PostgreSQL propre à chaque app | Emplacement réservé |

L'app mobile GestStock n'est pas hébergée : elle parle à l'API en HTTPS. Elle fonctionne hors
ligne et garde sur le téléphone les opérations pas encore envoyées.

### Contraintes qui pilotent les choix

1. **Portabilité** : changer de fournisseur ou de datacenter sans reconstruire les applications
   ni perdre de données.
2. **ARTCI (loi n° 2013-450)** : un serveur hors de Côte d'Ivoire est un transfert de données
   soumis à autorisation préalable. Cela vaut **aussi pour les sauvegardes** : une copie
   chiffrée dans un autre pays reste à faire valider. Par défaut, tout reste en Côte d'Ivoire.
3. **Petite infrastructure** : un ou deux VPS de 2 à 4 Go de mémoire, budget en FCFA, une
   personne pour l'exploiter. La simplicité passe avant l'exhaustivité.
4. **Données de commerce** : ventes et stock. Perdre une journée de ventes synchronisées est
   inacceptable ; les sauvegardes doivent être fréquentes et testées.
5. **Droit à l'effacement (T28)** : une donnée supprimée ne doit pas survivre indéfiniment dans
   les sauvegardes. La rétention des sauvegardes est donc bornée (voir § 5).

## 2. Architecture cible

Deux VPS chez **deux fournisseurs différents**, tous deux en Côte d'Ivoire :

- **VPS-A, production** : les applications et leurs bases.
- **VPS-B, sauvegarde et surveillance** : reçoit les sauvegardes chiffrées et surveille VPS-A
  de l'extérieur. S'il était sur la même machine, une panne de VPS-A emporterait aussi les
  sauvegardes et l'alerte.

```mermaid
flowchart LR
  subgraph Utilisateurs
    M[App mobile GestStock]
    W[Navigateur - apps web futures]
  end
  DNS[(DNS chez un fournisseur indépendant<br/>enregistrements A, TTL court)]
  M & W -->|HTTPS 443| DNS
  DNS --> T

  subgraph A["VPS-A · production · Côte d'Ivoire (fournisseur 1)"]
    T[Traefik v3<br/>HTTPS Let's Encrypt]
    subgraph G[stack geststock]
      API[API FastAPI]
      PG[(PostgreSQL 16<br/>volume persistant)]
    end
    subgraph F[stacks futures]
      APP2[app-2 : API + web + base]
    end
    subgraph O[stack observabilité]
      PR[Prometheus]
      GR[Grafana]
      LK[Loki]
      AL[Alloy<br/>logs + métriques conteneurs]
      NE[node_exporter]
    end
    BK[restic<br/>dump horaire]
    T --> API & APP2 & GR
    API --> PG
    BK -.lit.-> PG
  end

  subgraph B["VPS-B · sauvegarde et surveillance · Côte d'Ivoire (fournisseur 2)"]
    RR[(Dépôt restic chiffré<br/>accès SFTP restreint)]
    UK[Uptime Kuma<br/>sonde externe]
    RT[Test de restauration mensuel]
  end
  BK ==>|SFTP chiffré| RR
  UK -->|HTTPS /health| T
  UK & GR -->|alertes| AL2[Telegram / e-mail]

  GH[GitHub : code + Actions] -->|images| REG[(GHCR<br/>registre d'images)]
  REG -->|docker pull| A
  GH -->|Ansible via SSH| A & B
```

### Pourquoi c'est portable

| Ce qui dépendrait d'un hébergeur | Comment on l'évite |
|---|---|
| Machine | Toute machine **Ubuntu LTS joignable en SSH** suffit. Ansible la configure entièrement. |
| Applications | Images Docker dans un registre (GHCR), pas construites sur le serveur. |
| Données | Volumes Docker sauvegardés par restic sur **un autre fournisseur**. Le VPS peut disparaître. |
| Adresse IP | Le DNS est chez un fournisseur indépendant ; une migration = changer un enregistrement A. |
| Certificats | Let's Encrypt, régénérés automatiquement par Traefik sur le nouveau serveur. |
| Secrets | Ansible Vault dans Git (chiffrés), mot de passe du coffre hors de Git. |

## 3. Choix techniques justifiés

Versions vérifiées le 10 décembre 2026. Chaque image Docker sera **épinglée** sur une version
précise (jamais `latest`) et mise à jour volontairement.

| Couche | Choix | Pourquoi |
|---|---|---|
| Système | **Ubuntu Server 26.04 LTS** (support jusqu'en avril 2031), 24.04 LTS accepté | Les playbooks visent les deux : certains hébergeurs locaux ne proposent encore que 24.04. Docker 29 supporte 26.04 depuis sa sortie. |
| Conteneurs | **Docker Engine 29 + Compose v2** (dépôt officiel Docker) | Le paquet `docker.io` d'Ubuntu est en retard. |
| Reverse proxy | **Traefik v3** (dernière mineure supportée) | HTTPS automatique, routage par étiquettes Docker : ajouter une app ne touche pas la config du proxy. |
| Base | **PostgreSQL 16** | Déjà utilisé et testé par GestStock ; supporté jusqu'en novembre 2028. Une base par application. |
| Cache | **Redis : pas maintenant** | GestStock n'en a pas besoin. Ajouté par app quand un besoin réel apparaît. |
| Sauvegardes | **restic** vers VPS-B en SFTP | Chiffrement intégré (impossible à lire sans la clé), déduplication (sauvegardes horaires peu coûteuses), vérification d'intégrité, restauration fichier par fichier. Changer de cible (S3, autre SFTP) ne change pas les scripts. |
| Logs | **Loki + Grafana Alloy** | Promtail n'est plus maintenu depuis le 2 mars 2026 ; Alloy le remplace et collecte aussi les métriques des conteneurs. |
| Métriques | **Prometheus + node_exporter + Grafana** | Standard ouvert ; tableaux de bord et alertes au même endroit. |
| Disponibilité | **Uptime Kuma sur VPS-B** | Vérifie depuis l'extérieur que l'API répond ; détecte une panne totale de VPS-A, ce qu'un monitoring interne ne peut pas faire. |
| Secrets | **Ansible Vault** | Un seul outil (déjà Ansible). Les fichiers `.env` sont générés sur le serveur depuis le coffre ; rien en clair dans Git. |
| Configuration | **Ansible (ansible-core)** | Fonctionne sur n'importe quel Ubuntu en SSH, quel que soit l'hébergeur. C'est le cœur de la portabilité. |
| Provisionnement | **OpenTofu 1.13** | Uniquement là où il y a une API : DNS, et hébergeurs qui en ont un fournisseur (Hetzner, OVH, AWS…). Les hébergeurs locaux sans API : création manuelle documentée (5 minutes), puis Ansible. |
| CI/CD | **GitHub Actions + GHCR** | Tests → image → registre → déploiement par Ansible. Le registre est indépendant du VPS. |
| Orchestration | **Pas de Kubernetes** | Inutile à cette taille ; Docker Compose par application suffit. |

### Empreinte mémoire estimée sur VPS-A

| Composant | Mémoire |
|---|---|
| Traefik | ~60 Mo |
| API GestStock | ~150 Mo |
| PostgreSQL | ~250 Mo |
| Prometheus + Grafana + Loki + Alloy + node_exporter | ~800 Mo |
| Système et marge | ~700 Mo |
| **Total** | **~2 Go** |

**VPS-A : 4 Go de mémoire** pour garder de la marge et accueillir une deuxième application.
Si la mémoire devient juste, la pile d'observabilité déménage sur VPS-B (phase « plusieurs VPS »).

## 4. Réseau et DNS

- Ports ouverts sur VPS-A : **80 et 443** (Traefik) et **SSH sur un port non standard**,
  limité aux clés. PostgreSQL, Grafana, Prometheus ne sont **jamais** exposés directement :
  Grafana passe par Traefik avec authentification.
- Un réseau Docker par application, plus un réseau `proxy` partagé avec Traefik. Une app ne
  voit pas la base d'une autre.
- DNS : nom de domaine chez un registraire, zone DNS chez un fournisseur qui a une API (pour
  OpenTofu et les certificats), **indépendant des deux VPS**. TTL de 300 secondes sur les
  enregistrements des applications, pour qu'une bascule prenne effet en quelques minutes.
- Noms prévus : `api.<domaine>` (GestStock), `grafana.<domaine>`, `status.<domaine>`
  (Uptime Kuma), puis un sous-domaine par application.

## 5. Sauvegardes : objectifs et rétention

| Objectif | Valeur | Comment |
|---|---|---|
| **RPO** (perte maximale) | **1 heure** | Dump PostgreSQL toutes les heures envoyé par restic. Les téléphones gardent en plus leurs opérations non envoyées. |
| **RTO** (remise en service) | **2 heures** | Nouveau VPS + Ansible (~30 min) + restauration (~15 min) + bascule DNS (~5 min), avec marge. |

| Rétention restic | Durée |
|---|---|
| Horaires | 24 dernières heures |
| Quotidiennes | 14 jours |
| Hebdomadaires | 8 semaines |
| Mensuelles | 3 mois |

Au-delà de 3 mois, une donnée effacée (compte supprimé, organisation supprimée) n'existe plus
dans aucune sauvegarde. **La politique de confidentialité (T44) devra le mentionner.**

Contrôles automatiques : `restic check` chaque semaine (intégrité), et chaque mois une
**restauration réelle** dans une base temporaire sur VPS-B, avec vérification du nombre de
lignes. Une sauvegarde jamais restaurée n'est pas une sauvegarde.

Sont sauvegardés : dumps PostgreSQL, volumes persistants (Grafana, Uptime Kuma), et la
configuration du serveur (déjà dans Git, sauf le coffre, sauvegardé à part hors serveur).

## 6. Migration d'un VPS à l'autre (aperçu, détaillé en phase 7)

1. Baisser le TTL DNS à 300 s (déjà fait par défaut).
2. Créer le VPS B, l'ajouter à l'inventaire Ansible, lancer le playbook : système, sécurité,
   Docker, Traefik, applications — sans données.
3. Restaurer la dernière sauvegarde sur B ; tester B par son adresse IP.
4. Courte fenêtre de bascule : arrêter les écritures sur A (mode maintenance), dernier dump,
   restauration sur B, changement de l'enregistrement A du DNS.
5. Let's Encrypt délivre les certificats à B dès que le DNS pointe dessus.
6. Retour arrière : remettre l'ancienne IP dans le DNS ; A est intact tant qu'on ne l'a pas
   supprimé.
7. Arrêt de A après quelques jours de fonctionnement validé.

Interruption visée : **moins de 15 minutes**, et sans perte pour les commerçants : pendant la
fenêtre, l'app mobile passe en hors ligne et renvoie tout au retour.

## 7. Arborescence proposée

```
infrastructure/
├── README.md                      Point d'entrée : quoi lancer, dans quel ordre
├── ansible/
│   ├── ansible.cfg
│   ├── inventories/
│   │   ├── production/            hosts.yml + group_vars (dont vault.yml chiffré)
│   │   └── staging/
│   ├── roles/
│   │   ├── base/                  Paquets, utilisateurs, mises à jour automatiques, fuseau
│   │   ├── ssh/                   Clés uniquement, pas de root, port, fail2ban
│   │   ├── firewall/              UFW : 80, 443, SSH
│   │   ├── docker/                Dépôt officiel, Compose, réglages des journaux
│   │   ├── traefik/               Pile proxy + HTTPS
│   │   ├── app_stack/             Déploiement générique d'une application (Compose + .env)
│   │   ├── backup_client/         restic + minuteurs systemd (VPS-A)
│   │   ├── backup_server/         Utilisateur SFTP restreint + tests de restauration (VPS-B)
│   │   ├── monitoring/            Prometheus, Grafana, Loki, Alloy, node_exporter
│   │   └── uptime/                Uptime Kuma (VPS-B)
│   └── playbooks/
│       ├── site.yml               Tout reconstruire sur un serveur neuf
│       ├── deploy.yml             Déployer une nouvelle version d'une application
│       ├── restore.yml            Restaurer une sauvegarde
│       └── migrate.yml            Migration A → B
├── stacks/                        Un dossier Docker Compose par application (commun à tous les hébergeurs)
│   ├── traefik/
│   ├── geststock/
│   ├── monitoring/
│   └── uptime/
├── opentofu/
│   ├── modules/dns/               Enregistrements DNS (commun)
│   ├── providers/                 Spécifique à chaque hébergeur (séparé du commun)
│   │   ├── manual/                Hébergeur sans API : fiche de création à la main
│   │   ├── hetzner/
│   │   └── ovh/
│   └── environments/production/
├── scripts/                       Commandes courtes : bootstrap, sauvegarde manuelle, restauration
└── docs/                          Guides : déploiement, migration, sauvegarde, sécurité
```

Règle de séparation : **rien de spécifique à un hébergeur** hors de `opentofu/providers/` et de
l'inventaire Ansible. Changer d'hébergeur = une nouvelle entrée d'inventaire, pas de nouveau code.

## 8. Coût mensuel estimé

Prix indicatifs relevés sur les sites des hébergeurs ; à confirmer par devis.

| Poste | Estimation |
|---|---|
| VPS-A : 2 vCPU, 4 Go, 40–80 Go SSD, ≥ 10 Mbit/s, Côte d'Ivoire | 15 000 à 40 000 FCFA |
| VPS-B : 1–2 vCPU, 2 Go, 40 Go et plus (sauvegardes), autre hébergeur ivoirien | 5 000 à 15 000 FCFA |
| Nom de domaine (.ci ou .com) | Quelques milliers de FCFA par mois ramenés à l'année, à vérifier |
| DNS, Let's Encrypt, GitHub, GHCR, logiciels | 0 FCFA (offres gratuites, logiciels libres) |
| **Total** | **environ 20 000 à 55 000 FCFA par mois** |

## 9. Sécurité (résumé, checklist complète en phase 2)

SSH par clés uniquement, root SSH désactivé, port SSH non standard, fail2ban, pare-feu UFW,
mises à jour de sécurité automatiques, aucun port de base de données exposé, secrets dans
Ansible Vault, sauvegardes chiffrées, utilisateur SFTP de sauvegarde sans shell et limité à son
dossier, moindre privilège (un utilisateur de déploiement sans mot de passe root).

## 10. Phases suivantes

| Phase | Livrable | Testable sans hébergeur ? |
|---|---|---|
| 2. Préparation et sécurisation du VPS | Rôles `base`, `ssh`, `firewall`, checklist sécurité | Oui, sur une machine virtuelle locale |
| 3. Docker et reverse proxy | Rôles `docker`, `traefik`, pile Traefik | Oui |
| 4. Déploiement des applications | Pile GestStock, `deploy.yml`, GitHub Actions | En partie (HTTPS réel : il faut le domaine) |
| 5. Sauvegardes et supervision | restic, tests de restauration, observabilité, Uptime Kuma | Oui, avec deux machines virtuelles |
| 6. Automatisation complète | `site.yml`, OpenTofu (DNS + hébergeurs avec API) | Oui |
| 7. Simulation de migration | `migrate.yml`, procédure chronométrée, retour arrière | Oui, entre deux machines virtuelles |

Avant de te livrer une phase, je la teste sur des machines Ubuntu jetables (conteneurs ou machines virtuelles) et je te dis précisément ce qui a été vérifié et ce qui ne pourra l’être que sur le vrai serveur.
