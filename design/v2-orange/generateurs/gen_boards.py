from ds import *
from gen_screens import card, muted, kv


def block(title, desc, inner, width=None):
    w = f"width: {width}px;" if width else ""
    return (f'<section class="col" style="gap: 18px; {w}"><div class="col" style="gap: 4px"><h2 style="font-size: 22px; font-weight: 800; letter-spacing: -0.02em">{title}</h2>'
            f'<p style="font-size: 14px; font-weight: 500; color: {C["t2"]}; line-height: 20px; max-width: 620px">{desc}</p></div>{inner}</section>')


def lab(t):
    return f'<span style="font-size: 12px; font-weight: 700; color: {C["t2"]}">{t}</span>'


def cell(label, inner, w=None):
    ws = f"width: {w}px;" if w else ""
    return f'<div class="col" style="gap: 8px; {ws}">{lab(label)}{inner}</div>'


def row(*items, gap=20, wrap=True):
    return f'<div class="row" style="gap: {gap}px; align-items: flex-start; {"flex-wrap: wrap" if wrap else ""}">{"".join(items)}</div>'


def two(a, b):
    return f'<div class="row" style="gap: 64px; align-items: flex-start">{a}{b}</div>'


def board(title, sub, h, inner, path, ptitle):
    body = (f'<main class="m col" style="width: 1280px; height: {h}px; padding: 72px; gap: 56px; background: {C["app"]}">'
            f'<header class="col" style="gap: 8px"><h1 style="font-size: 40px; font-weight: 800; letter-spacing: -0.03em">{title}</h1>'
            f'<p style="font-size: 16px; font-weight: 500; color: {C["t2"]}">{sub}</p></header>{inner}</main>')
    open(path, "w").write(page(ptitle, 1280, h, body))


