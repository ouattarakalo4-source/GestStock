import sys
from ds import *

P = 'style="padding: 0 20px"'
OUT = {}


def screen(path, title, h, inner, tab=None):
    OUT[path] = phone(title, h, inner, tab)


def col(inner, gap=16, extra=""):
    return f'<div class="col" style="gap: {gap}px; padding: 0 20px; {extra}">{inner}</div>'


def h1(t, sub=None):
    s = f'<p style="font-size: 15px; font-weight: 500; line-height: 22px; color: {C["t2"]}">{sub}</p>' if sub else ""
    return f'<div class="col" style="gap: 6px"><h1 style="font-size: 26px; font-weight: 800; letter-spacing: -0.025em; line-height: 32px">{t}</h1>{s}</div>'


def muted(t, size=13):
    return f'<span style="font-size: {size}px; font-weight: 500; line-height: {size + 5}px; color: {C["t2"]}">{t}</span>'


def card(inner, gap=12, pad=16, radius=14, bg=None, extra=""):
    return (f'<div class="col" style="gap: {gap}px; padding: {pad}px; border-radius: {radius}px; background: {bg or C["surface"]}; '
            f'border: 1px solid {C["ligne"]}; {extra}">{inner}</div>')


def kv(k, v):
    return f'<div class="row" style="justify-content: space-between; gap: 12px; padding: 12px 16px"><span style="font-size: 14px; font-weight: 500; color: {C["t2"]}">{k}</span><span style="font-size: 14px; font-weight: 700; text-align: right">{v}</span></div>'


# ---------------------------------------------------------------- 00 Bienvenue
def bienvenue():
    ticket = card(
        f'<div class="row" style="justify-content: space-between">{muted("Ventes du jour", 13)}{sync("horsligne", "Hors ligne")}</div>'
        f'{amount("186 500", 34)}'
        f'<div class="row" style="gap: 8px">{pill("succes", "11 payées")}{pill("attention", "3 non payées")}</div>'
        f'<div class="row" style="gap: 8px; padding-top: 12px; border-top: 1px solid {C["ligne"]}">{ic("upload-cloud", 16, C["attention"])}{muted("3 ventes partiront dès le retour du réseau.", 13)}</div>',
        gap=12, pad=18, radius=20)
    benefits = group([
        f'<div class="row" style="gap: 14px; padding: 14px 16px">{tile(i, t, 36, 10)}<span class="col" style="gap: 2px"><span style="font-size: 15px; font-weight: 700">{a}</span>{muted(b)}</span></div>'
        for i, t, a, b in [("cloud-off", "accent", "Fonctionne sans Internet", "Vendez même quand le réseau coupe."),
                           ("scan", "accent", "Scan des codes-barres", "Ajoutez et vendez en un geste."),
                           ("store", "accent", "Une ou plusieurs boutiques", "Chaque boutique garde son stock.")]])
    inner = (f'<div class="col" style="gap: 24px; padding: 64px 20px 32px; height: 100%">'
             f'<img src="{LOGO}" alt="Logo GestStock" style="width: 56px; height: 56px; border-radius: 14px">'
             f'<div class="col" style="gap: 10px"><h1 style="font-size: 32px; font-weight: 800; letter-spacing: -0.035em; line-height: 36px">Votre boutique,<br>même sans réseau.</h1>'
             f'<p style="font-size: 16px; font-weight: 500; line-height: 23px; color: {C["t2"]}">Stock, caisse et ventes pour les commerçants de Côte d’Ivoire. Gratuit.</p></div>'
             f'{ticket}{benefits}<div class="col" style="gap: 10px; margin-top: auto">{button("principal", "Créer mon compte gratuit")}{button("tertiaire", "J’ai déjà un compte")}'
             f'<span class="row" style="gap: 6px; justify-content: center; padding-top: 4px">{ic("shield-check", 15, C["t2"])}{muted("Aucune donnée de vos clients n’est collectée.", 12)}</span></div></div>')
    screen("ecrans/Bienvenue.dc.html", "Bienvenue", 960, inner)


# ---------------------------------------------------------------- 01 Connexion
def connexion():
    eye = f'<button class="btn" style="width: 36px; height: 36px; background: none; padding: 0" aria-label="Afficher le mot de passe">{ic("eye", 20, C["t2"])}</button>'
    inner = (head_back("") +
             f'<div class="col" style="gap: 24px; padding: 8px 20px 32px">'
             f'<img src="{LOGO}" alt="Logo GestStock" style="width: 48px; height: 48px; border-radius: 12px">'
             + h1("Connexion", "Utilisez l’e-mail ou le numéro de téléphone de votre compte.") +
             f'<div class="col" style="gap: 16px">'
             + field("E-mail ou téléphone", "07 08 12 34 56", "phone", state="focus", fid="ident")
             + field("Mot de passe", "••••••••••", "lock", eye, fid="mdp") +
             f'</div>{button("principal", "Se connecter")}'
             + banner("info", "Internet est nécessaire la première fois", "Ensuite, l’application fonctionne même hors ligne.", "cloud-off") +
             f'<p style="text-align: center; font-size: 14px; font-weight: 500; color: {C["t2"]}">Pas encore de compte ? {link("Créer un compte")}</p></div>')
    screen("ecrans/Connexion.dc.html", "Connexion", 844, inner)


