# Décisions, coûts et stabilité (10 décembre 2026)

Complète [01-architecture.md](01-architecture.md).

## Décisions prises

| Sujet | Décision | Raison |
|---|---|---|
| Hébergeur | **OVHcloud, VPS-2** (4 vCores, 8 Go, 75 Go NVMe), datacenter en France, Ubuntu 24.04 | Prix, API OpenTofu, sauvegarde quotidienne incluse |
| Serveur de préproduction | **Pas de VPS de test permanent.** Phases 2 à 6 directement sur le VPS-2 tant qu'il ne contient pas de données réelles (réinstallation en quelques minutes si besoin). Un VPS-1 loué **un mois** pour la simulation de migration (phase 7). | Économie ; recréable en ~20 min avec Ansible le jour où il faudra tester une mise à jour risquée |
| Réseau | **Cloudflare** : DNS, proxy devant l'API (point de présence d'Abidjan, DDoS, WAF), Access devant Dokploy, SSL Full (strict) | Gratuit, plus rapide pour les téléphones, IP du serveur cachée, migration immédiate |
| Domaine | **.com**, acheté chez un bureau d'enregistrement **séparé** (Porkbun recommandé), serveurs de noms pointés vers Cloudflare | Un problème sur un compte ne fait pas perdre le domaine |
| Sauvegardes | Fournisseur séparé d'OVHcloud et de Cloudflare (**Backblaze B2**, région UE, 10 Go gratuits) | Indépendance |
| ARTCI | Serveur, proxy Cloudflare et sauvegardes hors de Côte d'Ivoire → **autorisation de transfert** à obtenir sur CERTINUM avant les données de vrais commerçants (T45) | Loi n° 2013-450 |

Validé ensuite (10/12) : Dokploy + Ansible, dossier `infrastructure/` autonome dans le dépôt GestStock
(transférable plus tard dans un dépôt séparé), supervision légère au départ, RPO 1 h / RTO 4 h.

## Coût

Prix affichés en décembre 2026, hors taxes, 1 € = 655,957 FCFA, 1 $ ≈ 600 FCFA.

| Poste | Par mois | Première année |
|---|---|---|
| VPS-2 OVHcloud (production) | ≈ 4 730 FCFA | ≈ 56 800 FCFA |
| VPS-1 un mois (simulation de migration) | — | ≈ 2 500 FCFA |
| Domaine .com (≈ 11 $ / an) | ≈ 550 FCFA | ≈ 6 600 FCFA |
| Backblaze B2 (< 10 Go), Cloudflare, Dokploy, GitHub, surveillance externe | 0 | 0 |
| **Total HT** | **≈ 5 300 FCFA** | **≈ 66 000 FCFA** |

À ajouter si besoin : TVA (20 % si le compte OVHcloud est facturé en France), frais éventuels de
l'ARTCI (à vérifier), compte Google Play (25 $ une fois), VPS de supervision plus tard (≈ 2 500 FCFA / mois).

## Stabilité : ce qu'on peut attendre

Solide pour le lancement (dizaines à centaines de boutiques) : briques éprouvées, VPS largement
dimensionné, **application hors ligne d'abord** (une panne serveur retarde la synchronisation sans
bloquer les ventes), sauvegardes horaires testées chaque semaine.

Ce n'est **pas de la haute disponibilité** (un seul serveur). Risques et parades :

| Risque | Parade |
|---|---|
| Panne du VPS (engagement OVHcloud 99,9 %) | Mode hors ligne ; reconstruction en 4 h maximum |
| Dokploy encore jeune (0.x) | Versions figées, pas de mise à jour automatique, sauvegarde avant chaque mise à jour ; les apps restent des conteneurs Docker |
| Panne Cloudflare | Mode hors ligne ; procédure d'urgence pour contourner le proxy |
| Un seul administrateur | Guides écrits, accès de secours dans un gestionnaire de mots de passe, idéalement un second administrateur |
| ARTCI | Autorisation de transfert avant le lancement |

À faire évoluer (base de données séparée, puis second serveur d'applications) si : promesse de
disponibilité à des clients, ressources régulièrement au-dessus de 70 %, ou RTO de 4 h trop long.
La stabilité sera **prouvée** par la restauration réelle (phase 5), la migration chronométrée
(phase 7) et un test de charge avant le lancement.
