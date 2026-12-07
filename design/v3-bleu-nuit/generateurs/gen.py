# Génère tous les artboards du canevas v3 dans project/
import os, zlib
from ds3 import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "canevas")
os.makedirs(OUT, exist_ok=True)
FILES = {}


def f(n):
    return f"{n:,}".replace(",", " ")


def save(name, html):
    FILES[name] = html
    open(f"{OUT}/{name}", "w").write(html)


def body(*parts, gap=24, pb=112, pt=8):
    return f'<div class="col" style="gap: {gap}px; padding: {pt}px 20px {pb}px">{"".join(parts)}</div>'


def row(*parts, gap=12, extra=""):
    return f'<div class="row" style="gap: {gap}px; {extra}">{"".join(parts)}</div>'


def col(*parts, gap=4, extra=""):
    return f'<div class="col" style="gap: {gap}px; {extra}">{"".join(parts)}</div>'


def scroller(*parts):
    return f'<div class="row hs" style="gap: 8px; margin: 0 -20px; padding: 0 20px; overflow-x: auto">{"".join(parts)}</div>'


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def cr(a, b):
    a, b = lum(a), lum(b)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


# ---------------------------------------------------------------- données
P = [  # nom, catégorie, sku, achat, vente, stock, seuil
    ("Riz parfumé 5 kg", "Alimentation", "RIZ-005", 3900, 4500, 24, 10),
    ("Huile de palme 1 L", "Épicerie", "HUI-001", 1450, 1800, 2, 8),
    ("Lait en poudre 400 g", "Alimentation", "LAI-400", 1900, 2300, 15, 6),
    ("Savon de ménage", "Hygiène", "SAV-200", 900, 1200, 0, 12),
    ("Eau minérale 1,5 L", "Boissons", "EAU-150", 300, 400, 96, 24),
    ("Sucre en morceaux 1 kg", "Épicerie", "SUC-001", 750, 900, 31, 10),
    ("Boisson gazeuse 33 cl", "Boissons", "BOI-033", 380, 500, 7, 12),
    ("Spaghetti 500 g", "Alimentation", "SPA-500", 500, 650, 44, 15),
]


def stock_pill(q, s):
    if q == 0:
        return pill("err", "Rupture")
    if q <= s:
        return pill("warn", "Stock bas")
    return pill("ok", "En stock")


def add_btn(href=None):
    tag, h = ("a", f' href="{href}"') if href else ("button", "")
    return (f'<{tag}{h} class="btn" aria-label="Ajouter au panier" style="width: 44px; height: 44px; padding: 0; border-radius: 22px; background: {C["em_bg"]}; flex-shrink: 0">'
            f'{ic("plus", 22, C["em_txt"], 2.2)}</{tag}>')


def pos_row(p, inc=0, href=None):
    n, cat, sku, a, v, q, s = p
    if q == 0:
        right = pill("err", "Rupture")
        stock = muted("Plus en stock", 13, C["err"])
    else:
        right = stepper(inc, True) if inc else add_btn(href)
        stock = muted(f"{q} en stock", 13, C["warn"] if q <= s else C["t2"])
    op = ""
    return (f'<div class="row" style="gap: 12px; padding: 12px 16px; {op}{f"background: {C["em_bg"]};" if inc else ""}">{thumb(cat)}'
            f'<div class="col" style="flex: 1; gap: 2px; min-width: 0">{strong(n)}{row(amount(f(v), 15, unit=11), stock, gap=8)}</div>{right}</div>')


def product_row(p, href="ProduitDetail.dc.html", pending=False):
    n, cat, sku, a, v, q, s = p
    extra = f'<div style="margin-top: 4px">{track(2)}</div>' if pending else ""
    return (f'<a href="{href}" class="row" style="gap: 12px; padding: 14px 16px; align-items: flex-start">{thumb(cat)}'
            f'<div class="col" style="flex: 1; gap: 3px; min-width: 0">{strong(n)}{muted(f"{sku} · Achat {f(a)} · Vente {f(v)}", 13)}{extra}</div>'
            f'<div class="col" style="gap: 6px; align-items: flex-end"><span class="amt" style="font-size: 18px">{q}</span>{stock_pill(q, s)}</div></a>')


def kv(k, v, big=False):
    return (f'<div class="row" style="justify-content: space-between; gap: 12px; min-height: 28px">{muted(k, 14)}'
            f'{v if v.startswith("<") else strong(v, 15)}</div>')


def stat(label, value, icon, tone=None, sub=None, href="#"):
    s = muted(sub, 12) if sub else ""
    return (f'<a href="{href}" class="col" style="gap: 10px; padding: 16px; border-radius: 16px; background: {C["card"]}">'
            f'{row(tile(icon, tone, 32, 10), muted(label, 13), gap=10)}<span class="amt" style="font-size: 24px; line-height: 28px">{value}</span>{s}</a>')


def bars(vals, labels, hi, h=120, money=False):
    m = max(vals)
    out = []
    for i, (v, l) in enumerate(zip(vals, labels)):
        on = i == hi
        out.append(f'<div class="col" style="flex: 1; align-items: center; gap: 8px">'
                   f'<span style="font-size: 11px; font-weight: 600; color: {C["t1"] if on else C["t2"]}">{v}</span>'
                   f'<div style="width: 100%; max-width: 28px; height: {round(h * v / m)}px; border-radius: 6px 6px 2px 2px; background: {C["em"] if on else C["line2"]}"></div>'
                   f'<span style="font-size: 12px; font-weight: {700 if on else 500}; color: {C["t1"] if on else C["t2"]}">{l}</span></div>')
    return f'<div class="row" style="gap: 8px; align-items: flex-end; height: {h + 50}px">{"".join(out)}</div>'


def hbar(share, color=None):
    return (f'<div style="height: 8px; border-radius: 4px; background: {C["surf"]}; overflow: hidden">'
            f'<div style="width: {share}%; height: 100%; border-radius: 4px; background: {color or C["em_txt"]}"></div></div>')


TOP = [("Eau minérale 1,5 L", "Boissons", 312, 124800, 18), ("Riz parfumé 5 kg", "Alimentation", 86, 387000, 9),
       ("Boisson gazeuse 33 cl", "Boissons", 240, 120000, -4), ("Spaghetti 500 g", "Alimentation", 174, 113100, 12),
       ("Sucre en morceaux 1 kg", "Épicerie", 121, 108900, 3), ("Lait en poudre 400 g", "Alimentation", 44, 101200, -7),
       ("Huile de palme 1 L", "Épicerie", 52, 93600, 21), ("Savon de ménage", "Hygiène", 61, 73200, 0)]


def top_row(i, t, maxq, detail=False):
    n, cat, q, ca, d = t
    rank = (f'<span class="row" style="width: 28px; height: 28px; justify-content: center; border-radius: 8px; flex-shrink: 0; '
            f'background: {C["em_bg"] if i == 0 else C["surf"]}; {DISPLAY} font-size: 14px; font-weight: 800; color: {C["em_txt"] if i == 0 else C["t1"]}">{i + 1}</span>')
    trend = ""
    if detail:
        tone, icn = ("ok", "trending-up") if d > 0 else (("err", "trending-down") if d < 0 else ("neutre", "minus"))
        trend = f'<span class="row" style="gap: 4px; font-size: 12px; font-weight: 600; color: {TON[tone][0]}">{ic(icn, 14, TON[tone][0], 2)}{"+" if d > 0 else ""}{d} %</span>'
    return (f'<div class="row" style="gap: 12px; padding: 14px 16px; align-items: flex-start">{rank}'
            f'<div class="col" style="flex: 1; gap: 8px; min-width: 0"><div class="row" style="justify-content: space-between; gap: 8px">{strong(n, 15)}'
            f'{amount(f(ca), 15, unit=11)}</div>{hbar(round(100 * q / maxq))}'
            f'<div class="row" style="justify-content: space-between">{muted(f"{q} vendus", 13)}{trend}</div></div></div>')


# ================================================================ AUTH
def auth_head(t, sub, back=None):
    b = f'<div style="margin: 0 -12px">{icon_button("arrow-left", "Retour", href=back)}</div>' if back else f'<img src="{LOGO}" alt="GestStock" style="width: 56px; height: 56px; border-radius: 16px">'
    return col(b, title(t, 28), f'<p style="font-size: 15px; line-height: 22px; color: {C["t2"]}">{sub}</p>', gap=12)


def auth_screen(name, t, h, inner):
    save(name, phone(t, h, f'<div class="col" style="gap: 28px; padding: 56px 20px 32px">{inner}</div>'))