# ---------------------------------------------------------------- 02 Inscription
def inscription():
    sub = lambda t, d: f'<div class="col" style="gap: 2px; margin-top: 8px"><h2 style="font-size: 17px; font-weight: 700">{t}</h2>{muted(d)}</div>'
    inner = (head_back("Créer un compte") +
             f'<div class="col" style="gap: 16px; padding: 8px 20px 32px">'
             + h1("Commençons", "Deux minutes, et votre boutique est prête.") +
             sub("Vous", "Seules les informations utiles à votre activité.")
             + field("Nom affiché aux vendeurs", "Awa Koné", "user", fid="nom")
             + field("E-mail ou téléphone", "07 08 12 34 56", "phone", fid="tel")
             + field("Mot de passe", "••••••", "lock", state="error", helper="8 caractères minimum, il en manque 2.", fid="pwd")
             + sub("Votre boutique", "Vous pourrez en ajouter d’autres selon votre forfait.")
             + field("Nom de l’entreprise", "Boutique Awa", "store", fid="ent")
             + field("Nom de la boutique", "Boutique Cocody", fid="bout")
             + f'<div class="col" style="gap: 8px"><span style="font-size: 13px; font-weight: 600; color: {C["t2"]}">Activité (facultatif)</span>'
             f'<div class="row" style="gap: 8px; flex-wrap: wrap">{chip("Alimentation", True)}{chip("Cosmétiques")}{chip("Quincaillerie")}{chip("Autre")}</div></div>'
             + f'<div style="margin-top: 8px">{button("principal", "Créer mon compte")}</div>'
             + f'<span class="row" style="gap: 6px; justify-content: center">{ic("shield-check", 15, C["t2"])}{muted("Aucune donnée de vos clients n’est collectée.", 12)}</span></div>')
    screen("ecrans/Inscription.dc.html", "Inscription", 1140, inner)


# ---------------------------------------------------------------- 03 Accueil
def accueil():
    bars = [62, 80, 45, 96, 70, 88, 100]
    days = ["Mar", "Mer", "Jeu", "Ven", "Sam", "Dim", "Auj."]
    chart = "".join(
        f'<div class="col" style="flex: 1; align-items: center; gap: 6px; justify-content: flex-end; height: 120px">'
        + (f'<span style="font-size: 11px; font-weight: 800; color: {C["accent"]}">186 k</span>' if i == 6 else "")
        + f'<div style="width: 100%; height: {v * 0.86}px; border-radius: 6px 6px 3px 3px; background: {C["accent"] if i == 6 else C["sureleve"]}"></div>'
        f'<span style="font-size: 11px; font-weight: {800 if i == 6 else 600}; color: {C["t1"] if i == 6 else C["t2"]}">{days[i]}</span></div>'
        for i, v in enumerate(bars))
    hero = card(
        f'<div class="row" style="justify-content: space-between">{muted("Ventes du jour", 14)}<span class="row" style="gap: 4px; font-size: 13px; font-weight: 700; color: {C["succes"]}">{ic("trending-up", 16, C["succes"], 2)}+12 % vs hier</span></div>'
        f'<div class="col" style="gap: 2px">{amount("186 500", 38)}{muted("14 ventes enregistrées", 13)}</div>'
        f'<div class="col" style="gap: 10px"><div class="row" style="height: 8px; border-radius: 4px; overflow: hidden; gap: 2px"><div style="width: 81%; height: 100%; background: {C["succes"]}"></div><div style="flex: 1; height: 100%; background: {C["attention"]}"></div></div>'
        f'<div class="row" style="justify-content: space-between"><span class="col" style="gap: 1px">{muted("Payé", 12)}{amount("151 000", 16)}</span><span class="col" style="gap: 1px; align-items: flex-end">{muted("Non payé", 12)}{amount("35 500", 16, color=C["attention"])}</span></div></div>',
        gap=16, pad=20, radius=20)
    qa = "".join(
        f'<a href="#" class="col" style="flex: 1; align-items: center; gap: 8px; padding: 14px 4px; border-radius: 14px; background: {C["accent"] if i == 0 else C["surface"]}; border: 1px solid {C["accent"] if i == 0 else C["ligne"]}; color: {C["sur_accent"] if i == 0 else C["t1"]}">'
        f'{ic(icn, 24, C["sur_accent"] if i == 0 else C["t1"], 2 if i == 0 else 1.75)}<span style="font-size: 12px; font-weight: 700; text-align: center; line-height: 15px">{lab}</span></a>'
        for i, (icn, lab) in enumerate([("cart", "Nouvelle<br>vente"), ("scan", "Scanner"), ("package-plus", "Ajouter<br>un produit"), ("arrow-down-in", "Entrée<br>de stock")]))
    alert = (f'<a href="#" class="row" style="gap: 14px; padding: 14px 16px; border-radius: 14px; background: {TON["attention"][1]}; border: 1px solid {TON["attention"][2]}">'
             f'{ic("alert-triangle", 22, C["attention"], 2)}<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 15px; font-weight: 700">8 produits à réapprovisionner</span>{muted("3 en rupture, 5 en stock faible")}</span>{ic("chevron-right", 18, C["t2"])}</a>')
    inner = (head_main() + col(
        f'<p style="font-size: 14px; font-weight: 600; color: {C["t2"]}; padding-top: 4px">Bonjour Awa, lundi 7 décembre</p>' + hero +
        f'<div class="row" style="gap: 10px">{qa}</div>' + alert +
        card(f'<div class="row" style="justify-content: space-between"><h2 style="font-size: 17px; font-weight: 700">7 derniers jours</h2>{link("Meilleures ventes")}</div><div class="row" style="gap: 8px; align-items: flex-end">{chart}</div>', gap=14),
        gap=16, extra="padding-bottom: 100px"))
    screen("ecrans/Accueil.dc.html", "Accueil", 940, inner, "Accueil")


