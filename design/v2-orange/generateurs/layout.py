import json, datetime
PAGES=[{"id":"systeme","name":"Système de design"},{"id":"ecrans","name":"Écrans"}]
B={}
def add(path,x,y,w,h,title,page): B[path]=dict(x=x,y=y,w=w,h=h,title=title,page=page)
add("Main.dc.html",0,0,1280,2800,"Fondations","systeme")
add("Composants.dc.html",1360,0,1280,3000,"Composants","systeme")
add("Etats.dc.html",2720,0,1280,2600,"États, retours et confirmations","systeme")
rows=[("acces",300,[("Bienvenue",960,"00 · Bienvenue"),("Connexion",844,"01 · Connexion"),("Inscription",1140,"02 · Inscription")]),
      ("vendre",1860,[("Accueil",940,"03 · Accueil"),("Caisse",844,"04 · Caisse"),("Panier",1000,"05 · Panier"),("Vente",1340,"06 · Détail d’une vente")]),
      ("catalogue",3620,[("Produits",844,"07 · Produits"),("Produit",1240,"08 · Détail d’un produit"),("AjoutProduit",1200,"09 · Ajout d’un produit"),("MeilleuresVentes",960,"10 · Meilleures ventes")]),
      ("systeme",5280,[("Synchronisation",1080,"11 · Synchronisation"),("Conflit",940,"12 · Gestion d’un conflit"),("Plus",1640,"13 · Menu Plus")])]
for _,y,items in rows:
    for i,(f,h,t) in enumerate(items): add(f"ecrans/{f}.dc.html",i*470,y,390,h,t,"ecrans")
NOTES={"t_acces":dict(x=0,y=20,text="Accès",kind="title1",maxW=1330,page="ecrans"),
       "t_vendre":dict(x=0,y=1580,text="Vendre",kind="title1",maxW=1800,page="ecrans"),
       "t_catalogue":dict(x=0,y=3340,text="Catalogue et rapports",kind="title1",maxW=1800,page="ecrans"),
       "t_systeme":dict(x=0,y=5000,text="Synchronisation et compte",kind="title1",maxW=1330,page="ecrans")}
def write(done):
    boards={k:v for k,v in B.items() if k in done}
    order=[k for k in B if k in done]
    notes={k:v for k,v in NOTES.items() if any(b.startswith("ecrans/") for b in done)}
    idx={"v":3,"createdOnFiles":{"v":1,"at":"2026-12-07T10:05:00Z"},"title":"GestStock v2 — Premium Business Dark",
         "launch":{"view":"canvas","page":"ecrans" if any(b.startswith("ecrans/") for b in done) else "systeme"},
         "pages":PAGES,"boards":boards,"order":order,"notes":notes,"designSystems":[]}
    json.dump(idx,open("project/canvas.json","w"),ensure_ascii=False,indent=1)
if __name__=="__main__":
    import sys; write(sys.argv[1:])
