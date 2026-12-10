# Politique de confidentialité de GestStock

Version {{version}} · en vigueur depuis le {{effective_date}}

GestStock est une application de gestion de stock et de caisse pour les commerçants. Cette page explique, simplement, quelles informations nous gardons, pourquoi, combien de temps, et comment vous pouvez les voir, les corriger ou les effacer. Elle s'appuie sur la loi n° 2013-450 du 19 juin 2013 relative à la protection des données à caractère personnel.

## Qui est responsable

Le responsable du traitement est **{{controller}}**.
Pour toute question ou demande : **{{contact}}**.

## Ce que GestStock ne collecte pas

- **Aucune information sur les clients de votre boutique.** Les ventes sont anonymes : ni nom, ni téléphone, ni adresse d'acheteur.
- **Aucun paiement.** GestStock n'encaisse, ne reçoit et ne transfère aucun argent. Le mode de paiement noté sur une vente (espèces, Mobile Money…) est une simple indication pour vos comptes.
- **Aucune publicité, aucune revente de données**, aucun outil de suivi publicitaire.
- **Aucune photo.** La caméra sert uniquement à lire les codes-barres ; rien n'est enregistré.

## Ce que nous gardons, et pourquoi

| Information | Pourquoi |
|---|---|
| Votre nom, votre téléphone et/ou votre e-mail | Créer votre compte, vous connecter, vous envoyer un code en cas de mot de passe oublié |
| Votre mot de passe | Protéger votre compte. Il est enregistré sous une forme chiffrée que personne ne peut relire |
| Le nom, l'adresse et l'activité de la boutique | Afficher et organiser vos boutiques |
| Produits, stock, ventes, règlements | Le cœur du service : gérer votre stock et votre caisse, sur plusieurs téléphones |
| Qui a fait quelle action (vente, annulation, changement de rôle…) | Permettre au propriétaire de suivre l'activité et de régler un désaccord |
| Tentatives de connexion (adresse IP, identifiant sous forme chiffrée) | Bloquer les personnes qui essaient de deviner un mot de passe |
| Journal technique du serveur | Réparer les pannes. Il ne contient jamais de mot de passe ni le contenu de vos ventes |

## Statistiques anonymes

Pour suivre la croissance de GestStock et l'améliorer, nous calculons des statistiques **anonymes** :

- **Le total des ventes de toutes les boutiques réunies** (nombre de ventes, montant, nombre de boutiques actives) et **le classement des produits les plus vendus** (nom du produit, quantité, montant). Jamais de chiffre par boutique, par commerçant ou par employé ; un produit n'apparaît dans le classement que s'il est vendu par au moins {{min_stores}} boutiques. Un total n'est consulté que s'il réunit au moins {{min_stores}} boutiques, pour qu'on ne puisse pas y reconnaître une boutique. Ces totaux, conservés mois par mois, restent après la suppression d'un compte puisqu'ils ne permettent pas de le retrouver.
- **Des compteurs d'utilisation de l'application** : combien de fois chaque écran est ouvert, certaines actions (vente enregistrée, scan, export) et les erreurs de l'application (type d'erreur seulement). Ils ne contiennent ni nom, ni téléphone, ni boutique, ni identifiant du téléphone, ni contenu de vos ventes, et sont conservés {{usage_months}} mois. Vous pouvez les désactiver dans **Plus → Confidentialité**.

## Qui peut voir vos informations

- **Dans votre boutique** : le propriétaire voit son équipe et toute l'activité ; un gérant ou un caissier voit ce que son rôle lui permet.
- **Nos prestataires techniques**, uniquement pour faire fonctionner le service : l'hébergeur du serveur ({{hosting}}), le stockage des sauvegardes ({{backups}}), le service d'envoi des SMS ({{sms}}) et celui des e-mails ({{email}}). Ils n'ont pas le droit d'utiliser vos informations pour autre chose.
- **Personne d'autre**, sauf obligation légale (demande d'une autorité judiciaire).

## Où sont vos informations

- Sur le **serveur de GestStock**, hébergé : {{hosting_location}}.
- Dans les **sauvegardes** du serveur, conservées : {{backups_location}}. Elles servent uniquement à récupérer les données après une panne.
{{network_notice}}
- Sur **votre téléphone**, pour que l'application fonctionne sans Internet. Cette copie est effacée quand vous vous déconnectez.

{{transfer_notice}}

## Combien de temps

| Information | Durée |
|---|---|
| Votre compte et les données de votre boutique | Tant que le compte existe |
| Journal des actions | {{audit_months}} mois |
| Tentatives de connexion | {{login_hours}} heures |
| Codes de vérification (mot de passe oublié, changement de contact) | {{codes_hours}} heures après leur expiration |
| Compte supprimé par un gérant ou un caissier | Nom, téléphone et e-mail effacés immédiatement ; ses ventes restent dans la boutique au nom « Ancien membre » |
| Organisation supprimée par le propriétaire | Tout est effacé {{grace_days}} jours après la demande (annulable d'ici là) |
| Sauvegardes | {{backups_days}} jours, puis remplacées par les plus récentes |

L'effacement est automatique : le serveur le fait chaque jour. Une information effacée disparaît des sauvegardes au plus tard {{backups_days}} jours après . Si une sauvegarde doit être restaurée après une panne, les effacements demandés entre-temps sont refaits.

## Vos droits

Dans l'application, **Plus → Mon compte** :

- **Voir et récupérer vos données** : « Télécharger mes données » vous donne un fichier complet.
- **Corriger** votre nom, votre téléphone, votre e-mail ou votre mot de passe.
- **Supprimer** votre compte.

Dans **Plus → Confidentialité** : activer ou désactiver l'envoi des compteurs d'utilisation.

Vous pouvez aussi vous opposer à un traitement pour un motif légitime, ou nous écrire à **{{contact}}**. Si vous n'êtes pas satisfait de notre réponse, vous pouvez saisir l'**ARTCI**, autorité de protection des données en Côte d'Ivoire.

## Sécurité

- Échanges chiffrés entre l'application et le serveur (HTTPS).
- Mots de passe chiffrés, sessions coupées quand le mot de passe change.
- Blocage après plusieurs mots de passe faux.
- Chaque employé n'accède qu'à ce que son rôle permet.
- Sauvegardes régulières de la base de données.

## Modifications

Si cette politique change, l'application vous montrera la nouvelle version et vous demandera de l'accepter avant de continuer.