# ---------------------------------------------------------------- 04 Caisse
def caisse_list(dim=False):
    rows = []
    for name, meta, price, q, tone in [("Riz parfumé 5 kg", "38 en stock", "4 500", 2, None), ("Huile Dinor 1 L", "24 en stock", "1 600", 1, None),
                                        ("Lait Bonnet Rouge 400 g", "3 en stock", "2 100", 0, "attention"), ("Sucre en morceaux 1 kg", "52 en stock", "900", 0, None),
                                        ("Savon Mon Savon", "Rupture", "350", 0, "erreur"), ("Eau Awa 1,5 L", "120 en stock", "400", 0, None)]:
        mc = C[tone] if tone else C["t2"]
        right = stepper(q) if q else (f'<button class="btn" style="width: 44px; height: 44px; border-radius: 12px; background: {C["sureleve"]}" aria-label="Ajouter {name}">{ic("plus", 20)}</button>')
        bg = f"background: {TON['accent'][1]};" if q else ""
        rows.append(f'<div class="row" style="gap: 12px; padding: 12px 12px 12px 16px; {bg}"><span class="col" style="flex: 1; gap: 3px; min-width: 0">'
                    f'<span style="font-size: 15px; font-weight: 700">{name}</span><span class="row" style="gap: 8px"><span style="font-size: 13px; font-weight: 600; color: {mc}">{meta}</span>'
                    f'<span style="width: 3px; height: 3px; border-radius: 2px; background: {C["t3"]}"></span>{amount(price, 14, 11)}</span></span>{right}</div>')
    return group(rows)


def caisse_top(sync_state="horsligne"):
    return (f'<header class="row" style="justify-content: space-between; padding: 56px 20px 12px"><h1 style="font-size: 26px; font-weight: 800; letter-spacing: -0.025em">Caisse</h1>{sync(sync_state, "Hors ligne")}</header>'
            + col(f'<div class="row" style="gap: 10px"><div style="flex: 1">'
                  + f'<div class="row" style="height: 52px; gap: 10px; padding: 0 14px; border-radius: 12px; background: {C["creuse"]}; border: 1px solid {C["ligne_forte"]}">{ic("search", 20, C["t2"])}'
                  f'<input aria-label="Rechercher un produit" placeholder="Nom, référence ou code-barres" style="flex: 1; min-width: 0; background: none; border: 0; outline: none; font-family: inherit; font-size: 15px; font-weight: 600; color: {C["t1"]}"></div></div>'
                  f'<button class="btn" style="width: 52px; height: 52px; border-radius: 12px; background: {C["accent"]}" aria-label="Scanner un code-barres">{ic("scan", 24, C["sur_accent"], 2)}</button></div>'
                  f'<div class="row" style="gap: 8px; overflow: hidden">{chip("Tout", True)}{chip("Alimentation")}{chip("Hygiène")}{chip("Boissons")}</div>', gap=12))


def caisse():
    cart = (f'<a href="#" class="row" style="position: absolute; left: 16px; right: 16px; bottom: 96px; height: 64px; padding: 0 16px 0 20px; border-radius: 16px; background: {C["accent"]}; color: {C["sur_accent"]}; justify-content: space-between">'
            f'<span class="col" style="gap: 0"><span style="font-size: 13px; font-weight: 700">3 articles</span><span class="amt" style="font-size: 22px">10 600 <span style="font-size: 13px; font-weight: 700">FCFA</span></span></span>'
            f'<span class="row" style="gap: 6px; font-size: 16px; font-weight: 800">Voir le panier{ic("chevron-right", 20, C["sur_accent"], 2.2)}</span></a>')
    inner = caisse_top() + f'<div style="padding: 12px 20px 0">{caisse_list()}</div>' + cart
    screen("ecrans/Caisse.dc.html", "Caisse", 844, inner, "Caisse")


# ---------------------------------------------------------------- 05 Panier
def panier():
    lines = []
    for n, u, q, t in [("Riz parfumé 5 kg", "4 500", 2, "9 000"), ("Huile Dinor 1 L", "1 600", 1, "1 600"), ("Lait Bonnet Rouge 400 g", "2 100", 4, "8 400")]:
        lines.append(f'<div class="row" style="gap: 12px; padding: 12px 0"><span class="col" style="flex: 1; gap: 2px; min-width: 0"><span style="font-size: 15px; font-weight: 700">{n}</span>'
                     f'<span style="font-size: 13px; font-weight: 600; color: {C["t2"]}">{u} × {q}</span></span>{stepper(q)}<span style="width: 64px; text-align: right">{amount(t, 15, 10)}</span></div>')
    modes = "".join(chip(m, m == "Espèces") for m in ["Espèces", "Wave", "Orange Money", "MTN MoMo", "Moov Money", "Virement", "Autre"])
    sheet = (f'<div class="col" role="dialog" aria-label="Panier" style="position: absolute; left: 0; right: 0; bottom: 0; gap: 14px; padding: 10px 20px 28px; border-radius: 24px 24px 0 0; background: {C["surface"]}; border-top: 1px solid {C["ligne_forte"]}">'
             f'<span style="align-self: center; width: 40px; height: 4px; border-radius: 2px; background: {C["ligne_forte"]}"></span>'
             f'<div class="row" style="justify-content: space-between"><span class="col"><h2 style="font-size: 20px; font-weight: 800">Panier</h2>{muted("7 articles")}</span>'
             f'<button class="btn" style="width: 40px; height: 40px; border-radius: 12px; background: {C["sureleve"]}" aria-label="Fermer le panier">{ic("x", 20)}</button></div>'
             f'<div class="col">{"".join(f"<div style=\"border-top: 1px solid {C["ligne"]}\">{l}</div>" if i else l for i, l in enumerate(lines))}</div>'
             + banner("attention", "Lait Bonnet Rouge : 3 en stock sur ce téléphone", "Vous en vendez 4. La vente reste possible, l’écart sera signalé.") +
             f'<div class="row" style="justify-content: space-between; align-items: baseline; padding-top: 4px"><span style="font-size: 16px; font-weight: 700">Total</span>{amount("19 000", 30)}</div>'
             + segmented(["Payée maintenant", "À payer plus tard"], 0) +
             f'<div class="col" style="gap: 8px"><span style="font-size: 13px; font-weight: 600; color: {C["t2"]}">Moyen de paiement, pour votre suivi</span><div class="row" style="gap: 8px; flex-wrap: wrap">{modes}</div></div>'
             + button("principal", "Valider la vente", "check") +
             f'<span class="row" style="gap: 6px; justify-content: center">{ic("info", 14, C["t2"])}{muted("GestStock n’encaisse aucun paiement.", 12)}</span></div>')
    inner = caisse_top() + f'<div style="padding: 12px 20px 0">{caisse_list()}</div>' + f'<div style="position: absolute; inset: 0; background: rgba(5,10,22,0.72)"></div>' + sheet
    screen("ecrans/Panier.dc.html", "Panier", 1000, inner)


