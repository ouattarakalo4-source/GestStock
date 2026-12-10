# Publication sur les stores

## Google Play : compte développeur (décision du 10 décembre 2026)

**Recommandation : un compte Play Console au nom de Koffi** (ou de son entreprise), pas celui d'un ami.

| | Compte personnel | Compte d'un ami |
|---|---|---|
| Coût | 25 $ une seule fois | 0 |
| Propriétaire de l'app, nom affiché | Koffi | L'ami |
| Si l'autre compte est suspendu pour une autre app | Sans effet | GestStock disparaît aussi |
| Cohérence avec la politique de confidentialité et l'ARTCI | Oui | Non (responsable différent) |
| Récupérer l'app plus tard | — | Procédure de transfert Google, les deux comptes doivent être actifs |
| Test fermé obligatoire | Oui : compte personnel créé après le 13/11/2023 → **12 testeurs pendant 14 jours** avant la production | Pas si le compte de l'ami est plus ancien |

Le test fermé sert de **test terrain** (T42, T43) : équipe + 3 à 5 commerçants + proches = 12 testeurs
pendant 14 jours. Le compte du développeur compte pour un seul testeur.

Si le compte d'un ami est utilisé malgré tout : se faire **inviter comme administrateur** dans sa
Play Console (jamais de mot de passe partagé) et convenir par écrit du transfert futur vers le compte de Koffi.

## Étapes (T46)

1. Créer le compte Play Console, vérifier l'identité.
2. Icône adaptative, écran de démarrage (T16), captures d'écran, fiche du store.
3. Build de production EAS (`eas build -p android --profile production`, AAB), politique de confidentialité en ligne (`/legal/privacy`), questionnaire « Sécurité des données ».
4. Test fermé 12 testeurs / 14 jours, puis demande d'accès en production.
5. iOS : compte Apple Developer (payant, annuel) — à décider plus tard.
