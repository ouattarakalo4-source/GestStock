# Tests de bout en bout sur téléphone (Maestro)

Quatre scénarios qui pilotent la vraie application comme le ferait un commerçant, de
l'inscription à la vente hors ligne. Syntaxe vérifiée avec Maestro 2.14.

| Scénario | Ce qu'il vérifie |
|---|---|
| `01-inscription` | Appli vide → adresse du serveur → compte, mot de passe, boutique → accueil |
| `02-produit` | Ajout de « Riz parfume 5 kg », 4 500 FCFA, 20 en stock |
| `03-vente` | 2 articles en espèces, payés ; la vente arrive au serveur (« À jour ») |
| `04-hors-ligne` | Mode avion, vente impayée gardée sur le téléphone, retour du réseau, envoi automatique |

Ils se jouent dans l'ordre (`config.yaml`) et s'arrêtent au premier échec. Chaque lancement crée
un nouveau compte (adresse e-mail au hasard) : à faire sur la base de test du PC, jamais sur la
production.

## Prérequis (une fois)

1. **Java 17 ou plus** : `winget install Microsoft.OpenJDK.17`
2. **Outils Android** (adb) : `winget install Google.PlatformTools`
3. **Maestro** : télécharger `maestro.zip` depuis
   https://github.com/mobile-dev-inc/maestro/releases/latest, le décompresser dans
   `C:\maestro`, puis ajouter `C:\maestro\maestro\bin` au PATH (Paramètres → Variables
   d'environnement). Vérifier : `maestro --version`.
4. **Téléphone Android** branché en USB, *Options pour les développeurs → Débogage USB* activé,
   accès autorisé sur le téléphone. Vérifier : `adb devices` affiche l'appareil.
   Un émulateur Android Studio marche aussi.
5. **L'APK de test** (`GestStock (test)`, `ci.geststock.app.preview`) installé sur le téléphone.
   Expo Go ne convient pas : les scénarios visent cette appli précise.
6. L'API GestStock qui tourne sur le PC (`docker compose up -d`, port 8001) et le téléphone sur le
   même Wi-Fi.

## Lancer

Dans `C:\Users\HP\Desktop\GestStock\mobile` :

```powershell
maestro test .maestro -e SERVEUR=192.168.1.42:8001
```

Remplacer l'adresse par celle donnée par `ipconfig`, avec le port de l'API. Pour un seul
scénario : `maestro test .maestro\03-vente.yaml`.

Pour **regarder les scénarios en direct** et voir ce que Maestro trouve à l'écran :
`maestro studio` ouvre une page dans le navigateur avec l'écran du téléphone.

En cas d'échec, Maestro garde une capture et le journal dans `%USERPROFILE%\.maestro\tests\`.

## Notes

- Les champs utilisés portent un `testID` (`inscription-nom`, `produit-prix-vente`,
  `onglet-vente`…). Il est invisible pour l'utilisateur ; ne pas le retirer sans modifier les
  scénarios.
- Les textes saisis n'ont pas d'accents : la saisie automatique d'Android les gère mal.
- `04-hors-ligne` coupe le réseau avec le mode avion : sur certains téléphones réels, Android
  refuse que Maestro le fasse. Le scénario échoue alors à cette étape : le jouer sur un émulateur,
  ou activer le mode avion à la main pendant une pause (`maestro studio`).