def gen_auth():
    pts = [("cart", "Vendez en trois touches", "Recherche, scan ou catégorie, puis panier."),
           ("package", "Suivez stock et impayés", "Alertes de rupture et ventes à encaisser."),
           ("cloud-off", "Même sans réseau", "Tout reste sur le téléphone, puis part au serveur.")]
    lst = "".join(row(tile(i, "brand", 44, 14), col(strong(a, 15), muted(b, 13)), gap=14, extra="align-items: flex-start") for i, a, b in pts)
    hero = (f'<div class="col" style="gap: 20px; padding: 28px 20px 24px; border-radius: 28px; background: {C["card"]}">'
            f'{row(f"<img src=\"{LOGO}\" alt=\"\" style=\"width: 48px; height: 48px; border-radius: 14px\">", f"<span style=\"{DISPLAY} font-size: 20px; font-weight: 800\">GestStock</span>")}'
            f'<h1 style="{DISPLAY} font-size: 32px; font-weight: 800; line-height: 38px; letter-spacing: -0.02em">La caisse et le stock de votre boutique, dans votre poche.</h1>'
            f'{col(lst, gap=18)}</div>')
    inner = (hero + col(button("primaire", "Créer mon compte", href="Inscription.dc.html"),
                        button("contour", "J’ai déjà un compte", href="Connexion.dc.html"), gap=12)
             + f'<p style="text-align: center; font-size: 13px; color: {C["t2"]}">Gratuit pendant le lancement. Aucune carte demandée.</p>')
    save("Main.dc.html", phone("Bienvenue", 844, f'<div class="col" style="gap: 24px; padding: 56px 20px 32px">{inner}</div>'))

    eye = icon_button("eye", "Afficher le mot de passe", size=40, color=C["t2"])
    auth_screen("Connexion.dc.html", "Connexion", 844, auth_head("Connexion", "Retrouvez votre boutique et vos ventes.")
                + col(field("Téléphone ou e-mail", "07 48 •• •• 21", "user", state="filled"),
                      field("Mot de passe", "••••••••", "lock", eye, state="focus"),
                      f'<div class="row" style="justify-content: flex-end; margin-top: -8px">{link("Mot de passe oublié ?", "MotDePasseOublie.dc.html")}</div>', gap=16)
                + button("primaire", "Se connecter", href="Accueil.dc.html")
                + f'<p style="text-align: center; font-size: 14px; color: {C["t2"]}">Pas encore de compte ? <a href="Inscription.dc.html" style="font-weight: 600; color: {C["em_txt"]}">Créer un compte</a></p>')

    auth_screen("Inscription.dc.html", "Inscription", 1080, auth_head("Créer votre compte", "Une boutique offerte pendant le lancement.", "Main.dc.html")
                + col(field("Votre nom", "Awa Koné", "user", state="filled"),
                      field("Nom de la boutique", "Boutique Cocody", "store", state="filled"),
                      field("Téléphone", "", "phone", placeholder="07 00 00 00 00", state="focus", mode="tel"),
                      field("E-mail (facultatif)", "", "mail", placeholder="vous@exemple.ci", mode="email"),
                      field("Mot de passe", "", "lock", eye, helper="8 caractères minimum, dont un chiffre."), gap=16)
                + checkbox("J’accepte les conditions d’utilisation", True)
                + button("primaire", "Créer mon compte", href="AccueilPremierLancement.dc.html")
                + f'<p style="text-align: center; font-size: 14px; color: {C["t2"]}">Déjà inscrit ? <a href="Connexion.dc.html" style="font-weight: 600; color: {C["em_txt"]}">Se connecter</a></p>')

    auth_screen("MotDePasseOublie.dc.html", "Mot de passe oublié", 844, auth_head("Mot de passe oublié", "Indiquez l’identifiant de votre compte. Nous y envoyons un code à 6 chiffres.", "Connexion.dc.html")
                + col(muted("Recevoir le code par", 13), segmented(["SMS", "E-mail"], 0), gap=8)
                + field("Numéro du compte", "07 48 •• •• 21", "phone", state="focus", mode="tel", helper="Le numéro utilisé à l’inscription.")
                + button("primaire", "Recevoir le code", href="CodeVerification.dc.html")
                + banner("info", "Plus d’accès à ce numéro ?", "Choisissez E-mail si vous en avez renseigné un, sinon contactez l’assistance."))

    box = lambda d, on=False: (f'<span class="row amt" style="flex: 1; height: 56px; justify-content: center; border-radius: 12px; font-size: 24px; background: {C["card"]}; '
                               f'border: {"2px solid " + C["em_txt"] if on else "1px solid " + C["line2"]}">{d}</span>')
    auth_screen("CodeVerification.dc.html", "Code de vérification", 844, auth_head("Entrez le code", "Envoyé par SMS au numéro se terminant par 21.", "MotDePasseOublie.dc.html")
                + col(f'<div class="row" role="group" aria-label="Code à 6 chiffres" style="gap: 8px">{"".join(box(d) for d in "48271")}{box("6", True)}</div>',
                      row(ic("clock", 16, C["t2"]), muted("Renvoyer le code dans 0:42", 14), gap=8), gap=14)
                + button("primaire", "Vérifier le code", href="Reinitialisation.dc.html")
                + f'<div class="row" style="justify-content: center">{link("Recevoir le code par e-mail", "MotDePasseOublie.dc.html")}</div>')

    rule = lambda t, ok: row(ic("check" if ok else "x", 16, C["ok"] if ok else C["t2"], 2.4), muted(t, 13, C["t1"] if ok else C["t2"]), gap=8)
    auth_screen("Reinitialisation.dc.html", "Nouveau mot de passe", 844, auth_head("Nouveau mot de passe", "Code vérifié. Choisissez un mot de passe que vous n’utilisez pas ailleurs.", "CodeVerification.dc.html")
                + col(field("Nouveau mot de passe", "••••••••••", "lock", eye, state="filled"),
                      col(rule("8 caractères minimum", True), rule("Au moins un chiffre", True), gap=6),
                      field("Confirmer le mot de passe", "•••••••", "lock", state="error", helper="Les deux mots de passe sont différents."), gap=16)
                + button("primaire", "Enregistrer le mot de passe", href="Connexion.dc.html"))