# ---------------------------------------------------------------- 06 Détail vente
def vente():
    items = [kv("Riz parfumé 5 kg", amount("9 000", 15, 10)), kv("Huile Dinor 1 L", amount("1 600", 15, 10))]
    items = [f'<div class="row" style="justify-content: space-between; gap: 12px; padding: 14px 16px"><span class="col" style="gap: 2px"><span style="font-size: 15px; font-weight: 700">{n}</span>'
             f'<span style="font-size: 13px; font-weight: 600; color: {C["t2"]}">{d}</span></span>{amount(t, 15, 10)}</div>'
             for n, d, t in [("Riz parfumé 5 kg", "4 500 × 2", "9 000"), ("Huile Dinor 1 L", "1 600 × 1", "1 600")]]
    items.append(f'<div class="row" style="justify-content: space-between; padding: 14px 16px; background: {C["sureleve"]}"><span style="font-size: 15px; font-weight: 700">Total</span>{amount("10 600", 18)}</div>')
    timeline = "".join(
        f'<div class="row" style="gap: 12px; align-items: flex-start"><span class="col" style="align-items: center; gap: 4px; padding-top: 2px"><span style="width: 10px; height: 10px; border-radius: 5px; background: {c}"></span>'
        f'{"" if last else f"<span style=\"width: 2px; height: 30px; background: {C["ligne_forte"]}\"></span>"}</span><span class="col" style="gap: 2px"><span style="font-size: 14px; font-weight: 700">{a}</span>{muted(b)}</span></div>'
        for a, b, c, last in [("Vente enregistrée par Awa", "Lundi 7 décembre, 10:42", C["accent"], False), ("En attente d’envoi au serveur", "Partira au retour du réseau", C["attention"], True)])
    modes = "".join(chip(m, m == "Wave") for m in ["Espèces", "Wave", "Orange Money", "MTN MoMo", "Autre"])
    inner = (head_back("Vente", ("edit", "Options"), "V261207-A3F9-014") + col(
        card(f'<div class="row" style="justify-content: space-between">{pill("attention", "Non payée")}{muted("Aujourd’hui, 10:42")}</div>{amount("10 600", 40)}'
             f'<div class="row" style="gap: 8px">{ic("user", 16, C["t2"])}{muted("Vendu par Awa, Boutique Cocody")}</div>', gap=14, pad=20, radius=20)
        + banner("attention", "Enregistrée sur ce téléphone", "Envoi au serveur dès le retour du réseau. La vente reste visible même si l’envoi échoue.", "upload-cloud")
        + section_title("Articles") + group(items)
        + section_title("Règlement")
        + card(f'<span style="font-size: 15px; font-weight: 700">Le client a payé ?</span><div class="row" style="gap: 8px; flex-wrap: wrap">{modes}</div>{button("principal", "Marquer comme payée", "check")}'
               f'{muted("Le moyen choisi est noté pour votre suivi. GestStock n’encaisse rien.", 12)}', gap=14)
        + section_title("Historique") + card(timeline, gap=6)
        + f'<div style="padding-top: 8px">{button("danger", "Annuler la vente", "x")}</div>'
        + f'<p style="text-align: center">{muted("Le stock des articles sera restauré. L’annulation est tracée.", 12)}</p>', gap=16, extra="padding-bottom: 32px"))
    screen("ecrans/Vente.dc.html", "Détail d’une vente", 1340, inner)