# ------------------------------------------------------------------ Composants
def composants():
    btns = ""
    for k, name in [("principal", "Principal"), ("secondaire", "Secondaire"), ("tertiaire", "Tertiaire"), ("danger", "Danger")]:
        btns += row(cell(f"{name}, grand", button(k, "Valider la vente", "check"), 300),
                    cell("Désactivé", button(k, "Valider la vente", "check", state="disabled"), 260),
                    cell("Chargement", button(k, "Enregistrement…", state="loading"), 260),
                    cell("Moyen", button(k, "Modifier", None, "M", False), 160), gap=24)
    boutons = block("Boutons", "Hauteur 56 px (grand) ou 44 px (moyen), arrondi 12 px. Un seul bouton principal par écran. Le bouton danger est toujours suivi d’une confirmation.",
                    f'<div class="col" style="gap: 20px">{btns}{cell("Lien", button("lien", "Créer un compte", None, "M", False), 200)}</div>')

    eye = f'<button class="btn" style="width: 36px; height: 36px; background: none; padding: 0" aria-label="Afficher">{ic("eye", 20, C["t2"])}</button>'
    champs = block("Champs de saisie", "Fond creusé, contour visible, libellé toujours au-dessus (jamais seulement un texte d’exemple). L’erreur dit quoi corriger.",
                   row(cell("Repos", field("Nom du produit", "", placeholder="Ex. Riz parfumé 5 kg", fid="c1"), 340),
                       cell("Focus", field("E-mail ou téléphone", "07 08 12 34", "phone", state="focus", fid="c2"), 340),
                       cell("Avec action", field("Code-barres", "6191234500017", "scan", f'<span style="font-size: 13px; font-weight: 800; color: {C["accent"]}">Scanner</span>', fid="c3"), 340),
                       cell("Erreur", field("Mot de passe", "••••••", "lock", eye, "error", "8 caractères minimum, il en manque 2.", fid="c4"), 340),
                       cell("Désactivé", field("Référence interne", "RIZ-4821", state="disabled", helper="Générée automatiquement.", fid="c5"), 340),
                       cell("Avec unité", field("Prix de vente", "4 500", trailing=f'<span style="font-weight: 700; color: {C["t2"]}">FCFA</span>', fid="c6"), 340), gap=28))

    pastilles = block("Pastilles de statut", "Le texte nomme toujours l’état : la couleur seule ne suffit pas.",
                      row(*[pill(t, l) for t, l in [("succes", "Payée"), ("attention", "Non payée"), ("neutre", "Annulée"), ("succes", "En stock"),
                                                   ("attention", "Stock faible"), ("erreur", "Rupture"), ("info", "Nouveau"), ("neutre", "Bientôt"), ("accent", "N° 1 du mois")]], gap=10))
    syncs = block("Indicateur de synchronisation", "En haut à droite des écrans principaux. Le toucher ouvre l’écran Synchronisation.",
                  row(*[sync(s) for s in ("ok", "attente", "horsligne", "encours", "echec", "conflit")], gap=10))
    montants = block("Montants", "Chiffres extra-gras à chasse fixe, « FCFA » en retrait. XL une fois par écran, L pour les totaux, M dans les listes.",
                     row(cell("XL, 38 px", amount("186 500", 38)), cell("L, 28 px", amount("19 000", 28)), cell("M, 16 px", amount("4 500", 16)),
                         cell("Négatif ou attention", amount("35 500", 20, color=C["attention"])), gap=48))

    controles = block("Sélection", "Contrôle segmenté pour 2 ou 3 choix exclusifs, puces pour filtrer ou choisir dans une liste, compteur pour les quantités.",
                      row(cell("Contrôle segmenté", f'<div style="width: 340px">{segmented(["Payée maintenant", "À payer plus tard"])}</div>'),
                          cell("Puces", f'<div class="row" style="gap: 8px">{chip("Tous", True, 42)}{chip("Stock faible", False, 5)}{chip("Rupture", False, 3)}</div>'),
                          cell("Compteur", stepper(2)), gap=40))

    hero = card(f'<div class="row" style="justify-content: space-between">{muted("Ventes du jour", 14)}<span class="row" style="gap: 4px; font-size: 13px; font-weight: 700; color: {C["succes"]}">{ic("trending-up", 16, C["succes"], 2)}+12 % vs hier</span></div>'
                f'{amount("186 500", 38)}<div class="row" style="height: 8px; border-radius: 4px; overflow: hidden; gap: 2px"><div style="width: 81%; background: {C["succes"]}"></div><div style="flex: 1; background: {C["attention"]}"></div></div>',
                gap=14, pad=20, radius=20, extra="width: 350px")
    small = "".join(card(f'<span class="row" style="gap: 8px">{tile(i, t, 32, 10)}{muted(l)}</span><span class="amt" style="font-size: 24px">{v}</span>{muted(s, 12)}', gap=8, extra="width: 170px")
                    for i, t, l, v, s in [("package", "neutre", "Produits", "42", "dont 3 archivés"), ("alert-triangle", "erreur", "Ruptures", "3", "à réapprovisionner")])
    dual = card(f'<div class="row" style="align-items: stretch"><div class="col" style="flex: 1; gap: 4px"><span class="row" style="gap: 6px">{ic("smartphone", 16, C["t2"])}{muted("Sur ce téléphone")}</span><span class="amt" style="font-size: 40px">36</span></div>'
                f'<div style="width: 1px; background: {C["ligne"]}; margin: 0 16px"></div><div class="col" style="flex: 1; gap: 4px"><span class="row" style="gap: 6px">{ic("server", 16, C["t2"])}{muted("Confirmé serveur")}</span><span class="amt" style="font-size: 40px; color: {C["t2"]}">38</span></div></div>'
                f'<div class="row" style="gap: 8px; padding: 10px 12px; border-radius: 10px; background: {TON["attention"][1]}">{ic("clock", 16, C["attention"], 2)}<span style="font-size: 13px; font-weight: 600">2 ventes pas encore envoyées</span></div>',
                gap=14, pad=20, radius=20, extra="width: 350px")
    cartes = block("Cartes et indicateurs", "Bloc principal arrondi 20 px pour le chiffre clé de l’écran, cartes 14 px pour le reste. L’indicateur de stock distingue toujours le téléphone du serveur.",
                   row(cell("Chiffre principal", hero), cell("Indicateurs", f'<div class="row" style="gap: 10px">{small}</div>'), cell("Stock local et confirmé", dual), gap=28))

    prod = (f'<a href="#" class="row" style="gap: 12px; padding: 12px 16px"><span class="row" style="width: 44px; height: 44px; justify-content: center; border-radius: 12px; background: {C["sureleve"]}; font-size: 14px; font-weight: 800; color: {C["t2"]}">RP</span>'
            f'<span class="col" style="flex: 1; gap: 4px"><span style="font-size: 15px; font-weight: 700">Riz parfumé 5 kg</span>{muted("RIZ-4821, Alimentation", 12)}</span>'
            f'<span class="col" style="gap: 6px; align-items: flex-end">{amount("4 500", 15, 10)}{pill("succes", "36 en stock", False)}</span></a>')
    caisse_row = (f'<div class="row" style="gap: 12px; padding: 12px 12px 12px 16px; background: {TON["accent"][1]}"><span class="col" style="flex: 1; gap: 3px"><span style="font-size: 15px; font-weight: 700">Huile Dinor 1 L</span>'
                  f'<span class="row" style="gap: 8px"><span style="font-size: 13px; font-weight: 600; color: {C["t2"]}">24 en stock</span>{amount("1 600", 14, 11)}</span></span>{stepper(1)}</div>')
    lignes = block("Lignes de liste", "Regroupées dans une même surface avec des séparateurs, plutôt qu’une carte par ligne. Hauteur minimale 60 px.",
                   row(cell("Menu", f'<div style="width: 350px">{group([menu_row("users", "Équipe et vendeurs", "Rôles et accès"), menu_row("truck", "Fournisseurs", None, pill("neutre", "Bientôt", False)), menu_row("log-out", "Se déconnecter", None, "", "neutre", True)])}</div>'),
                       cell("Produit", f'<div style="width: 350px">{group([prod])}</div>'), cell("Caisse, article dans le panier", f'<div style="width: 350px">{group([caisse_row])}</div>'), gap=28))

    def nav_demo(active):
        return f'<div style="position: relative; width: 390px; height: 84px; border-radius: 14px; overflow: hidden; border: 1px solid {C["ligne"]}">{tabbar(active)}</div>'
    navigation = block("Navigation", "Barre d’onglets à 5 entrées : l’onglet actif est orange, gras, avec un repère en haut. En-tête principal avec choix de boutique et synchronisation, en-tête secondaire avec retour.",
                       row(cell("Barre d’onglets, Accueil actif", nav_demo("Accueil")), cell("Barre d’onglets, Caisse active", nav_demo("Caisse")),
                           cell("En-tête principal", f'<div style="width: 390px; border-radius: 14px; overflow: hidden; border: 1px solid {C["ligne"]}">{head_main().replace("padding: 56px 20px 8px", "padding: 16px 20px")}</div>'),
                           cell("En-tête secondaire", f'<div style="width: 390px; border-radius: 14px; overflow: hidden; border: 1px solid {C["ligne"]}">{head_back("Vente", ("edit", "Options"), "V261207-A3F9-014").replace("padding: 52px 16px 8px", "padding: 12px 16px")}</div>'),
                           gap=28))

    inner = boutons + champs + two(pastilles, syncs) + montants + controles + cartes + lignes + navigation
    board("Composants", "Chaque écran est assemblé à partir de ces pièces. Mêmes tailles, mêmes arrondis, mêmes couleurs partout.", 3000, inner, "project/Composants.dc.html", "Composants")