# ================================================================ ACCUEIL
def gen_dashboard():
    hero = card(
        row(muted("Chiffre d’affaires du jour", 14), pill("ok", "+12 % vs hier", False), extra="justify-content: space-between")
        + amount("187 500", 40)
        + f'<div class="row" style="height: 10px; border-radius: 5px; overflow: hidden; gap: 2px"><div style="flex: 164; background: {C["ok"]}"></div><div style="flex: 23.5; background: {C["warn"]}"></div></div>'
        + row(row(f'<span style="width: 8px; height: 8px; border-radius: 4px; background: {C["ok"]}"></span>', muted("Payé 164 000", 13, C["t1"]), gap=6),
              row(f'<span style="width: 8px; height: 8px; border-radius: 4px; background: {C["warn"]}"></span>', muted("Impayé 23 500", 13, C["t1"]), gap=6), gap=20),
        gap=14, pad=20)
    stats = (f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px">'
             + stat("Ventes", "23", "receipt", None, "dont 3 en attente d’envoi", "Ventes.dc.html")
             + stat("Impayés", "2", "wallet", "warn", "23 500 FCFA à encaisser", "Ventes.dc.html")
             + stat("Produits", "148", "package", None, "6 sous le seuil", "Produits.dc.html")
             + stat("Ruptures", "3", "alert-triangle", "err", "à réapprovisionner", "Produits.dc.html") + '</div>')
    qa = [("cart", "Nouvelle vente", "Vente.dc.html"), ("scan", "Scanner", "Scanner.dc.html"),
          ("package-plus", "Ajouter un produit", "ProduitFormulaire.dc.html"), ("trophy", "Meilleures ventes", "MeilleuresVentes.dc.html")]
    quick = (f'<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px">'
             + "".join(f'<a href="{h}" class="col" style="align-items: center; gap: 8px; text-align: center">'
                       f'<span class="row" style="width: 56px; height: 56px; justify-content: center; border-radius: 18px; background: {C["em"] if i == 0 else C["surf"]}">{ic(icn, 24, "#FFFFFF" if i == 0 else C["t1"], 2)}</span>'
                       f'<span style="font-size: 12px; font-weight: 600; line-height: 16px">{l}</span></a>' for i, (icn, l, h) in enumerate(qa)) + '</div>')
    alerts = col(banner("err", "3 produits en rupture", "Savon de ménage, Allumettes, Piles AA.", action=link("Voir les produits", "Produits.dc.html")),
                 banner("warn", "2 ventes impayées", "23 500 FCFA, la plus ancienne date d’hier.", action=link("Voir les impayés", "Ventes.dc.html")), gap=12)
    chart = card(h2("Ventes de la semaine", muted("FCFA, en milliers", 12))
                 + bars([142, 96, 168, 121, 205, 233, 188], ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Auj."], 6, 110), gap=16, pad=16)
    top = col(h2("Meilleures ventes du mois", link("Tout voir", "MeilleuresVentes.dc.html")),
              group([top_row(i, t, 312) for i, t in enumerate(TOP[:3])]), gap=8)
    inner = appbar_main() + body(segmented(["Aujourd’hui", "7 jours", "Mois", "Période"], 0, {3: "PeriodePersonnalisee.dc.html"}), hero, stats, quick, alerts, chart, top, gap=20)
    save("Accueil.dc.html", phone("Accueil", 1700, inner, "Accueil"))

    # période personnalisée : feuille
    days = []
    for d in range(1, 32):
        sel = 1 <= d <= 7
        edge = d in (1, 7)
        bg = C["em"] if edge else (C["em_bg"] if sel else "transparent")
        days.append(f'<span class="row" style="height: 40px; justify-content: center; border-radius: {20 if edge else 8}px; background: {bg}; '
                    f'font-size: 14px; font-weight: {700 if sel else 500}; color: {"#FFFFFF" if edge else (C["em_txt"] if sel else C["t1"])}">{d}</span>')
    pad = "".join("<span></span>" for _ in range(1))
    cal = (f'<div style="display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px">'
           + "".join(f'<span style="text-align: center; font-size: 12px; font-weight: 600; color: {C["t2"]}">{x}</span>' for x in "LMMJVSD")
           + pad + "".join(days) + '</div>')
    sh = sheet(h2("Période personnalisée", icon_button("x", "Fermer", size=40, href="Accueil.dc.html"))
               + row(field("Du", "01/12/2026", "calendar", state="focus"), field("Au", "07/12/2026", "calendar", state="filled"), gap=12)
               + row(icon_button("chevron-left", "Mois précédent", size=40), f'<span style="flex: 1; text-align: center; {DISPLAY} font-size: 16px; font-weight: 700">Décembre 2026</span>',
                     icon_button("chevron-right", "Mois suivant", size=40))
               + cal + row(button("contour", "Effacer", href="Accueil.dc.html"), button("primaire", "Appliquer", href="Accueil.dc.html"), gap=12), top=196)
    save("PeriodePersonnalisee.dc.html", phone("Période personnalisée", 1000, appbar_main() + body(segmented(["Aujourd’hui", "7 jours", "Mois", "Période"], 3), hero), "Accueil", scrim() + sh))

    # premier lancement
    first = appbar_main(state="ok") + body(
        card(title("Bienvenue, Awa", 22) + muted("Trois étapes et votre caisse est prête.", 14)
             + col(*[row(tile(i, "brand" if k == 0 else None, 36, 10), col(strong(a, 15), muted(b, 13)), gap=12) for k, (i, a, b) in enumerate(
                 [("package-plus", "Ajoutez vos premiers produits", "Saisie manuelle ou scan du code-barres."),
                  ("cart", "Enregistrez une vente", "Elle reste sur ce téléphone même sans réseau."),
                  ("users", "Invitez un caissier", "Facultatif. Chacun a son propre accès.")])], gap=16)
             + button("primaire", "Ajouter un produit", "plus", href="ProduitFormulaire.dc.html"), gap=16, pad=20),
        empty("bar-chart", "Pas encore de ventes", "Vos chiffres, alertes et meilleures ventes s’afficheront ici dès la première vente.", button("contour", "Faire une vente", href="Vente.dc.html")))
    save("AccueilPremierLancement.dc.html", phone("Accueil, premier lancement", 960, first, "Accueil"))


# ================================================================ CAISSE
def cart_bar(n=3, total="9 900"):
    return (f'<a href="Panier.dc.html" class="row" style="position: absolute; left: 12px; right: 12px; bottom: 92px; height: 64px; padding: 0 16px 0 12px; gap: 12px; border-radius: 18px; '
            f'background: {C["em"]}; box-shadow: 0 8px 24px rgba(0,0,0,0.4)">'
            f'<span class="row" style="width: 40px; height: 40px; justify-content: center; border-radius: 12px; background: {C["em_press"]}; position: relative">{ic("cart", 22, "#FFFFFF", 2)}'
            f'<span class="row" style="position: absolute; top: -6px; right: -6px; min-width: 20px; height: 20px; justify-content: center; border-radius: 10px; background: #FFFFFF; color: {C["em_press"]}; font-size: 12px; font-weight: 800">{n}</span></span>'
            f'<span class="col" style="flex: 1; gap: 0"><span style="font-size: 12px; font-weight: 600; color: #FFFFFF">{n} articles</span>'
            f'<span class="amt" style="font-size: 20px; color: #FFFFFF">{total} <span style="font-family: Inter; font-size: 12px; font-weight: 600; letter-spacing: 0">FCFA</span></span></span>'
            f'<span class="row" style="gap: 4px; font-size: 15px; font-weight: 700; color: #FFFFFF">Voir le panier{ic("chevron-right", 18, "#FFFFFF", 2.2)}</span></a>')


CATS = lambda a=0: scroller(*[chip(l, i == a, c) for i, (l, c) in enumerate([("Tout", 148), ("Alimentation", 52), ("Boissons", 31), ("Épicerie", 38), ("Hygiène", 27)])])


def gen_pos():
    lst = group([pos_row(P[0], 1), pos_row(P[4], 2), pos_row(P[2]), pos_row(P[1], href="VenteStockInsuffisant.dc.html"), pos_row(P[3]), pos_row(P[7]), pos_row(P[6])])
    inner = appbar_title("Vente", "attente") + body(search(scan_href="Scanner.dc.html"), CATS(), lst, gap=16, pb=180)
    save("Vente.dc.html", phone("Vente", 1100, inner, "Vente", cart_bar()))

    nf = appbar_title("Vente", "attente") + body(
        f'<div class="row" style="height: 52px; gap: 10px; padding: 0 16px; border-radius: 26px; background: {C["card"]}; border: 2px solid {C["em_txt"]}">{ic("search", 20, C["em_txt"])}'
        f'<span style="flex: 1; font-size: 15px">attiéké 1 kg</span>{icon_button("x", "Effacer la recherche", size=36, color=C["t2"])}</div>',
        empty("search", "Aucun produit « attiéké 1 kg »", "Vérifiez l’orthographe, ou créez le produit pour le vendre tout de suite.",
              col(button("primaire", "Créer ce produit", "plus", href="ProduitFormulaire.dc.html"), button("texte", "Scanner le code-barres", "scan", href="Scanner.dc.html"), gap=8)),
        banner("info", "Code-barres inconnu", "Le code 6 191 234 567 890 n’est associé à aucun produit de cette boutique.",
               action=link("L’associer à un produit", "ProduitFormulaire.dc.html")), gap=20, pb=180)
    save("VenteIntrouvable.dc.html", phone("Vente, produit introuvable", 900, nf, "Vente", cart_bar()))

    sh = sheet(row(tile("alert-triangle", "warn", 44, 14), col(f'<h2 style="{DISPLAY} font-size: 20px; font-weight: 700">Stock insuffisant</h2>', muted("Huile de palme 1 L", 14)))
               + f'<p style="font-size: 15px; line-height: 22px; color: {C["t1"]}">Vous ajoutez 3 unités, il en reste 2 selon ce téléphone.</p>'
               + card(kv("Demandé", "3") + kv("Disponible", pill("warn", "2 en stock")) + kv("Dernière synchro", "il y a 4 min"), gap=6, bg=C["surf"])
               + muted("Une vente faite sur un autre appareil peut ne pas être encore arrivée.", 13)
               + col(button("primaire", "Vendre les 2 disponibles", href="Panier.dc.html"), button("contour", "Annuler", href="Vente.dc.html"), gap=10), top=430)
    base = appbar_title("Vente", "attente") + body(search(), CATS(), group([pos_row(P[0], 1), pos_row(P[1], 2), pos_row(P[2])]), gap=16)
    save("VenteStockInsuffisant.dc.html", phone("Vente, stock insuffisant", 900, base, "Vente", scrim() + sh))

    # Scanner
    corner = lambda pos: f'<span style="position: absolute; {pos}; width: 36px; height: 36px; border-color: {C["em_txt"]}; border-style: solid; border-width: 0"></span>'
    vf = (f'<div style="position: relative; width: 280px; height: 180px; margin: 0 auto">'
          + corner("top: 0; left: 0; border-top-width: 4px; border-left-width: 4px; border-top-left-radius: 16px")
          + corner("top: 0; right: 0; border-top-width: 4px; border-right-width: 4px; border-top-right-radius: 16px")
          + corner("bottom: 0; left: 0; border-bottom-width: 4px; border-left-width: 4px; border-bottom-left-radius: 16px")
          + corner("bottom: 0; right: 0; border-bottom-width: 4px; border-right-width: 4px; border-bottom-right-radius: 16px")
          + f'<div style="position: absolute; left: 20px; right: 20px; top: 89px; height: 2px; background: {C["em_txt"]}"></div></div>')
    sc = (f'<div class="col" style="height: 844px; background: #060A14; padding: 44px 8px 0">'
          + row(icon_button("x", "Fermer le scanner", href="Vente.dc.html"), f'<span style="flex: 1; {DISPLAY} font-size: 18px; font-weight: 700">Scanner</span>', icon_button("sparkles", "Lampe", True))
          + f'<div class="col" style="flex: 1; justify-content: center; gap: 28px; padding: 0 12px">{vf}<p style="text-align: center; font-size: 15px; color: {C["t1"]}">Placez le code-barres dans le cadre</p></div>'
          + f'<div class="col" style="gap: 12px; padding: 16px 12px 32px">'
          + card(row(thumb("Boissons", 44), col(strong("Eau minérale 1,5 L"), muted("Ajouté au panier · 2 au total", 13)), pill("ok", "+1", False)), pad=12)
          + button("secondaire", "Saisir le code à la main", "edit") + '</div></div>')
    save("Scanner.dc.html", phone("Scanner", 844, sc))

    # Panier
    def cart_item(p, q):
        n, cat, sku, a, v, st, s = p
        return (f'<div class="col" style="gap: 12px; padding: 14px 16px">{row(thumb(cat, 44), col(strong(n), muted(f"{f(v)} FCFA l’unité", 13), extra="flex: 1; min-width: 0"), icon_button("trash", f"Retirer {n}", size=40, color=C["t2"]))}'
                f'{row(stepper(q, True), amount(f(v * q), 18), extra="justify-content: space-between")}</div>')
    modes = ["Espèces", "Wave", "Orange Money", "MTN MoMo", "Moov Money", "Virement bancaire", "Autre"]
    pay = col(h2("Mode de paiement"), muted("Pour votre suivi uniquement. GestStock n’encaisse aucun paiement.", 13),
              f'<div class="row" style="flex-wrap: wrap; gap: 8px; margin-top: 6px">{"".join(chip(m, m == "Wave") for m in modes)}</div>', gap=6)
    tot = card(kv("Sous-total (3 articles)", "9 900 FCFA") + f'<div style="height: 1px; background: {C["line"]}"></div>'
               + row(strong("Total", 16), amount("9 900", 30), extra="justify-content: space-between"), gap=10)
    acts = (f'<div class="col" style="position: absolute; left: 0; right: 0; bottom: 0; gap: 10px; padding: 16px 20px 28px; background: {C["card"]}; border-radius: 24px 24px 0 0">'
            + button("primaire", "Marquer comme payé", "check", href="VenteEnregistree.dc.html")
            + button("contour", "Marquer comme impayé", "clock", href="VenteDetail.dc.html") + '</div>')
    inner = appbar_back("Panier", "Vente.dc.html", icon_button("trash", "Vider le panier", color=C["t2"]), "3 articles") + body(
        group([cart_item(P[0], 1), cart_item(P[4], 2), cart_item(P[6], 2)]), tot, pay,
        row(ic("info-circle", 18, C["t2"]), muted("Aucune information sur l’acheteur n’est demandée ni conservée.", 13), gap=8, extra="align-items: flex-start"), gap=20, pb=180)
    save("Panier.dc.html", phone("Panier", 1240, inner, None, acts))

    ok = body(
        f'<div class="col" style="align-items: center; gap: 14px; padding-top: 72px; text-align: center">{tile("check", "ok", 80, 28)}'
        f'<h1 style="{DISPLAY} font-size: 26px; font-weight: 800">Vente enregistrée</h1>{amount("9 900", 40)}{row(pill("ok", "Payée"), pill("neutre", "Wave", False), gap=8)}</div>',
        card(track(1, True) + muted("Enregistrée sur ce téléphone. Elle partira au serveur dès que le réseau revient.", 13), gap=14, pad=20),
        card(kv("Vente n°", "0143") + kv("Heure", "10:48") + kv("Articles", "3"), gap=6),
        col(button("primaire", "Nouvelle vente", "plus", href="Vente.dc.html"), button("texte", "Voir le détail", href="VenteDetail.dc.html"), gap=8), gap=20, pb=32)
    save("VenteEnregistree.dc.html", phone("Vente enregistrée", 900, ok))


# ================================================================ PRODUITS
def gen_inventory():
    st = scroller(chip("Tous", True, 148), chip("Stock bas", False, 6), chip("Rupture", False, 3), chip("Catégorie", False, None, "filter"))
    lst = group([product_row(P[0], pending=True), product_row(P[1]), product_row(P[2]), product_row(P[3]), product_row(P[4]), product_row(P[6])])
    fab = (f'<a class="btn" href="ProduitFormulaire.dc.html" style="position: absolute; right: 16px; bottom: 96px; height: 56px; padding: 0 20px 0 16px; border-radius: 16px; '
           f'background: {C["em"]}; color: #FFFFFF; font-size: 15px; box-shadow: 0 6px 16px rgba(0,0,0,0.4)">{ic("plus", 22, "#FFFFFF", 2.2)}Ajouter</a>')
    inner = appbar_title("Produits", "attente") + body(search(scan_href="Scanner.dc.html"), st,
                                                       row(muted("148 produits", 13), muted("Valeur du stock : 1 842 300 FCFA", 13), extra="justify-content: space-between"), lst, gap=16, pb=170)
    save("Produits.dc.html", phone("Produits", 1180, inner, "Produits", fab))

    n, cat, sku, a, v, q, s = P[0]
    mv = [("arrow-down-in", "Réception", "+12", "Hier, 17:20", "ok"), ("cart", "Vente n° 0141", "−1", "Aujourd’hui, 10:31", "neutre"), ("arrow-up-down", "Ajustement inventaire", "−2", "Aujourd’hui, 10:40", "warn")]
    mvr = group([row(tile(i, None, 36, 10), col(strong(t, 14), muted(d, 12), extra="flex: 1"),
                     col(f'<span class="amt" style="font-size: 16px; text-align: right">{x}</span>', track(2) if k == 2 else muted("Confirmé", 12, C["ok"]), gap=2, extra="align-items: flex-end"),
                     extra="padding: 12px 16px") for k, (i, t, x, d, tn) in enumerate(mv)])
    inner = appbar_back("Détail du produit", "Produits.dc.html", icon_button("edit", "Modifier", href="ProduitFormulaire.dc.html") + icon_button("more-vertical", "Plus d’actions")) + body(
        row(thumb(cat, 88), col(title(n, 22), muted(f"{cat} · {sku}", 14), row(ic("scan", 16, C["t2"]), muted("6 191 234 500 125", 13), gap=6), gap=6)),
        card(row(muted("Quantité en stock", 14), stock_pill(q, s), extra="justify-content: space-between")
             + row(f'<span class="amt" style="font-size: 40px">{q}</span>', muted(f"seuil d’alerte : {s}", 14), gap=12, extra="align-items: baseline")
             + banner("warn", "1 ajustement en attente d’envoi", "Compté dans la quantité affichée. Le serveur confirmera au prochain envoi."), gap=12, pad=20),
        card(kv("Prix d’achat", amount(f(a), 16, unit=11)) + kv("Prix de vente", amount(f(v), 16, unit=11)) + kv("Marge unitaire", amount(f(v - a), 16, C["ok"], unit=11)), gap=8),
        row(button("primaire", "Ajuster le stock", "arrow-up-down"), button("secondaire", "Modifier", "edit", href="ProduitFormulaire.dc.html"), gap=12),
        col(h2("Mouvements récents"), mvr, gap=8),
        button("danger", "Supprimer le produit", "trash", href="ProduitSuppression.dc.html"), gap=20, pb=32)
    save("ProduitDetail.dc.html", phone("Détail du produit", 1300, inner))

    fcfa = f'<span style="font-size: 14px; font-weight: 600; color: {C["t2"]}">FCFA</span>'
    sec = lambda t, *items: col(h2(t), card(col(*items, gap=16), pad=16), gap=10)
    scan_btn = (f'<button class="btn" aria-label="Scanner le code-barres" style="width: 40px; height: 40px; padding: 0; border-radius: 10px; background: {C["em_bg"]}">{ic("scan", 20, C["em_txt"], 2)}</button>')
    photo = (f'<button class="btn" style="height: 120px; flex-direction: column; gap: 8px; border-radius: 16px; background: {C["sunk"]}; border: 1.5px dashed {C["line2"]}; color: {C["t1"]}">'
             f'{ic("image", 28, C["t2"])}<span style="font-size: 14px; font-weight: 600">Ajouter une photo</span><span style="font-size: 12px; font-weight: 500; color: {C["t2"]}">Appareil photo ou galerie</span></button>')
    inner = appbar_back("Nouveau produit", "Produits.dc.html") + body(
        segmented(["Saisie manuelle", "Scanner"], 0),
        sec("Identification", field("Nom du produit", "Riz parfumé 5 kg", state="filled"),
            row(field("Référence (SKU)", "RIZ-005", state="filled"), gap=12),
            field("Code-barres", "6 191 234 500 125", trailing=scan_btn, state="filled", mode="numeric"),
            field("Catégorie", "Alimentation", "tag", ic("chevron-down", 20, C["t2"]), state="filled")),
        sec("Prix", f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px">'
            + field("Prix d’achat", "3 900", trailing=fcfa, state="filled", mode="numeric") + field("Prix de vente", "4 5", trailing=fcfa, state="focus", mode="numeric") + '</div>',
            row(ic("trending-up", 16, C["ok"]), muted("Marge prévue : 600 FCFA par unité", 13, C["t1"]), gap=8)),
        sec("Stock", f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px">'
            + field("Quantité initiale", "", placeholder="0", mode="numeric") + field("Seuil d’alerte", "", placeholder="10", mode="numeric") + '</div>',
            muted("Une alerte apparaît quand la quantité passe sous ce seuil.", 13)),
        sec("Autres informations", field("Description (facultatif)", "", placeholder="Format, marque, remarque…"), photo),
        button("primaire", "Enregistrer le produit", "check", href="ProduitDetail.dc.html"), gap=24, pb=32)
    save("ProduitFormulaire.dc.html", phone("Nouveau produit", 1620, inner))

    dlg = dialog("trash", "err", "Supprimer « Savon de ménage » ?",
                 "Le produit disparaît de la caisse et de la liste. Les ventes passées le conservent dans leur historique. Cette action ne peut pas être annulée depuis l’application.",
                 button("texte", "Annuler", full=False, href="Produits.dc.html", extra=f"color: {C['t1']};") + button("danger", "Supprimer", full=False, size="M", href="Produits.dc.html"), 250)
    base = appbar_title("Produits", "attente") + body(search(), group([product_row(P[3]), product_row(P[0]), product_row(P[1])]), gap=16)
    save("ProduitSuppression.dc.html", phone("Suppression d’un produit", 844, base, "Produits", scrim() + dlg))


# ================================================================ VENTES
def sale_row(no, time, n, total, status, stage=3, href="VenteDetail.dc.html"):
    p = {"paye": pill("ok", "Payée"), "impaye": pill("warn", "Impayée")}[status]
    t = track(stage) if stage < 3 else muted(f"{n} articles · {time}", 13)
    return (f'<a href="{href}" class="row" style="gap: 12px; padding: 14px 16px">{tile("receipt", None, 40, 12)}'
            f'<div class="col" style="flex: 1; gap: 4px; min-width: 0">{strong(f"Vente n° {no}")}{t}</div>'
            f'<div class="col" style="gap: 6px; align-items: flex-end">{amount(total, 16, unit=11)}{p}</div></a>')


def gen_sales():
    inner = appbar_title("Ventes", "attente") + body(
        segmented(["Aujourd’hui", "7 jours", "Mois", "Période"], 0),
        scroller(chip("Toutes", True, 23), chip("Payées", False, 21), chip("Impayées", False, 2), chip("En attente d’envoi", False, 3)),
        f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px">'
        + "".join(card(muted(a, 12) + f'<span class="amt" style="font-size: 18px; color: {c}">{b}</span>', gap=4, pad=12) for a, b, c in
                  [("Encaissé", "164 000", C["t1"]), ("Impayé", "23 500", C["warn"]), ("Ventes", "23", C["t1"])]) + '</div>',
        col(muted("Aujourd’hui", 13), group([sale_row("0143", "10:48", 3, "9 900", "paye", 1, "VenteEnregistree.dc.html"),
                                             sale_row("0142", "10:42", 2, "14 000", "impaye", 2),
                                             sale_row("0141", "10:31", 5, "21 300", "paye", 2),
                                             sale_row("0140", "09:55", 1, "4 500", "paye"),
                                             sale_row("0139", "09:12", 4, "9 500", "impaye")]), gap=8),
        col(muted("Hier", 13), group([sale_row("0138", "19:40", 2, "2 300", "paye"), sale_row("0137", "18:02", 6, "31 450", "paye")]), gap=8), gap=16)
    save("Ventes.dc.html", phone("Ventes", 1300, inner, "Ventes"))

    items = group([row(f'<span class="amt" style="width: 28px; font-size: 15px; color: {C["t2"]}">{q}×</span>', col(strong(n, 15), muted(f"{f(v)} FCFA l’unité", 12), extra="flex: 1"),
                       amount(f(q * v), 15, unit=11), extra="padding: 12px 16px") for q, n, v in [(2, "Riz parfumé 5 kg", 4500), (2, "Spaghetti 500 g", 650), (1, "Huile de palme 1 L", 1800), (2, "Eau minérale 1,5 L", 400)]])
    inner = appbar_back("Vente n° 0142", "Ventes.dc.html", icon_button("more-vertical", "Plus d’actions"), "Aujourd’hui, 10:42") + body(
        card(row(muted("Total", 14), pill("warn", "Impayée"), extra="justify-content: space-between") + amount("14 000", 40)
             + row(muted("Mode prévu :", 13), strong("Orange Money", 14), gap=6) + f'<div style="height: 1px; background: {C["line"]}"></div>' + track(2, True)
             + muted("En attente d’envoi. Le serveur la confirmera au retour du réseau.", 13), gap=12, pad=20),
        col(h2("Articles (7)"), items, gap=8),
        card(kv("Sous-total", "14 000 FCFA") + kv("Enregistrée par", "Aya, caissière") + kv("Appareil", "Téléphone du comptoir"), gap=6),
        col(button("primaire", "Marquer comme payée", "check"),
            button("secondaire", "Envoyer le ticket", "receipt", state="disabled"),
            f'<div class="row" style="justify-content: center; gap: 6px">{pill("neutre", "Bientôt", False)}{muted("Ticket et impression arrivent après le lancement.", 12)}</div>', gap=10),
        col(button("danger", "Annuler la vente", "x", href="VenteAnnulation.dc.html"),
            muted("Réservé au propriétaire et au gérant. Le stock des articles est restauré.", 12), gap=8, extra="align-items: center; text-align: center"), gap=20, pb=32)
    save("VenteDetail.dc.html", phone("Détail d’une vente", 1340, inner))

    # ---- annulation : feuille de confirmation par-dessus le détail
    ret = [(2, "Riz parfumé 5 kg", "Alimentation", 24), (2, "Spaghetti 500 g", "Alimentation", 44), (1, "Huile de palme 1 L", "Épicerie", 2), (2, "Eau minérale 1,5 L", "Boissons", 96)]
    back = group([row(thumb(c, 36), col(strong(n, 14), muted(f"Stock : {s_} → {s_ + q}", 12), extra="flex: 1; min-width: 0"),
                      f'<span class="amt" style="font-size: 16px; color: {C["ok"]}">+{q}</span>', gap=12, extra="padding: 10px 14px") for q, n, c, s_ in ret])
    sh = sheet(row(tile("alert-triangle", "err", 44, 14), col(f'<h2 style="{DISPLAY} font-size: 20px; font-weight: 700; line-height: 26px">Annuler la vente n° 0142 ?</h2>',
                                                          row(amount("14\u202f000", 15, unit=11), pill("warn", "Impayée"), gap=8), gap=4), gap=12, extra="align-items: flex-start")
               + col(muted("Ces articles reviennent en stock", 13, C["t1"]), back, gap=8)
               + field("Motif (facultatif)", "", placeholder="Ex. erreur de saisie, article rendu", fid="motif")
               + banner("info", "La vente reste dans l’historique", "Elle est marquée Annulée et ne compte plus dans le chiffre d’affaires ni dans les impayés. L’annulation est définitive.")
               + col(button("danger", "Annuler la vente", "x", href="VenteAnnulee.dc.html"), button("contour", "Garder la vente", href="VenteDetail.dc.html"), gap=10), top=150)
    save("VenteAnnulation.dc.html", phone("Annulation d’une vente", 1340, inner, None, scrim() + sh))

    # ---- résultat : vente annulée
    items_x = group([row(f'<span class="amt" style="width: 28px; font-size: 15px; color: {C["t2"]}">{q}×</span>', col(strong(n, 15), muted("Remis en stock", 12, C["ok"]), extra="flex: 1"),
                         f'<span class="amt" style="font-size: 15px; color: {C["t2"]}; text-decoration: line-through">{f(q * v)}</span>', extra="padding: 12px 16px")
                     for q, n, v in [(2, "Riz parfumé 5 kg", 4500), (2, "Spaghetti 500 g", 650), (1, "Huile de palme 1 L", 1800), (2, "Eau minérale 1,5 L", 400)]])
    inner2 = appbar_back("Vente n° 0142", "Ventes.dc.html", "", "Aujourd’hui, 10:42") + body(
        card(row(muted("Total", 14), pill("neutre", "Annulée"), extra="justify-content: space-between")
             + row(f'<span class="amt" style="font-size: 40px; line-height: 46px; color: {C["t2"]}; text-decoration: line-through">14\u202f000</span>', muted("FCFA", 16), gap=6, extra="align-items: baseline")
             + kv("Annulée par", "Awa, propriétaire") + kv("Le", "Aujourd’hui, 11:05") + kv("Motif", "Erreur de saisie")
             + f'<div style="height: 1px; background: {C["line"]}"></div>' + track(2, True)
             + muted("L’annulation et le retour en stock partiront au serveur avec la vente.", 13), gap=12, pad=20),
        col(h2("Articles remis en stock (7)"), items_x, gap=8),
        banner("ok", "Stock restauré", "Les quantités des 4 produits ont été mises à jour sur ce téléphone."),
        button("secondaire", "Retour aux ventes", "arrow-left", href="Ventes.dc.html"), gap=20, pb=32)
    save("VenteAnnulee.dc.html", phone("Vente annulée", 1100, inner2, None, snackbar("Vente n° 0142 annulée", None, 24)))


# ================================================================ SYNCHRO
def gen_sync():
    def counts(a, b, c):
        cell = lambda n, l, col_: col(f'<span class="amt" style="font-size: 24px; color: {col_}">{n}</span>', muted(l, 12), gap=0, extra="align-items: center; width: 76px; text-align: center")
        return row(cell(a, "uniquement ici", C["info"]), '<div style="flex: 1"></div>', cell(b, "à envoyer", C["warn"]), '<div style="flex: 1"></div>', cell(c, "confirmées", C["ok"]), gap=0)
    op = lambda i, t, d, right: row(tile(i, None, 36, 10), col(strong(t, 14), muted(d, 12), extra="flex: 1; min-width: 0"), right, extra="padding: 12px 16px")
    legend = card(h2("Où sont vos données ?")
                  + col(row(track(1), gap=0), muted("Enregistrée sur ce téléphone, pas encore préparée pour l’envoi.", 13), gap=4)
                  + col(track(2), muted("Dans la file d’envoi. Elle part automatiquement dès que le réseau revient.", 13), gap=4)
                  + col(track(3), muted("Reçue et validée par le serveur. Visible sur tous les appareils.", 13), gap=4), gap=14)
    inner = appbar_back("Synchronisation", "Plus.dc.html") + body(
        card(row(tile("cloud-check", "ok", 44, 14), col(strong("En ligne", 16), muted("Dernier envoi réussi il y a 4 min, à 10:44", 13)), gap=12)
             + f'<div style="height: 1px; background: {C["line"]}"></div>' + track(2, True) + counts(0, 3, "1 284")
             + button("primaire", "Synchroniser maintenant", "refresh"), gap=16, pad=20),
        col(h2("Conflit à résoudre", pill("err", "1")), group([op("merge", "Prix de vente du Riz parfumé 5 kg", "Modifié ici et sur un autre appareil", button("secondaire", "Résoudre", size="M", full=False, href="Conflit.dc.html"))]), gap=8),
        col(h2("Échec d’envoi", pill("err", "1")), group([op("alert-circle", "Vente n° 0139", "Refusée : un produit a été supprimé entre-temps. La vente est conservée ici.", button("contour", "Réessayer", size="M", full=False))]), gap=8),
        col(h2("En attente d’envoi", pill("warn", "3")), group([op("receipt", "Vente n° 0143", "Aujourd’hui, 10:48 · 9 900 FCFA", ic("pause", 18, C["t2"])),
                                                              op("arrow-up-down", "Ajustement : Riz parfumé 5 kg", "Aujourd’hui, 10:40 · −2", ic("pause", 18, C["t2"])),
                                                              op("receipt", "Vente n° 0142", "Aujourd’hui, 10:42 · 14 000 FCFA", ic("pause", 18, C["t2"]))]), gap=8),
        legend, gap=24, pb=32)
    save("Synchronisation.dc.html", phone("Synchronisation", 1500, inner))

    inner = appbar_back("Synchronisation", "Plus.dc.html") + body(
        card(row(tile("cloud-off", "neutre", 44, 14), col(strong("Hors ligne depuis 10:12", 16), muted("Vous pouvez continuer à vendre normalement.", 13)), gap=12)
             + f'<div style="height: 1px; background: {C["line"]}"></div>' + track(2, True) + counts(0, 7, "1 284")
             + button("primaire", "Réessayer la connexion", "refresh", state="loading"), gap=16, pad=20),
        banner("info", "Rien n’est perdu", "Les 7 opérations restent sur ce téléphone et partent seules, dans l’ordre, au retour du réseau. Ne désinstallez pas l’application d’ici là."),
        legend, gap=20, pb=32)
    save("SynchronisationHorsLigne.dc.html", phone("Synchronisation, hors ligne", 1000, inner))

    def version(ttl, who, val, chosen, diff_old=None):
        bd = f"2px solid {C['em_txt']}" if chosen else f"1px solid {C['line2']}"
        dot = (f'<span class="row" style="width: 22px; height: 22px; justify-content: center; border-radius: 11px; border: 2px solid {C["em_txt"] if chosen else C["t2"]}">'
               + (f'<span style="width: 12px; height: 12px; border-radius: 6px; background: {C["em_txt"]}"></span>' if chosen else "") + '</span>')
        return (f'<label class="col" style="gap: 10px; padding: 16px; border-radius: 16px; background: {C["em_bg"] if chosen else C["card"]}; border: {bd}">'
                + row(dot, strong(ttl, 15), gap=12) + muted(who, 13)
                + row(muted("Prix de vente", 13), amount(val, 22), extra="justify-content: space-between") + '</label>')
    inner = appbar_back("Conflit à résoudre", "Synchronisation.dc.html") + body(
        row(thumb("Alimentation", 56), col(title("Riz parfumé 5 kg", 20), muted("Le même champ a été modifié à deux endroits avant l’envoi.", 13), gap=4), gap=14),
        card(row(muted("Champ modifié", 13), strong("Prix de vente", 14), extra="justify-content: space-between")
             + row(muted("Avant les deux modifications", 13), amount("4 400", 15, C["t2"], 11), extra="justify-content: space-between"), gap=8, bg=C["surf"]),
        version("Garder la version du serveur", "Modifiée par Koné sur la tablette, aujourd’hui à 09:58", "4 700", False),
        version("Garder la version de ce téléphone", "Modifiée par vous, aujourd’hui à 10:05", "4 500", True),
        banner("warn", "Conséquence de ce choix", "Le prix 4 500 FCFA remplacera 4 700 FCFA sur tous les appareils. Les ventes déjà faites gardent le prix auquel elles ont été conclues."),
        col(button("primaire", "Appliquer : garder ce téléphone", href="Synchronisation.dc.html"), button("texte", "Décider plus tard", href="Synchronisation.dc.html"),
            muted("Tant que le conflit n’est pas résolu, la modification reste sur ce téléphone et n’est pas envoyée.", 12), gap=8), gap=20, pb=32)
    save("Conflit.dc.html", phone("Conflit de synchronisation", 1140, inner))


# ================================================================ PLUS
def gen_settings():
    g = lambda t, rows: col(muted(t, 13), group(rows), gap=8)
    prof = (f'<a href="#" class="row" style="gap: 14px; padding: 16px; border-radius: 16px; background: {C["card"]}">'
            f'<span class="row" style="width: 52px; height: 52px; justify-content: center; border-radius: 26px; background: {C["em_bg"]}; {DISPLAY} font-size: 18px; font-weight: 800; color: {C["em_txt"]}">AK</span>'
            f'{col(strong("Awa Koné", 16), muted("Propriétaire · Boutique Cocody", 13), extra="flex: 1")}{ic("chevron-right", 20, C["t2"])}</a>')
    plan = card(row(col(muted("Votre offre", 12), strong("Lancement gratuit", 16), gap=2), pill("ok", "Active"), extra="justify-content: space-between")
                + muted("1 boutique, 2 utilisateurs, ventes et stock illimités.", 13) + link("Voir les offres", "Abonnement.dc.html"), gap=6, bg=C["em_bg"])
    inner = appbar_title("Plus") + body(prof, plan,
        g("Compte", [menu_row("user", "Profil"), menu_row("credit-card", "Abonnement", "Lancement gratuit", href="Abonnement.dc.html"), menu_row("settings", "Paramètres")]),
        g("Gestion", [menu_row("store", "Boutiques", "Plusieurs boutiques avec l’offre Pro", locked=True), menu_row("users", "Équipe", "2 membres sur 2"),
                      menu_row("tag", "Catégories", "4 catégories"), menu_row("clipboard-check", "Inventaire", "Compter le stock et corriger les écarts"),
                      menu_row("truck", "Fournisseurs", end=pill("neutre", "Bientôt", False))]),
        g("Analyse", [menu_row("file-text", "Rapports"), menu_row("bar-chart", "Statistiques"), menu_row("trophy", "Produits les plus vendus", href="MeilleuresVentes.dc.html")]),
        g("Application", [menu_row("refresh", "Synchronisation", "Dernier envoi il y a 4 min", end=pill("warn", "3 en attente"), href="Synchronisation.dc.html"),
                          menu_row("help", "Assistance"), menu_row("shield-check", "Confidentialité"), menu_row("info", "À propos", "Version 1.0.0")]),
        group([menu_row("log-out", "Se déconnecter", end="", danger=True, href="Connexion.dc.html")]),
        muted("Se déconnecter n’efface pas les opérations en attente : elles partent à la prochaine connexion.", 12), gap=20)
    save("Plus.dc.html", phone("Plus", 1720, inner, "Plus"))

    kpi = lambda l, v, s: card(muted(l, 12) + f'<span class="amt" style="font-size: 20px">{v}</span>' + muted(s, 12), gap=4, pad=14)
    inner = appbar_back("Produits les plus vendus", "Plus.dc.html") + body(
        segmented(["Mois", "Année"], 0),
        row(icon_button("chevron-left", "Mois précédent", True), f'<span style="flex: 1; text-align: center; {DISPLAY} font-size: 18px; font-weight: 700">Décembre 2026</span>',
            icon_button("chevron-right", "Mois suivant", True)),
        f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px">' + kpi("Unités vendues", "1 284", "+8 % vs nov.") + kpi("CA, FCFA", "2,49 M", "+11 % vs nov.") + kpi("Produits vendus", "96", "sur 148") + '</div>',
        col(h2("Classement", muted("par chiffre d’affaires", 12)), group([top_row(i, t, 312, True) for i, t in enumerate(sorted(TOP, key=lambda x: -x[3]))]), gap=8),
        muted("Variation comparée au même produit le mois précédent. Ventes non envoyées incluses.", 12), gap=20, pb=32)
    save("MeilleuresVentes.dc.html", phone("Produits les plus vendus", 1540, inner))

    feat = lambda t, on=True: row(ic("check" if on else "lock", 16, C["ok"] if on else C["t2"], 2.2), muted(t, 14, C["t1"] if on else C["t2"]), gap=10)
    pl = lambda name, price, items, cur=False, soon=False: card(
        row(col(strong(name, 17), muted(price, 13), gap=2), pill("ok", "Votre offre") if cur else pill("neutre", "Bientôt", False), extra="justify-content: space-between")
        + col(*[feat(t, on) for t, on in items], gap=8) + ("" if cur else button("contour", "Être prévenu", "mail", size="M")), gap=14, pad=20,
        extra=f"border: {'2px solid ' + C['em_txt'] if cur else '1px solid ' + C['line2']}")
    inner = appbar_back("Abonnement", "Plus.dc.html") + body(
        muted("GestStock est gratuit pendant le lancement. Les offres payantes arriveront plus tard ; rien ne sera facturé sans votre accord.", 14),
        pl("Lancement", "Gratuit", [("1 boutique", True), ("2 utilisateurs", True), ("Ventes, stock et synchronisation", True), ("Plusieurs boutiques", False)], cur=True),
        pl("Essentiel", "[PRIX À DÉFINIR] par mois", [("1 boutique", True), ("5 utilisateurs", True), ("Rapports détaillés", True)]),
        pl("Pro", "[PRIX À DÉFINIR] par mois", [("Plusieurs boutiques", True), ("Équipe étendue", True), ("Exports", True)]), gap=16, pb=32)
    save("Abonnement.dc.html", phone("Abonnement", 1180, inner))


# ================================================================ FONDATIONS
def wide(t, w, h, inner):
    save(t[0], page(t[1], w, h, f'<main class="m col" style="width: {w}px; height: {h}px; padding: 64px; gap: 48px; background: {C["bg"]}">{inner}</main>'))


def section(t, sub, inner):
    return col(f'<h2 style="{DISPLAY} font-size: 28px; font-weight: 800; letter-spacing: -0.02em">{t}</h2>', muted(sub, 15), f'<div style="margin-top: 16px">{inner}</div>', gap=6)


def gen_foundations():
    def sw(name, key_or_hex, role):
        h = C.get(key_or_hex, key_or_hex)
        ratio = cr(h, C["bg"])
        txt = "#FFFFFF" if lum(h) < 0.18 else C["bg"]
        return (f'<div class="col" style="gap: 10px"><div class="col" style="height: 96px; padding: 12px; justify-content: flex-end; border-radius: 14px; background: {h}; border: 1px solid {C["line2"]}">'
                f'<span style="font-size: 12px; font-weight: 700; color: {txt}">{h}</span></div>{strong(name, 14)}{muted(role, 12)}{muted(f"{ratio:.1f}:1 sur fond".replace(".", ","), 12, C["t1"])}</div>')
    grid = lambda items, n: f'<div style="display: grid; grid-template-columns: repeat({n}, minmax(0, 1fr)); gap: 20px">{"".join(items)}</div>'
    pal = col(
        grid([sw("Fond", "bg", "Arrière-plan général"), sw("Carte", "card", "Cartes, listes, barres"), sw("Surface", "surf", "Champs, pastilles, survol"),
              sw("Émeraude", "em", "Bouton principal, sélection"), sw("Émeraude pressé", "em_press", "État pressé"), sw("Émeraude fond", "em_bg", "Élément actif"),
              sw("Émeraude texte", "em_txt", "Texte et icônes actifs (dérivé)")], 7),
        grid([sw("Texte", "t1", "Titres, valeurs"), sw("Texte secondaire", "t2", "Libellés, aides"), sw("Désactivé", "t3", "Uniquement inactif"),
              sw("Succès", "ok", "Payé, confirmé"), sw("Avertissement", "warn", "Stock bas, en attente"), sw("Erreur", "err", "Rupture, échec"), sw("Info", "info", "Local, information")], 7), gap=28)
    ratio = (f'<div class="row" style="height: 56px; border-radius: 14px; overflow: hidden">'
             f'<div class="row" style="flex: 70; height: 100%; padding: 0 16px; background: {C["bg"]}; border: 1px solid {C["line2"]}; font-weight: 600">70 % bleu nuit</div>'
             f'<div class="row" style="flex: 20; height: 100%; padding: 0 16px; background: {C["surf"]}; font-weight: 600">20 % surfaces</div>'
             f'<div class="row" style="flex: 10; height: 100%; padding: 0 12px; background: {C["em"]}; color: #FFFFFF; font-weight: 600">10 %</div></div>')
    notes = col(*[row(ic(i, 18, c, 2), muted(t, 14, C["t1"]), gap=10) for i, c, t in [
        ("check", C["ok"], f"Blanc sur émeraude #087F78 : {cr('#FFFFFF', C['em']):.2f}:1, conforme AA pour les boutons.".replace(".", ",", 1)),
        ("x", C["err"], f"Émeraude #087F78 en texte sur le fond : {cr(C['em'], C['bg']):.2f}:1, insuffisant. Réservé aux fonds et aux barres.".replace(".", ",", 1)),
        ("check", C["ok"], f"Émeraude texte #35BDB0 dérivé : {cr(C['em_txt'], C['bg']):.2f}:1 sur le fond, {cr(C['em_txt'], C['surf']):.2f}:1 sur une surface.".replace(".", ",")),
        ("alert-triangle", C["warn"], f"Désactivé #66758D : {cr(C['t3'], C['bg']):.2f}:1. Jamais pour une information à lire, seulement pour un élément inactif.".replace(".", ",", 1))]], gap=10)
    spec = lambda font, size, wt, label, sample: row(f'<span style="width: 220px; flex-shrink: 0">{muted(label, 13)}</span>',
                                                     f'<span style="font-family: {font}; font-size: {size}px; font-weight: {wt}; line-height: 1.25; letter-spacing: {"-0.02em" if font.startswith("Manrope") else "0"}">{sample}</span>', gap=24)
    typo = col(spec("Manrope", 40, 800, "Montant principal · Manrope 40 / 800", "187 500 FCFA"),
               spec("Manrope", 28, 800, "Titre d’écran · Manrope 28 / 800", "Meilleures ventes"),
               spec("Manrope", 20, 700, "Titre de barre · Manrope 20 / 700", "Détail du produit"),
               spec("Manrope", 18, 700, "Titre de section · Manrope 18 / 700", "Ventes de la semaine"),
               spec("Inter", 16, 500, "Saisie · Inter 16 / 500", "Riz parfumé 5 kg"),
               spec("Inter", 15, 600, "Libellé, bouton · Inter 15 / 600", "Marquer comme payé"),
               spec("Inter", 13, 500, "Aide, secondaire · Inter 13 / 500", "Dernier envoi il y a 4 min"),
               spec("Inter", 12, 600, "Pastille, onglet · Inter 12 / 600", "Stock bas"), gap=18)
    box = lambda n, l: col(f'<div style="width: {n}px; height: {n}px; border-radius: 4px; background: {C["em"]}"></div>', muted(l, 12), gap=8, extra="align-items: flex-start")
    rad = lambda r, l: col(f'<div style="width: 96px; height: 72px; border-radius: {r}px; background: {C["surf"]}; border: 1px solid {C["line2"]}"></div>', muted(l, 12), gap=8)
    space = row(box(8, "8 · interne"), box(12, "12 · composant"), box(16, "16 · padding carte"), box(20, "20 · marges"), box(24, "24 · sections"), box(48, "48–52 · boutons et champs"), gap=40, extra="align-items: flex-end")
    radii = row(rad(10, "10 · pastille"), rad(12, "12 · champ, chip"), rad(16, "16 · carte"), rad(26, "26 · bouton, recherche"), rad(28, "28 · feuille, dialogue"), gap=32)
    head = col(row(f'<img src="{LOGO}" alt="" style="width: 56px; height: 56px; border-radius: 16px">',
                   f'<h1 style="{DISPLAY} font-size: 48px; font-weight: 800; letter-spacing: -0.03em">Fondations</h1>', gap=16),
               f'<p style="max-width: 760px; font-size: 17px; line-height: 26px; color: {C["t2"]}">Premium Business Dark : le bleu nuit domine, les cartes et surfaces structurent, l’émeraude ne sert qu’à l’action principale et à la sélection. Manrope porte les titres et les montants, Inter tout le reste.</p>', gap=16)
    wide(("Fondations.dc.html", "Fondations"), 1440, 2150, head + section("Couleurs", "Treize valeurs du brief, plus une teinte émeraude dérivée pour le texte.", col(pal, ratio, notes, gap=28))
         + section("Typographie", "Échelle fixe en px, chiffres tabulaires pour tous les montants.", typo)
         + section("Espacement et arrondis", "Grille de 4 px. Cibles tactiles de 44 px minimum, 48 dp visés sur Android.", col(space, radii, gap=40)))


# ================================================================ COMPOSANTS
def lab(t, inner, w=None):
    ww = f"width: {w}px;" if w else ""
    return col(muted(t, 12), inner, gap=8, extra=ww)


def gen_components():
    st = ["Par défaut", "Survol", "Focus", "Pressé", "Désactivé", "Chargement"]
    keys = [None, "hover", "focus", "pressed", "disabled", "loading"]
    grid6 = lambda cells: f'<div style="display: grid; grid-template-columns: 140px repeat(6, minmax(0, 1fr)); gap: 16px; align-items: center">{"".join(cells)}</div>'
    cells = ["<span></span>"] + [muted(s, 12) for s in st]
    for kind, l in [("primaire", "Primaire"), ("secondaire", "Secondaire"), ("contour", "Contour"), ("texte", "Texte"), ("danger", "Danger")]:
        cells += [strong(l, 14)] + [button(kind, "Encaisser" if kind != "danger" else "Supprimer", None, "M", True, k) for k in keys]
    btns = grid6(cells)
    sel = row(lab("Chips", row(chip("Tout", True, 148), chip("Boissons", False, 31), chip("Catégorie", False, None, "filter"), gap=8)),
              lab("Sélecteur segmenté", f'<div style="width: 360px">{segmented(["Aujourd’hui", "7 jours", "Mois", "Période"], 1)}</div>'),
              lab("Quantité", row(stepper(2), stepper(1, True), gap=16)),
              lab("Boutons icône", row(icon_button("scan", "Scanner", True), icon_button("edit", "Modifier"), add_btn(), gap=8)), gap=40, extra="flex-wrap: wrap; align-items: flex-start")
    ctl = row(lab("Radio", col(radio("Garder ce téléphone", "4 500 FCFA", True), radio("Garder le serveur", "4 700 FCFA"), gap=0), 260),
              lab("Case à cocher", col(checkbox("Conditions acceptées", True), checkbox("Recevoir les nouveautés"), gap=0), 260),
              lab("Interrupteur", col(switch("Alerte de stock bas", True), switch("Son à chaque vente"), gap=0), 300), gap=48, extra="align-items: flex-start")
    wide(("ComposantsActions.dc.html", "Composants, actions"), 1440, 1080,
         section("Boutons", "Hauteur 52 (L) ou 44 (M). Un seul bouton primaire par écran.", btns)
         + section("Sélection", "La sélection ajoute toujours une coche : jamais la couleur seule.", col(sel, ctl, gap=36)))

    fstates = [("Par défaut", field("Nom du produit", "", placeholder="Ex. Riz parfumé 5 kg", fid="a1")),
               ("Focus", field("Nom du produit", "Riz parf", state="focus", fid="a2")),
               ("Rempli", field("Nom du produit", "Riz parfumé 5 kg", state="filled", fid="a3")),
               ("Erreur", field("Prix de vente", "", state="error", helper="Indiquez un prix de vente.", fid="a4")),
               ("Désactivé", field("Référence (SKU)", "RIZ-005", state="disabled", fid="a5")),
               ("Avec icône et action", field("Code-barres", "6 191 234 500 125", "scan", ic("x", 18, C["t2"]), state="filled", fid="a6"))]
    fg = f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 28px 32px">{"".join(lab(a, b) for a, b in fstates)}</div>'
    srch = row(lab("Recherche avec scan", f'<div style="width: 390px">{search()}</div>'), lab("Code à 6 chiffres", f'<div class="row" style="gap: 8px">'
               + "".join(f'<span class="row amt" style="width: 48px; height: 56px; justify-content: center; border-radius: 12px; font-size: 22px; background: {C["card"]}; border: {"2px solid " + C["em_txt"] if i == 3 else "1px solid " + C["line2"]}">{d}</span>' for i, d in enumerate("482   ")) + '</div>'), gap=48)
    wide(("ComposantsSaisie.dc.html", "Composants, saisie"), 1440, 820,
         section("Champs", "52 px de haut, libellé toujours visible au-dessus. Clavier numérique pour prix, quantités et codes.", col(fg, srch, gap=36)))

    pills = row(*[pill(t, l) for t, l in [("ok", "Payée"), ("warn", "Impayée"), ("err", "Rupture"), ("info", "Local"), ("neutre", "Archivé")]], pill("neutre", "Bientôt", False), pill("ok", "+12 %", False), gap=8)
    syncs = row(*[sync(k) for k in SYNC], gap=8, extra="flex-wrap: wrap")
    tracks = row(*[lab(l, track(s)) for s, l in [(1, "Local"), (2, "En attente"), (3, "Confirmé")]], gap=40)
    big = f'<div style="width: 340px">{track(2, True)}</div>'
    cardsrow = row(f'<div style="width: 180px">{stat("Ventes", "23", "receipt", None, "dont 3 en attente")}</div>',
                   f'<div style="width: 180px">{stat("Ruptures", "3", "alert-triangle", "err", "à réapprovisionner")}</div>',
                   f'<div style="width: 390px">{group([pos_row(P[0]), pos_row(P[4], 2), pos_row(P[3])])}</div>',
                   f'<div style="width: 390px">{group([product_row(P[0], pending=True), product_row(P[1])])}</div>', gap=24, extra="align-items: flex-start")
    chart = row(f'<div style="width: 420px">{card(h2("Ventes de la semaine") + bars([142, 96, 168, 121, 205, 233, 188], ["L", "M", "M", "J", "V", "S", "D"], 6, 100), gap=12)}</div>',
                f'<div style="width: 390px">{group([top_row(0, TOP[0], 312, True), top_row(1, TOP[1], 312, True)])}</div>',
                f'<div style="width: 390px">{skeleton_rows(3)}</div>', gap=24, extra="align-items: flex-start")
    wide(("ComposantsDonnees.dc.html", "Composants, données"), 1440, 1500,
         section("Statuts", "Chaque statut a une couleur, une icône ou un point, et un mot.", col(lab("Badges", pills), lab("Indicateur de synchronisation", syncs), lab("Piste de synchronisation (signature)", row(tracks, big, gap=64)), gap=24))
         + section("Cartes et lignes", "Carte stat, ligne caisse (défaut, sélectionnée, rupture), ligne produit avec opération en attente.", cardsrow)
         + section("Graphiques et chargement", "Barres verticales pour le temps, horizontales pour un classement. Squelettes, jamais de spinner au milieu du contenu.", chart))

    ban = col(banner("ok", "Vente enregistrée", "Elle partira au serveur au retour du réseau."), banner("warn", "2 ventes impayées", "23 500 FCFA à encaisser."),
              banner("err", "Échec d’envoi", "La vente n° 0139 est conservée ici.", action=link("Réessayer")), banner("info", "Mode hors ligne", "Vous pouvez continuer à vendre."), gap=12)
    snack = f'<div style="position: relative; width: 390px; height: 64px">{snackbar("Produit ajouté au panier", "Annuler", 8)}</div>'
    phone_box = lambda inner, h=420: f'<div style="position: relative; width: 390px; height: {h}px; border-radius: 28px; overflow: hidden; background: {C["bg"]}">{inner}</div>'
    dlg = phone_box(scrim() + dialog("trash", "err", "Supprimer ce produit ?", "Les ventes passées le conservent.", button("texte", "Annuler", full=False, extra=f"color: {C['t1']};") + button("danger", "Supprimer", full=False, size="M"), 70))
    sh = phone_box(scrim() + sheet(h2("Trier les produits") + col(radio("Nom, de A à Z", on=True), radio("Stock, du plus bas"), radio("Prix de vente"), gap=0) + button("primaire", "Appliquer")))
    navs = col(*[f'<div style="position: relative; width: 390px; height: 80px; border-radius: 16px; overflow: hidden">{navbar(a)}</div>' for a in ["Accueil", "Vente", "Plus"]], gap=12)
    bars_ = col(f'<div style="width: 390px; background: {C["bg"]}; border-radius: 16px">{appbar_main()}</div>',
                f'<div style="width: 390px; background: {C["bg"]}; border-radius: 16px">{appbar_back("Détail du produit", actions=icon_button("edit", "Modifier"), sub="Riz parfumé 5 kg")}</div>', gap=12)
    emp = f'<div style="width: 390px; border-radius: 16px; background: {C["card"]}">{empty("receipt", "Aucune vente impayée", "Les ventes marquées impayées apparaissent ici jusqu’à leur encaissement.", button("contour", "Voir toutes les ventes"))}</div>'
    wide(("ComposantsRetours.dc.html", "Composants, retours et navigation"), 1440, 1440,
         section("Retours", "Alertes en ligne, snackbar pour une action réversible, dialogue pour une décision destructive, feuille pour un choix.",
                 row(col(ban, lab("Snackbar", snack), gap=24, extra="width: 390px"), lab("Dialogue", dlg), lab("Feuille", sh), gap=32, extra="align-items: flex-start"))
         + section("Navigation et états vides", "Barre de navigation à 5 entrées, émeraude seulement sur l’entrée active.",
                   row(lab("Barre de navigation", navs), lab("Barres d’application", bars_), lab("État vide", emp), gap=32, extra="align-items: flex-start")))


# ================================================================ PARCOURS
def gen_prototypes():
    flows = [("Vendre et encaisser", "Accueil, Vente, Panier, Vente enregistrée.", "Accueil.dc.html"),
             ("Vendre hors stock", "Vente, alerte de stock insuffisant.", "VenteStockInsuffisant.dc.html"),
             ("Retrouver son mot de passe", "Connexion, code par SMS ou e-mail, nouveau mot de passe.", "Connexion.dc.html"),
             ("Ajouter un produit", "Produits, formulaire, détail.", "Produits.dc.html"),
             ("Résoudre un conflit", "Plus, Synchronisation, Conflit.", "Synchronisation.dc.html"),
             ("Découvrir l’application", "Bienvenue, inscription, premier lancement.", "Main.dc.html")]
    cards = "".join(f'<a href="{h}" class="col" style="gap: 12px; padding: 24px; border-radius: 16px; background: {C["card"]}; border: 1px solid {C["line2"]}">'
                    f'{row(tile("cart" if i == 0 else "chevron-right", "brand", 40, 12), f"<span style=\"{DISPLAY} font-size: 20px; font-weight: 700\">{t}</span>")}{muted(d, 14)}'
                    f'<span class="row" style="gap: 6px; font-size: 14px; font-weight: 600; color: {C["em_txt"]}">Commencer ce parcours{ic("chevron-right", 16, C["em_txt"], 2)}</span></a>' for i, (t, d, h) in enumerate(flows))
    wide(("Parcours.dc.html", "Parcours"), 1440, 760,
         col(f'<h1 style="{DISPLAY} font-size: 48px; font-weight: 800; letter-spacing: -0.03em">Parcours utilisateur</h1>',
             f'<p style="max-width: 760px; font-size: 17px; line-height: 26px; color: {C["t2"]}">Lancez un parcours en mode Prototype : chaque bouton et chaque entrée de navigation mène à l’écran suivant.</p>', gap=12)
         + f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 24px">{cards}</div>')


for g in (gen_auth, gen_dashboard, gen_pos, gen_inventory, gen_sales, gen_sync, gen_settings, gen_foundations, gen_components, gen_prototypes):
    g()
print(len(FILES), "fichiers")
for k, v in FILES.items():
    print(f"{len(v):>7}  {k}")