# ---------------------------------------------------------------- 07 Produits
def produits():
    def thumb(t):
        return f'<span class="row" style="width: 44px; height: 44px; justify-content: center; border-radius: 12px; background: {C["sureleve"]}; font-size: 14px; font-weight: 800; color: {C["t2"]}; flex-shrink: 0">{t}</span>'
    rows = []
    for t, n, meta, price, ptone, plab, pending in [("HD", "Huile Dinor 1 L", "DIN-1L, Alimentation", "1 600", "succes", "24", False),
                                                     ("LB", "Lait Bonnet Rouge 400 g", "LAI-400, Alimentation", "2 100", "attention", "3", False),
                                                     ("RP", "Riz parfumé 5 kg", "RIZ-4821, Alimentation", "4 500", "succes", "36", True),
                                                     ("SM", "Savon Mon Savon", "SAV-0102, Hygiène", "350", "erreur", "0", False),
                                                     ("SU", "Sucre en morceaux 1 kg", "SUC-1000, Alimentation", "900", "succes", "52", False),
                                                     ("EA", "Eau Awa 1,5 L", "EAU-150, Boissons", "400", "succes", "120", False)]:
        pend = f'<span class="row" style="gap: 4px; font-size: 12px; font-weight: 700; color: {C["attention"]}">{ic("clock", 13, C["attention"], 2)}Modifié</span>' if pending else ""
        lab = "Rupture" if plab == "0" else f"{plab} en stock"
        rows.append(f'<a href="#" class="row" style="gap: 12px; padding: 12px 16px">{thumb(t)}<span class="col" style="flex: 1; gap: 4px; min-width: 0">'
                    f'<span style="font-size: 15px; font-weight: 700">{n}</span><span class="row" style="gap: 8px">{muted(meta, 12)}{pend}</span></span>'
                    f'<span class="col" style="gap: 6px; align-items: flex-end">{amount(price, 15, 10)}{pill(ptone, lab, False)}</span></a>')
    fab = (f'<a href="#" class="row" style="position: absolute; right: 20px; bottom: 104px; height: 56px; padding: 0 20px 0 16px; gap: 8px; border-radius: 16px; background: {C["accent"]}; color: {C["sur_accent"]}; font-size: 16px; font-weight: 800">'
           f'{ic("plus", 22, C["sur_accent"], 2.2)}Ajouter</a>')
    inner = (f'<header class="row" style="justify-content: space-between; padding: 56px 20px 12px"><h1 style="font-size: 26px; font-weight: 800; letter-spacing: -0.025em">Produits</h1>{sync("ok")}</header>'
             + col(f'<div class="row" style="gap: 10px"><div class="row" style="flex: 1; height: 52px; gap: 10px; padding: 0 14px; border-radius: 12px; background: {C["creuse"]}; border: 1px solid {C["ligne_forte"]}">{ic("search", 20, C["t2"])}'
                   f'<input aria-label="Rechercher un produit" placeholder="Nom, référence ou code-barres" style="flex: 1; min-width: 0; background: none; border: 0; outline: none; font-family: inherit; font-size: 15px; font-weight: 600; color: {C["t1"]}"></div>'
                   f'<button class="btn" style="width: 52px; height: 52px; border-radius: 12px; background: {C["sureleve"]}" aria-label="Scanner un code-barres">{ic("scan", 24)}</button></div>'
                   f'<div class="row" style="gap: 8px; overflow: hidden">{chip("Tous", True, 42)}{chip("Stock faible", False, 5)}{chip("Rupture", False, 3)}{chip("Archivés")}</div>'
                   + group(rows), gap=12) + fab)
    screen("ecrans/Produits.dc.html", "Produits", 844, inner, "Produits")


# ---------------------------------------------------------------- 08 Détail produit
def produit():
    stock = card(
        f'<div class="row" style="justify-content: space-between">{pill("succes", "En stock")}{muted("Alerte à 5 ou moins")}</div>'
        f'<div class="row" style="gap: 0; align-items: stretch">'
        f'<div class="col" style="flex: 1; gap: 4px"><span class="row" style="gap: 6px">{ic("smartphone", 16, C["t2"])}{muted("Sur ce téléphone", 13)}</span><span class="amt" style="font-size: 44px; line-height: 48px">36</span></div>'
        f'<div style="width: 1px; background: {C["ligne"]}; margin: 0 16px"></div>'
        f'<div class="col" style="flex: 1; gap: 4px"><span class="row" style="gap: 6px">{ic("server", 16, C["t2"])}{muted("Confirmé par le serveur", 13)}</span><span class="amt" style="font-size: 44px; line-height: 48px; color: {C["t2"]}">38</span></div></div>'
        f'<div class="row" style="gap: 8px; padding: 10px 12px; border-radius: 10px; background: {TON["attention"][1]}">{ic("clock", 16, C["attention"], 2)}<span style="font-size: 13px; font-weight: 600">2 ventes de ce téléphone pas encore envoyées</span></div>',
        gap=16, pad=20, radius=20)
    actions = "".join(f'<button class="btn" style="flex: 1; flex-direction: column; gap: 6px; height: 72px; border-radius: 14px; background: {C["surface"]}; border: 1px solid {C["ligne"]}; color: {C["t1"]}; font-size: 13px">{ic(i, 22)}{l}</button>'
                      for i, l in [("arrow-down-in", "Entrée"), ("arrow-up-out", "Sortie"), ("clipboard-check", "Inventaire")])
    prix = card(f'<div class="row" style="justify-content: space-between; align-items: flex-end"><span class="col" style="gap: 2px">{muted("Prix de vente")}{amount("4 500", 26)}</span>'
                f'<span class="col" style="gap: 2px; align-items: flex-end">{muted("Marge par unité")}<span style="font-size: 15px; font-weight: 800; color: {C["succes"]}">700 FCFA, 15,6 %</span></span></div>'
                f'<div style="height: 1px; background: {C["ligne"]}"></div><div class="row" style="justify-content: space-between">{muted("Prix d’achat", 14)}{amount("3 800", 15, 10)}</div>', gap=14)
    infos = group([kv("Référence", "RIZ-4821"), kv("Code-barres", "6191234567890"), kv("Catégorie", "Alimentation")])
    moves = []
    for t, d, q, pos, pend in [("Vente V261207-A3F9-014", "Aujourd’hui, 10:42", "−2", False, True), ("Entrée, livraison grossiste", "5 décembre, 08:15", "+20", True, False),
                               ("Vente V261204-A3F9-006", "4 décembre, 17:30", "−4", False, False), ("Stock initial", "1er décembre, 09:00", "+22", True, False)]:
        st = (f'<span class="row" style="gap: 4px; font-size: 12px; font-weight: 700; color: {C["attention"]}">{ic("clock", 13, C["attention"], 2)}Pas encore envoyé</span>' if pend else muted(d, 12))
        moves.append(f'<div class="row" style="gap: 12px; padding: 12px 16px">{tile("arrow-down-in" if pos else "arrow-up-out", "succes" if pos else "neutre", 36, 10)}'
                     f'<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 14px; font-weight: 700">{t}</span>{st}</span>'
                     f'<span class="amt" style="font-size: 17px; color: {C["succes"] if pos else C["t1"]}">{q}</span></div>')
    inner = (head_back("Riz parfumé 5 kg", ("edit", "Modifier le produit")) + col(
        stock + f'<div class="row" style="gap: 10px">{actions}</div>' + prix + section_title("Informations") + infos
        + section_title("Mouvements de stock", link("Tout voir")) + group(moves)
        + f'<div style="padding-top: 4px">{button("tertiaire", "Archiver le produit", None, "M")}</div>', gap=14, extra="padding-bottom: 32px"))
    screen("ecrans/Produit.dc.html", "Détail d’un produit", 1240, inner)