# ------------------------------------------------------------------ États
def etats():
    toasts = row(*[f'<div class="row" role="status" style="width: 350px; gap: 12px; padding: 14px 16px; border-radius: 14px; background: {C["sureleve"]}; border: 1px solid {C["ligne_forte"]}">'
                   f'{ic(i, 20, c, 2)}<span style="flex: 1; font-size: 14px; font-weight: 700">{t}</span>{a}</div>'
                   for i, c, t, a in [("check", C["succes"], "Vente enregistrée", link("Voir")), ("alert-circle", C["erreur"], "Envoi impossible, nouvel essai dans 20 s", ""),
                                      ("upload-cloud", C["attention"], "Enregistré sur ce téléphone", "")]], gap=16)
    bannieres = row(f'<div style="width: 350px">{banner("info", "Internet est nécessaire la première fois", "Ensuite, l’application fonctionne hors ligne.", "cloud-off")}</div>',
                    f'<div style="width: 350px">{banner("succes", "Tout est synchronisé", "Dernier envoi à 10:45.", "cloud-check")}</div>',
                    f'<div style="width: 350px">{banner("attention", "Stock local insuffisant", "3 en stock sur ce téléphone, vous en vendez 4. La vente reste possible.")}</div>',
                    f'<div style="width: 350px">{banner("erreur", "Identifiants incorrects", "Vérifiez l’e-mail ou le numéro, puis le mot de passe.")}</div>',
                    f'<div style="width: 350px">{banner("neutre", "Limite du forfait atteinte", "Le forfait Gratuit permet 1 boutique. Les forfaits supérieurs arrivent bientôt.", "store")}</div>',
                    f'<div style="width: 350px">{banner("neutre", "Réservé au propriétaire et au gérant", "Demandez-leur d’annuler cette vente.", "lock")}</div>', gap=16)

    dialog = (f'<div style="position: relative; width: 390px; height: 420px; border-radius: 20px; overflow: hidden; background: {C["app"]}; border: 1px solid {C["ligne"]}">'
              f'<div style="position: absolute; inset: 0; background: rgba(5,10,22,0.72)"></div>'
              f'<div class="col" role="alertdialog" aria-label="Annuler la vente" style="position: absolute; left: 20px; right: 20px; top: 60px; gap: 16px; padding: 24px; border-radius: 20px; background: {C["surface"]}; border: 1px solid {C["ligne_forte"]}">'
              f'{tile("alert-triangle", "erreur", 48, 14)}<div class="col" style="gap: 6px"><h3 style="font-size: 20px; font-weight: 800">Annuler cette vente ?</h3>'
              f'{muted("V261207-A3F9-014, 10 600 FCFA. Le stock des 2 articles sera restauré. L’annulation est définitive et tracée.", 14)}</div>'
              f'<div class="col" style="gap: 10px">{button("danger", "Annuler la vente")}{button("tertiaire", "Garder la vente")}</div></div></div>')
    sheet = (f'<div style="position: relative; width: 390px; height: 420px; border-radius: 20px; overflow: hidden; background: {C["app"]}; border: 1px solid {C["ligne"]}">'
             f'<div style="position: absolute; inset: 0; background: rgba(5,10,22,0.72)"></div>'
             f'<div class="col" role="dialog" aria-label="Changer de boutique" style="position: absolute; left: 0; right: 0; bottom: 0; gap: 14px; padding: 10px 20px 24px; border-radius: 24px 24px 0 0; background: {C["surface"]}; border-top: 1px solid {C["ligne_forte"]}">'
             f'<span style="align-self: center; width: 40px; height: 4px; border-radius: 2px; background: {C["ligne_forte"]}"></span><h3 style="font-size: 20px; font-weight: 800">Changer de boutique</h3>'
             + group([f'<a href="#" class="row" style="gap: 12px; padding: 14px 16px; background: {TON["accent"][1]}">{tile("store", "accent", 36, 10)}<span class="col" style="flex: 1"><span style="font-size: 15px; font-weight: 700">Boutique Cocody</span>{muted("Propriétaire", 12)}</span>{ic("check", 20, C["accent"], 2.2)}</a>',
                      f'<a href="#" class="row" style="gap: 12px; padding: 14px 16px">{tile("store", "neutre", 36, 10)}<span class="col" style="flex: 1"><span style="font-size: 15px; font-weight: 700">Boutique Yopougon</span>{muted("Gérant", 12)}</span></a>'])
             + button("tertiaire", "Ajouter une boutique", "plus", "M") + '</div></div>')

    def empty(icon, title, text, action):
        return card(f'<div class="col" style="align-items: center; gap: 12px; padding: 16px 8px; text-align: center">{tile(icon, "neutre", 56, 18)}'
                    f'<h3 style="font-size: 18px; font-weight: 800">{title}</h3>{muted(text, 14)}<div style="width: 100%; margin-top: 4px">{action}</div></div>', extra="width: 350px")
    vides = row(empty("receipt", "Aucune vente aujourd’hui", "Les ventes enregistrées dans la caisse apparaissent ici, même hors ligne.", button("principal", "Nouvelle vente", "cart", "M")),
                empty("package", "Votre catalogue est vide", "Scannez un code-barres ou saisissez votre premier produit.", f'<div class="row" style="gap: 8px">{button("principal", "Scanner", "scan", "M", extra="flex: 1")}{button("secondaire", "Saisir", None, "M", extra="flex: 1")}</div>'),
                empty("search", "Aucun produit pour « lait concentré »", "Vérifiez l’orthographe ou ajoutez ce produit au catalogue.", button("secondaire", "Ajouter ce produit", "plus", "M")), gap=16)

    sk = lambda w, h=12: f'<div style="width: {w}; height: {h}px; border-radius: 6px; background: {C["sureleve"]}"></div>'
    skel = group([f'<div class="row" style="gap: 12px; padding: 14px 16px"><div style="width: 44px; height: 44px; border-radius: 12px; background: {C["sureleve"]}"></div><div class="col" style="flex: 1; gap: 8px">{sk("70%", 14)}{sk("45%")}</div>{sk("56px", 14)}</div>' for _ in range(3)])
    chargement = row(cell("Liste en chargement", f'<div style="width: 350px">{skel}</div>'),
                     cell("Action en cours", f'<div class="col" style="width: 300px; gap: 12px">{button("principal", "Enregistrement…", state="loading")}{button("secondaire", "Synchronisation…", state="loading", size="M")}</div>'),
                     cell("Synchronisation en cours", sync("encours")), gap=28)

    offline = (f'<div style="width: 390px; border-radius: 14px; overflow: hidden; border: 1px solid {C["ligne"]}">'
               f'<div class="row" role="status" style="gap: 10px; padding: 12px 16px; background: {C["sureleve"]}">{ic("cloud-off", 18, C["t1"])}<span style="flex: 1; font-size: 13px; font-weight: 700">Hors ligne. Tout est enregistré sur ce téléphone.</span></div>'
               f'<div style="padding: 16px">{muted("Le bandeau apparaît en haut de l’écran tant que le réseau manque, puis disparaît au retour de la connexion.", 13)}</div></div>')

    inner = (block("Notifications", "Brèves, en bas de l’écran, au-dessus de la barre d’onglets. Le texte reprend le nom de l’action : « Valider la vente » donne « Vente enregistrée ».", toasts)
             + block("Bannières", "Dans le contenu, pour une information qui reste vraie tant que la situation dure. Chaque bannière dit quoi faire.", bannieres)
             + two(block("Confirmation", "Avant toute action définitive. Le bouton dit ce qui va se passer, l’autre permet de revenir en arrière.", dialog),
                   block("Feuille modale", "Pour un choix rapide sans quitter l’écran : boutique, panier, moyen de paiement.", sheet))
             + block("États vides", "Un écran vide propose toujours l’action suivante.", vides)
             + block("Chargement", "Des formes grises à la place du contenu plutôt qu’une roue qui tourne : l’écran garde sa structure.", chargement)
             + block("Hors ligne", "Un état normal, pas une erreur : ton neutre, message rassurant.", offline))
    board("États, retours et confirmations", "Ce que l’utilisateur voit quand tout va bien, quand il attend, quand il n’y a rien, et quand quelque chose bloque.", 2600, inner, "project/Etats.dc.html", "États")


if __name__ == "__main__":
    composants()
    etats()
