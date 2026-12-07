import json, datetime
from ds import *

def L(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    c=[x/12.92 if x<=0.03928 else ((x+0.055)/1.055)**2.4 for x in c]
    return 0.2126*c[0]+0.7152*c[1]+0.0722*c[2]
def cr(a,b):
    a,b=L(a),L(b); return f"{(max(a,b)+0.05)/(min(a,b)+0.05):.1f}".replace('.',',')

def swatch(name, hexv, role, on=None):
    contrast = f'<span style="font-size: 12px; font-weight: 600; color: {C["t2"]}">{cr(hexv, on)}:1 sur surface</span>' if on else ""
    return (f'<div class="col" style="gap: 10px; width: 200px"><div style="height: 88px; border-radius: 14px; background: {hexv}; border: 1px solid {C["ligne_forte"]}"></div>'
            f'<div class="col" style="gap: 2px"><span style="font-size: 14px; font-weight: 700">{name}</span><span style="font-size: 13px; font-weight: 600; color: {C["t2"]}">{hexv}</span>'
            f'<span style="font-size: 12px; font-weight: 500; color: {C["t2"]}; line-height: 17px">{role}</span>{contrast}</div></div>')

def block(title, desc, inner):
    return (f'<section class="col" style="gap: 20px"><div class="col" style="gap: 6px"><h2 style="font-size: 22px; font-weight: 800; letter-spacing: -0.02em">{title}</h2>'
            f'<p style="font-size: 15px; font-weight: 500; color: {C["t2"]}; max-width: 720px; line-height: 22px">{desc}</p></div>{inner}</section>')

def wrap(items, gap=20):
    return f'<div class="row" style="flex-wrap: wrap; gap: {gap}px; align-items: flex-start">{"".join(items)}</div>'

S = C["surface"]
colors = block("Couleurs", "Fond bleu nuit et trois niveaux de surface : la profondeur vient de la lumière des surfaces, pas d’ombres. L’orange est réservé à l’action principale et à la donnée importante.",
  '<div class="col" style="gap: 28px">' +
  wrap([swatch("Fond creusé", C["creuse"], "Champs de saisie, zones encastrées"), swatch("Fond application", C["app"], "Arrière-plan de tous les écrans"),
        swatch("Surface", C["surface"], "Cartes, listes, barre d’onglets"), swatch("Surface surélevée", C["sureleve"], "Boutons secondaires, onglet actif, pastilles d’icônes"),
        swatch("Ligne discrète", C["ligne"], "Séparateurs dans les listes"), swatch("Ligne forte", C["ligne_forte"], "Contours des champs et boutons tertiaires")]) +
  wrap([swatch("Texte principal", C["t1"], "Titres, valeurs, libellés", S), swatch("Texte secondaire", C["t2"], "Descriptions, métadonnées", S),
        swatch("Texte tertiaire", C["t3"], "Indications, jamais sur surface surélevée", S), swatch("Orange action", C["accent"], "Action principale, total, onglet actif", S),
        swatch("Sur orange", C["sur_accent"], "Texte sur fond orange : 7,9:1. Le blanc n’atteint que 2,4:1"), swatch("Orange pressé", C["accent_presse"], "État appuyé du bouton principal")]) +
  wrap([swatch("Succès", C["succes"], "Payée, synchronisé, en stock", S), swatch("Attention", C["attention"], "Non payée, en attente, stock faible", S),
        swatch("Erreur", C["erreur"], "Rupture, échec, conflit, suppression", S), swatch("Info", C["info"], "Envoi en cours, nouveauté", S),
        swatch("Neutre", C["neutre"], "Annulée, hors ligne, bientôt", S)]) +
  f'<div class="row" style="gap: 12px; flex-wrap: wrap">{"".join(pill(t, l) for t, l in [("succes","Fond teinté succès"),("attention","Fond teinté attention"),("erreur","Fond teinté erreur"),("info","Fond teinté info"),("neutre","Fond teinté neutre"),("accent","Fond teinté orange")])}'
  f'<span style="font-size: 13px; font-weight: 500; color: {C["t2"]}">Fonds teintés pleins (14 % de la couleur sur la surface), jamais de transparence.</span></div></div>')

TYPE = [("Montant XL", 34, 40, 800, "-0,035 em", "186 500", True), ("Montant L", 26, 32, 800, "-0,03 em", "10 600", True), ("Montant M", 18, 24, 700, "-0,02 em", "4 500", True),
        ("Titre d’écran", 24, 30, 800, "-0,02 em", "Meilleures ventes", False), ("Titre de section", 17, 24, 700, "-0,01 em", "Historique des mouvements", False),
        ("Corps fort", 15, 22, 600, "0", "Riz parfumé 5 kg", False), ("Corps", 15, 22, 500, "0", "Enregistrée sur ce téléphone, envoi au retour du réseau.", False),
        ("Légende", 13, 18, 500, "0", "RIZ-4821, Alimentation", False), ("Légende forte", 13, 18, 700, "0", "Champ obligatoire", False), ("Micro", 11, 14, 600, "0", "Accueil", False)]
trows = []
for name, size, lh, w, ls, sample, is_amt in TYPE:
    s = amount(sample, size) if is_amt else f'<span style="font-size: {size}px; line-height: {lh}px; font-weight: {w}; letter-spacing: {ls.replace(",",".").replace(" ","") if ls!="0" else "0"}">{sample}</span>'
    trows.append(f'<div class="row" style="gap: 24px; padding: 14px 0; border-top: 1px solid {C["ligne"]}"><span class="col" style="width: 220px; gap: 2px"><span style="font-size: 14px; font-weight: 700">{name}</span>'
                 f'<span style="font-size: 12px; font-weight: 600; color: {C["t2"]}">{size}/{lh} px, graisse {w}</span></span><span style="flex: 1">{s}</span></div>')
typo = block("Typographie", "Une seule famille, Manrope : géométrique et chaleureuse, très lisible en petit. Les montants sont la signature visuelle : chiffres extra-gras à chasse fixe, unité FCFA en retrait.",
             f'<div class="col">{"".join(trows)}</div>')

sp = "".join(f'<div class="col" style="gap: 8px; align-items: flex-start"><div style="width: {v}px; height: 40px; border-radius: 4px; background: {C["accent"]}"></div><span style="font-size: 13px; font-weight: 700">{v}</span></div>' for v in (4,8,12,16,20,24,32,40))
spacing = block("Espacements", "Grille de 4 px. Marges d’écran 20 px, écart entre blocs 16 à 24 px, padding des cartes 16 px.", f'<div class="row" style="gap: 28px; align-items: flex-end">{sp}</div>')
rd = "".join(f'<div class="col" style="gap: 10px; width: 160px"><div style="height: 80px; border-radius: {r}px; background: {C["surface"]}; border: 1px solid {C["ligne_forte"]}"></div><span style="font-size: 14px; font-weight: 700">{n} : {r if r<999 else "∞"} px</span><span style="font-size: 12px; font-weight: 500; color: {C["t2"]}">{u}</span></div>'
             for n, r, u in [("Contrôle",12,"Boutons, champs"),("Carte",14,"Cartes, listes"),("Bloc",20,"Bloc principal d’un écran"),("Feuille",24,"Feuilles modales"),("Pilule",999,"Pastilles, puces")])
radius = block("Arrondis par niveau", "Plus l’élément est grand et important, plus il est arrondi : la hiérarchie se lit aussi dans la forme.", f'<div class="row" style="gap: 20px; flex-wrap: wrap">{rd}</div>')

pr = [("Une action principale par écran.", "Le bouton orange dit ce qui fait avancer : valider, enregistrer, se connecter."),
      ("Le montant d’abord.", "Chaque écran met en avant le chiffre que le commerçant cherche, en grand."),
      ("Le téléphone et le serveur, toujours distingués.", "Stock local et stock confirmé, ventes en attente et envoyées : jamais confondus."),
      ("Des états qui disent quoi faire.", "Une erreur explique comment corriger, un écran vide propose l’action suivante."),
      ("Grand pouce, petit écran.", "Cibles de 44 px minimum, textes de 13 px minimum, contraste AA partout.")]
prin = block("Principes", "Ce qui guide chaque décision de la v2.",
  '<div class="row" style="gap: 16px; flex-wrap: wrap">' + "".join(
    f'<div class="col" style="width: 212px; gap: 8px; padding: 18px; border-radius: 14px; background: {C["surface"]}; border: 1px solid {C["ligne"]}"><span style="font-size: 15px; font-weight: 800; line-height: 20px">{a}</span>'
    f'<span style="font-size: 13px; font-weight: 500; line-height: 18px; color: {C["t2"]}">{b}</span></div>' for a, b in pr) + '</div>')

intro = (f'<header class="row" style="gap: 24px; align-items: center"><img src="{LOGO}" alt="Logo GestStock" style="width: 88px; height: 88px; border-radius: 20px">'
         f'<div class="col" style="gap: 8px"><h1 style="font-size: 44px; font-weight: 800; letter-spacing: -0.03em; line-height: 48px">GestStock v2, système de design</h1>'
         f'<p style="font-size: 17px; font-weight: 500; color: {C["t2"]}">Premium Business Dark. Fondations : couleurs, typographie, espacements, arrondis et principes.</p></div></header>')

H = 2800
body = (f'<main class="m col" style="width: 1280px; height: {H}px; padding: 72px; gap: 64px; background: {C["app"]}">'
        f'{intro}{prin}{colors}{typo}{spacing}{radius}</main>')
open('project/Main.dc.html','w').write(page("Fondations", 1280, H, body))
print(len(body))