# ---------------------------------------------------------------- 09 Ajout produit
def ajout():
    scan = (f'<a href="#" class="row" style="gap: 14px; padding: 16px; border-radius: 20px; background: {TON["succes"][1]}; border: 1px solid {TON["succes"][2]}">'
            f'{tile("scan", "succes", 48, 14)}<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 15px; font-weight: 700">Code-barres scanné</span>'
            f'<span class="amt" style="font-size: 17px; letter-spacing: 0.02em">6191234500017</span>{muted("Aucun produit avec ce code dans la boutique.", 12)}</span>{ic("refresh", 20, C["t2"])}</a>')
    fsec = lambda t: f'<h2 style="font-size: 17px; font-weight: 700; margin-top: 8px">{t}</h2>'
    marge = (f'<div class="row" style="justify-content: space-between; padding: 12px 14px; border-radius: 12px; background: {C["surface"]}; border: 1px solid {C["ligne"]}">'
             f'{muted("Marge calculée", 14)}<span style="font-size: 15px; font-weight: 800; color: {C["succes"]}">150 FCFA par unité, 16,7 %</span></div>')
    two = lambda a, b: f'<div class="row" style="gap: 12px; align-items: flex-start"><div style="flex: 1">{a}</div><div style="flex: 1">{b}</div></div>'
    inner = (head_back("Nouveau produit") + col(
        scan + fsec("Produit")
        + field("Nom du produit", "Sucre en morceaux 1 kg", fid="pn")
        + f'<div class="col" style="gap: 8px"><span style="font-size: 13px; font-weight: 600; color: {C["t2"]}">Catégorie</span><div class="row" style="gap: 8px; flex-wrap: wrap">{chip("Alimentation", True)}{chip("Hygiène")}{chip("Boissons")}'
          f'<button class="btn" style="height: 36px; padding: 0 12px; gap: 4px; border-radius: 999px; background: none; border: 1px dashed {C["ligne_forte"]}; color: {C["t2"]}; font-size: 14px">{ic("plus", 16, C["t2"])}Nouvelle</button></div></div>'
        + field("Référence interne", "RIZ-4821", state="error", helper="Déjà utilisée par « Riz parfumé 5 kg ». Laissez vide pour en générer une.", fid="sku")
        + fsec("Prix") + two(field("Prix d’achat", "750", trailing=f'<span style="font-weight: 700; color: {C["t2"]}">FCFA</span>', fid="pa"),
                             field("Prix de vente", "900", trailing=f'<span style="font-weight: 700; color: {C["t2"]}">FCFA</span>', fid="pv")) + marge
        + fsec("Stock") + two(field("Quantité initiale", "40", fid="qi"), field("Seuil d’alerte", "5", fid="sa"))
        + muted("Vous serez alerté quand il en restera 5 ou moins. Le stock évolue ensuite par entrées, sorties et ventes.", 12),
        gap=14, extra="padding-bottom: 120px")
        + f'<div style="position: absolute; left: 0; right: 0; bottom: 0; padding: 16px 20px 28px; background: {C["app"]}; border-top: 1px solid {C["ligne"]}">{button("principal", "Enregistrer le produit", "check")}</div>')
    screen("ecrans/AjoutProduit.dc.html", "Ajout d’un produit", 1200, inner)


# ---------------------------------------------------------------- 10 Meilleures ventes
def meilleures():
    top = card(
        f'<div class="row" style="justify-content: space-between">{pill("accent", "N° 1 du mois", False)}<span class="row" style="gap: 4px; font-size: 13px; font-weight: 700; color: {C["succes"]}">{ic("trending-up", 16, C["succes"], 2)}+18 %</span></div>'
        f'<div class="col" style="gap: 2px"><span style="font-size: 20px; font-weight: 800; letter-spacing: -0.02em">Riz parfumé 5 kg</span>{muted("96 vendus en 34 ventes")}</div>'
        f'<div class="row" style="justify-content: space-between; align-items: flex-end">{amount("432 000", 28)}<span style="font-size: 13px; font-weight: 700; color: {C["t2"]}">34 % du chiffre</span></div>'
        f'<div style="height: 8px; border-radius: 4px; background: {C["creuse"]}"><div style="width: 34%; height: 100%; border-radius: 4px; background: {C["accent"]}"></div></div>',
        gap=14, pad=20, radius=20, extra=f"border-color: {TON['accent'][2]}")
    rows = []
    for r, n, q, a, tr, tone in [(2, "Huile Dinor 1 L", 74, "118 400", "+6 %", "succes"), (3, "Lait Bonnet Rouge 400 g", 61, "128 100", "−12 %", "erreur"),
                                 (4, "Sucre en morceaux 1 kg", 58, "52 200", "Nouveau", "info"), (5, "Savon Mon Savon", 43, "15 050", "+2 %", "succes")]:
        icn = {"succes": "trending-up", "erreur": "trending-down", "info": "info"}[tone]
        rows.append(f'<div class="col" style="gap: 10px; padding: 14px 16px"><div class="row" style="gap: 12px">'
                    f'<span class="amt row" style="width: 28px; height: 28px; justify-content: center; border-radius: 8px; background: {C["sureleve"]}; font-size: 14px">{r}</span>'
                    f'<span class="col" style="flex: 1; gap: 2px; min-width: 0"><span style="font-size: 15px; font-weight: 700">{n}</span>{amount(a, 13, 10, C["t2"])}</span>'
                    f'<span class="col" style="align-items: flex-end; gap: 2px"><span style="font-size: 15px; font-weight: 800">{q} vendus</span>'
                    f'<span class="row" style="gap: 3px; font-size: 12px; font-weight: 700; color: {C[tone]}">{ic(icn, 13, C[tone], 2)}{tr}</span></span></div>'
                    f'<div style="height: 4px; border-radius: 2px; background: {C["creuse"]}; margin-left: 40px"><div style="width: {q / 96 * 100:.0f}%; height: 100%; border-radius: 2px; background: {C["ligne_forte"]}"></div></div></div>')
    nav = (f'<div class="row" style="justify-content: space-between"><button class="btn" style="width: 44px; height: 44px; background: {C["surface"]}" aria-label="Mois précédent">{ic("chevron-left", 20)}</button>'
           f'<span style="font-size: 18px; font-weight: 800">Décembre 2026</span><button class="btn" style="width: 44px; height: 44px; background: {C["surface"]}; opacity: 0.35" aria-label="Mois suivant" disabled>{ic("chevron-right", 20)}</button></div>')
    stats = (f'<div class="row" style="gap: 12px">' + "".join(card(f'{muted(l)}{v}', gap=4, extra="flex: 1")
             for l, v in [("Articles vendus", '<span class="amt" style="font-size: 24px">418</span>'), ("Chiffre d’affaires", amount("1 284 500", 20, 11))]) + '</div>')
    inner = (head_back("Meilleures ventes") + col(
        segmented(["Mois", "Année"], 0) + nav + stats + top + group(rows)
        + f'<p style="text-align: center; padding: 0 12px">{muted("Calculé sur les ventes de ce téléphone, ventes annulées exclues. Évolution par rapport au mois précédent.", 12)}</p>',
        gap=14, extra="padding-bottom: 24px"))
    screen("ecrans/MeilleuresVentes.dc.html", "Meilleures ventes", 960, inner)


