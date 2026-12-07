import json, re, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "canevas")
pages = [("fondations","1 · Fondations",["Fondations"]),
 ("composants","2 · Composants",["ComposantsActions","ComposantsSaisie","ComposantsDonnees","ComposantsRetours"]),
 ("auth","3 · Authentification",["Main","Connexion","Inscription","MotDePasseOublie","CodeVerification","Reinitialisation"]),
 ("dashboard","4 · Tableau de bord",["Accueil","PeriodePersonnalisee","AccueilPremierLancement"]),
 ("caisse","5 · Point de vente",["Vente","VenteIntrouvable","VenteStockInsuffisant","Scanner","Panier","VenteEnregistree"]),
 ("stock","6 · Inventaire",["Produits","ProduitDetail","ProduitFormulaire","ProduitSuppression"]),
 ("ventes","7 · Ventes",["Ventes","VenteDetail","VenteAnnulation","VenteAnnulee"]),
 ("synchro","8 · Synchronisation",["Synchronisation","SynchronisationHorsLigne","Conflit"]),
 ("reglages","9 · Plus et réglages",["Plus","MeilleuresVentes","Abonnement"]),
 ("prototypes","10 · Prototypes",["Parcours"])]
boards, order, notes = {}, [], {}
for pid, pname, names in pages:
    x = 0
    for n in names:
        fn = n + ".dc.html"
        src = open(f"{P}/{fn}").read()
        w, h = map(int, re.search(r'"\$preview":\{"width":(\d+),"height":(\d+)', src).groups())
        t = re.search(r"<title>(.*?)</title>", src).group(1)
        b = {"x": x, "y": 0, "w": w, "h": h, "title": t, "page": pid}
        if 'href="' in src and re.search(r'href="[A-Za-z]+\.dc\.html"', src): b["is_interactive"] = True
        boards[fn] = b; order.append(fn); x += w + 80
    notes["t_" + pid] = {"x": 0, "y": -300, "w": 240, "text": pname.split(" · ")[1], "kind": "title1", "maxW": max(x - 80, 900), "page": pid}
cj = {"v": 3, "attachments": {}, "createdOnFiles": {"v": 1, "at": "2026-12-07T12:00:00Z"}, "title": "GestStock — Refonte bleu nuit et émeraude",
      "launch": {"view": "canvas", "page": "dashboard"}, "pages": [{"id": p, "name": n} for p, n, _ in pages],
      "boards": boards, "order": order, "notes": notes, "designSystems": []}
json.dump(cj, open(f"{P}/canvas.json", "w"), ensure_ascii=False, indent=1)
print(len(boards))