# ---------------------------------------------------------------- 11 Synchronisation
def synchro():
    hero = card(f'<div class="row" style="gap: 14px">{tile("cloud-check", "succes", 52, 16)}<span class="col" style="gap: 2px"><span style="font-size: 18px; font-weight: 800">Connecté au serveur</span>{muted("Dernière synchronisation à 10:45")}</span></div>'
                f'{button("secondaire", "Synchroniser maintenant", "refresh", "M")}', gap=16, pad=20, radius=20)
    counters = '<div class="row" style="gap: 10px">' + "".join(
        card(f'<span class="amt" style="font-size: 26px; color: {c}">{v}</span>{muted(l, 12)}', gap=2, extra="flex: 1; padding: 14px")
        for v, l, c in [("0", "En attente", C["t1"]), ("1", "Échec", C["erreur"]), ("1", "Conflit", C["erreur"])]) + '</div>'
    todo = group([
        f'<a href="#" class="row" style="gap: 12px; padding: 14px 16px">{tile("merge", "erreur", 40, 12)}<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 15px; font-weight: 700">Riz parfumé 5 kg</span>{muted("Modifié aussi sur un autre appareil. Choisissez la version à garder.")}</span>{ic("chevron-right", 18, C["t3"])}</a>',
        f'<div class="col" style="gap: 12px; padding: 14px 16px"><div class="row" style="gap: 12px; align-items: flex-start">{tile("alert-triangle", "erreur", 40, 12)}<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 15px; font-weight: 700">Produit « Savon Mon Savon »</span>{muted("Refusé : cette référence est déjà utilisée sur le serveur.")}</span></div>'
        f'<div class="row" style="gap: 8px; padding-left: 52px">{button("secondaire", "Modifier", None, "M", False, extra="flex: 1")}{button("tertiaire", "Retirer", None, "M", False, extra="flex: 1")}</div></div>',
        f'<div class="row" style="gap: 12px; padding: 14px 16px; align-items: flex-start">{tile("info", "attention", 40, 12)}<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 15px; font-weight: 700">Vente V261207-B7C2-003</span>{muted("Stock insuffisant détecté : deux téléphones ont vendu le dernier article. La vente est conservée.")}</span></div>'])
    steps = "".join(f'<div class="row" style="gap: 12px; align-items: flex-start"><span class="amt row" style="width: 26px; height: 26px; justify-content: center; border-radius: 13px; background: {C["sureleve"]}; font-size: 13px; flex-shrink: 0">{i}</span>'
                    f'<span class="col" style="gap: 1px"><span style="font-size: 14px; font-weight: 700">{a}</span>{muted(b, 12)}</span></div>'
                    for i, a, b in [(1, "Enregistré sur le téléphone", "Chaque action est sauvegardée tout de suite, même sans réseau."),
                                    (2, "Envoyé automatiquement", "Au retour du réseau, à l’ouverture de l’app ou toutes les minutes."),
                                    (3, "Confirmé par le serveur", "Le stock partagé entre appareils est alors mis à jour.")])
    inner = (head_back("Synchronisation") + col(hero + counters + section_title("À traiter") + todo + section_title("Comment ça marche") + card(steps, gap=14),
                                                gap=14, extra="padding-bottom: 24px"))
    screen("ecrans/Synchronisation.dc.html", "Synchronisation", 1080, inner)


# ---------------------------------------------------------------- 12 Conflit
def conflit():
    def rowc(f, mine, server, diff):
        hl = f"background: {TON['attention'][1]};" if diff else ""
        mc = C["t1"] if diff else C["t2"]
        return (f'<div class="col" style="gap: 6px; padding: 12px 16px; {hl}"><span class="row" style="gap: 6px; font-size: 12px; font-weight: 700; color: {C["t2"]}">{f}'
                f'{pill("attention", "Différent", False) if diff else ""}</span><div class="row" style="gap: 12px"><span style="flex: 1; font-size: 15px; font-weight: 700; color: {mc}">{mine}</span>'
                f'<span style="flex: 1; font-size: 15px; font-weight: 700; color: {mc}">{server}</span></div></div>')
    headr = (f'<div class="row" style="gap: 12px; padding: 12px 16px; background: {C["sureleve"]}"><span class="row" style="flex: 1; gap: 6px; font-size: 13px; font-weight: 800">{ic("smartphone", 16)}Ce téléphone</span>'
             f'<span class="row" style="flex: 1; gap: 6px; font-size: 13px; font-weight: 800">{ic("server", 16)}Serveur</span></div>')
    table = group([headr, rowc("Nom", "Riz parfumé 5 kg", "Riz parfumé premium 5 kg", True), rowc("Prix de vente", "4 700 FCFA", "4 500 FCFA", True),
                   rowc("Prix d’achat", "3 800 FCFA", "3 800 FCFA", False), rowc("Seuil d’alerte", "5", "5", False)])

    def option(title, sub, on):
        ring = f"border: 2px solid {C['accent']};" if on else f"border: 1px solid {C['ligne']};"
        dot = (f'<span class="row" style="width: 22px; height: 22px; justify-content: center; border-radius: 11px; border: 2px solid {C["accent"] if on else C["ligne_forte"]}; flex-shrink: 0">'
               + (f'<span style="width: 10px; height: 10px; border-radius: 5px; background: {C["accent"]}"></span>' if on else "") + '</span>')
        return (f'<label class="row" style="gap: 14px; padding: 16px; border-radius: 14px; background: {C["surface"]}; {ring}">{dot}<span class="col" style="gap: 2px">'
                f'<span style="font-size: 15px; font-weight: 700">{title}</span>{muted(sub)}</span></label>')
    inner = (head_back("Conflit à résoudre") + col(
        f'<div class="row" style="gap: 14px">{tile("merge", "erreur", 48, 14)}<span class="col" style="gap: 2px"><span style="font-size: 18px; font-weight: 800">Riz parfumé 5 kg</span>{muted("Modifié sur un autre appareil pendant que vous étiez hors ligne.")}</span></div>'
        + table + section_title("Quelle version garder ?")
        + f'<div class="col" role="radiogroup" style="gap: 10px">{option("Garder la version du serveur", "Votre modification sur ce téléphone est abandonnée.", True)}{option("Garder ma version", "Elle remplace celle du serveur.", False)}</div>'
        + button("principal", "Appliquer ce choix", "check")
        + banner("info", "Le stock n’est pas concerné", "Il se calcule à partir des mouvements enregistrés sur chaque appareil : aucune vente n’est perdue."),
        gap=14, extra="padding-bottom: 24px"))
    screen("ecrans/Conflit.dc.html", "Gestion d’un conflit", 940, inner)


# ---------------------------------------------------------------- 13 Plus
def plus():
    soon = pill("neutre", "Bientôt", False)
    prof = card(f'<div class="row" style="gap: 14px"><span class="row" style="width: 52px; height: 52px; justify-content: center; border-radius: 16px; background: {C["accent"]}; color: {C["sur_accent"]}; font-size: 18px; font-weight: 800">AK</span>'
                f'<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 17px; font-weight: 800">Awa Koné</span>{muted("Propriétaire, Boutique Awa")}</span>{ic("chevron-right", 18, C["t3"])}</div>'
                f'<div class="row" style="justify-content: space-between; padding: 12px 14px; border-radius: 12px; background: {C["creuse"]}"><span class="col" style="gap: 1px"><span style="font-size: 14px; font-weight: 700">Forfait Gratuit</span>{muted("1 boutique sur 1, 2 utilisateurs", 12)}</span>{pill("succes", "Actif")}</div>', gap=14, pad=18, radius=20)

    def g(title, rows):
        return section_title(title) + group(rows)
    inner = (f'<header class="row" style="justify-content: space-between; padding: 56px 20px 12px"><h1 style="font-size: 26px; font-weight: 800; letter-spacing: -0.025em">Plus</h1>{sync("ok")}</header>' + col(
        prof
        + g("Boutique", [menu_row("store", "Changer de boutique", "Boutique Cocody"), menu_row("package-plus", "Ajouter une boutique", "Selon votre forfait")])
        + g("Gestion", [menu_row("users", "Équipe et vendeurs", "Rôles et accès"), menu_row("tag", "Catégories"), menu_row("clipboard-check", "Inventaire", "Compter et corriger les écarts"),
                        menu_row("truck", "Fournisseurs", None, soon)])
        + g("Rapports", [menu_row("trophy", "Meilleures ventes", "Classement du mois et de l’année", "chevron", "accent"), menu_row("wallet", "Ventes non payées", "3 ventes, 35 500 FCFA"),
                         menu_row("file-text", "Rapports et exports", "PDF et Excel", soon)])
        + g("Application", [menu_row("refresh", "Synchronisation", "Dernière à 10:45"), menu_row("printer", "Ticket de caisse", None, soon), menu_row("settings", "Paramètres"),
                            menu_row("help", "Aide et support"), menu_row("shield-check", "Confidentialité", "Vos données et leur conservation")])
        + f'<div style="margin-top: 8px">{group([menu_row("log-out", "Se déconnecter", None, "", "neutre", True)])}</div>'
        + f'<p style="text-align: center">{muted("GestStock 0.2.0", 12)}</p>', gap=12, extra="padding-bottom: 110px"))
    screen("ecrans/Plus.dc.html", "Menu Plus", 1640, inner, "Plus")


ALL = dict(Bienvenue=bienvenue, Connexion=connexion, Inscription=inscription, Accueil=accueil, Caisse=caisse, Panier=panier, Vente=vente,
           Produits=produits, Produit=produit, AjoutProduit=ajout, MeilleuresVentes=meilleures, Synchronisation=synchro, Conflit=conflit, Plus=plus)

if __name__ == "__main__":
    import os
    os.makedirs("project/ecrans", exist_ok=True)
    for name in (sys.argv[1:] or ALL):
        ALL[name]()
    for p, html in OUT.items():
        open("project/" + p, "w").write(html)
        print(p, len(html))
