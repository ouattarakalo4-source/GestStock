# Construit le prototype cliquable (transitions entre écrans) dans ../prototype/index.html
import os, sys, json, re, html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

ns = {"__name__": "gen_proto", "__file__": os.path.join(HERE, "gen.py")}
src = open(os.path.join(HERE, "gen.py"), encoding="utf-8").read().split("for g in (gen_auth")[0]
exec(compile(src, "gen.py", "exec"), ns)

SCREENS = {}


def phone_p(t, h, inner, nav=None, overlay=""):
    return ("P", t, inner, ns["navbar"](nav) if nav else "", overlay)


def save_p(name, page):
    if isinstance(page, tuple):
        SCREENS[name[:-8]] = page


ns["phone"], ns["save"] = phone_p, save_p
for g in ("gen_auth", "gen_dashboard", "gen_pos", "gen_inventory", "gen_sales", "gen_sync", "gen_settings"):
    ns[g]()

cj = json.load(open(os.path.join(ROOT, "canevas", "canvas.json"), encoding="utf-8"))
LOGO_BLOB = "/_blob/8cce4f1a2a9e9df386d4c5ea8eadd70d"


def sid(n):
    return "Bienvenue" if n == "Main" else n


def fix(markup):
    markup = markup.replace(LOGO_BLOB, "logo.png")
    return re.sub(r'href="([A-Za-z]+)\.dc\.html"', lambda m: f'href="#{sid(m.group(1))}"', markup)


templates, groups = [], []
for pg in cj["pages"]:
    names = [n[:-8] for n in cj["order"] if cj["boards"][n]["page"] == pg["id"] and n[:-8] in SCREENS]
    if not names:
        continue
    groups.append((pg["name"].split(" · ")[1], [(sid(n), SCREENS[n][1]) for n in names]))
    for n in names:
        _, t, inner, nav, overlay = SCREENS[n]
        templates.append(f'<template id="t-{sid(n)}" data-title="{html.escape(t)}"><section class="scr m">'
                         f'<div class="scroll">{fix(inner)}</div>{fix(nav)}{fix(overlay)}</section></template>')

FLOWS = [("Vendre et encaisser", "Accueil, Vente, Panier, Vente enregistrée", "Accueil"),
         ("Annuler une vente", "Détail, confirmation, vente annulée", "VenteDetail"),
         ("Résoudre un conflit", "Synchronisation, Conflit", "Synchronisation"),
         ("Retrouver son mot de passe", "Connexion, code, nouveau mot de passe", "Connexion"),
         ("Ajouter un produit", "Produits, formulaire, détail", "Produits"),
         ("Découvrir l’application", "Bienvenue, inscription, premier lancement", "Bienvenue")]

flows = "".join(f'<li><a class="flow" href="#{s}" data-start="{s}"><b>{t}</b><span>{d}</span></a></li>' for t, d, s in FLOWS)
lists = "".join(f'<details{" open" if i < 2 else ""}><summary>{g}<em>{len(items)}</em></summary><ul>'
                + "".join(f'<li><a href="#{s}" data-jump="{s}">{html.escape(t)}</a></li>' for s, t in items)
                + '</ul></details>' for i, (g, items) in enumerate(groups))
helmet = re.search(r"<helmet>(.*?)</helmet>", open(os.path.join(ROOT, "canevas", "Accueil.dc.html"), encoding="utf-8").read(), re.S).group(1)
app_css = re.search(r"<style>(.*?)</style>", helmet, re.S).group(1).replace("body{margin:0;background:#0C1427}", "")

PAGE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GestStock, prototype v3</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap" rel="stylesheet">
<style>
/* VOICE: un produit livré, sobre ; IDEA: le téléphone du commerçant posé sur le comptoir ;
   PICTURE: le téléphone lui-même, qui navigue ; COLOUR: bleu nuit, émeraude pour l'action ;
   TYPE: Manrope titres, Inter texte ; LAYOUT: parcours à gauche, téléphone au centre, état à droite */
:root{color-scheme:dark;--bg:#0C1427;--panel:#101A30;--card:#172640;--line:#24375A;--ink:#F4F6FA;--mut:#A9B5C8;--em:#087F78;--emt:#35BDB0}
*{box-sizing:border-box;min-width:0}
html,body{margin:0;height:100%}
body{background:var(--bg);color:var(--ink);font:15px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
__APPCSS__
</style>
</head>
<body>
<style>
.wrap{display:grid;grid-template-columns:300px minmax(0,1fr) 260px;gap:32px;max-width:1280px;margin:0 auto;padding:28px max(3vw,16px);min-height:100%}
.side h1{font:800 26px/1.1 Manrope,Inter,sans-serif;letter-spacing:-.02em;margin:0 0 6px}
.side p{margin:0 0 20px;color:var(--mut);font-size:14px}
.side h2{font:700 15px Manrope,Inter,sans-serif;margin:22px 0 10px}
.side ul{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.flow{display:grid;gap:2px;padding:12px 14px;border-radius:14px;background:var(--card);color:var(--ink);text-decoration:none;border:1px solid transparent}
.flow span{font-size:13px;color:var(--mut)}.flow:hover{border-color:var(--line)}.flow.on{border-color:var(--emt);background:#14413F}
details{border-top:1px solid var(--line)}summary{display:flex;justify-content:space-between;padding:11px 2px;cursor:pointer;font-weight:600;font-size:14px}
summary em{font-style:normal;color:var(--mut);font-weight:500}
details ul{padding:0 0 10px}details a{display:block;padding:7px 10px;border-radius:10px;color:var(--mut);text-decoration:none;font-size:14px}
details a:hover{background:var(--card);color:var(--ink)}details a.on{background:#14413F;color:var(--emt);font-weight:600}
.stage{display:flex;justify-content:center;align-items:flex-start}
.device{width:414px;height:868px;padding:12px;border-radius:56px;background:#050913;box-shadow:0 0 0 2px #24375A,0 30px 80px rgba(0,0,0,.55);transform-origin:top center;flex:none}
.screen{position:relative;width:390px;height:844px;border-radius:44px;overflow:hidden;background:#101A30;transform:translateZ(0)}
.scr{position:absolute;inset:0;background:#101A30;overflow:hidden}
.scr .scroll{position:absolute;inset:0;overflow-y:auto;scrollbar-width:none}.scr .scroll::-webkit-scrollbar{display:none}
.scr .scroll>main,.scr .scroll>div{min-height:100%}
.scr [role=dialog]{top:auto!important;max-height:calc(100% - 48px);overflow-y:auto;scrollbar-width:none}
.hint .scr a[href^="#"]{outline:2px solid var(--emt);outline-offset:-2px;border-radius:12px}
.info{display:grid;gap:14px;align-content:start;position:sticky;top:28px}
.info .now{padding:16px;border-radius:16px;background:var(--card)}
.info small{display:block;color:var(--mut);font-size:12px}
.info strong{display:block;font:800 20px/1.2 Manrope,Inter,sans-serif;margin-top:2px}
.btns{display:flex;gap:8px;flex-wrap:wrap}
.b{height:44px;padding:0 16px;border-radius:22px;border:1px solid var(--line);background:transparent;color:var(--ink);font:600 14px Inter,sans-serif;cursor:pointer}
.b:hover{background:var(--card)}.b.p{background:var(--em);border-color:var(--em);color:#fff}
.tog{display:flex;align-items:center;gap:10px;font-size:14px;cursor:pointer}.tog input{width:18px;height:18px;accent-color:var(--em)}
.trail{display:flex;flex-wrap:wrap;gap:6px;font-size:12px;color:var(--mut)}.trail span{padding:3px 8px;border-radius:8px;background:var(--panel)}
.trail span:last-child{color:var(--emt);background:#14413F}
.note{font-size:13px;color:var(--mut)}
@media(max-width:1100px){.wrap{grid-template-columns:260px minmax(0,1fr)}.info{grid-column:2;position:static}}
@media(max-width:760px){.wrap{grid-template-columns:minmax(0,1fr)}.stage{order:-1}.info{grid-column:1}}
</style>
<div class="wrap">
<aside class="side">
<h1>GestStock, prototype</h1>
<p>Cliquez dans le téléphone comme sur l’application : boutons, liens et barre de navigation mènent à l’écran suivant.</p>
<h2>Parcours</h2>
<ul>__FLOWS__</ul>
<h2>Tous les écrans</h2>
__LISTS__
</aside>
<div class="stage"><div class="device" id="device"><div class="screen" id="screen"></div></div></div>
<aside class="info">
<div class="now"><small>Écran affiché</small><strong id="title">Accueil</strong><small id="step" style="margin-top:6px"></small></div>
<div class="btns"><button class="b" id="back" type="button">Retour</button><button class="b" id="restart" type="button">Recommencer le parcours</button></div>
<label class="tog"><input type="checkbox" id="hints"> Montrer les zones cliquables</label>
<div><small class="note">Chemin parcouru</small><div class="trail" id="trail"></div></div>
<p class="note">Échap ou Retour revient à l’écran précédent. Un clic hors d’une zone cliquable les fait clignoter.</p>
</aside>
</div>
__TEMPLATES__
<script>
{
const screen = document.getElementById('screen'), device = document.getElementById('device');
const titleEl = document.getElementById('title'), stepEl = document.getElementById('step'), trailEl = document.getElementById('trail');
const NAV = ['Accueil','Vente','Produits','Ventes','Plus'];
const EASE = 'cubic-bezier(.2,.8,.2,1)', DUR = 340;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
let stack = [], start = 'Accueil', current = null, busy = false;

const exists = id => !!document.getElementById('t-' + id);
const titleOf = id => document.getElementById('t-' + id).dataset.title;
const build = id => document.getElementById('t-' + id).content.firstElementChild.cloneNode(true);
const modalOf = el => el.querySelector('[role=dialog],[role=alertdialog]');

function fit(){
  const avail = Math.min(innerHeight - 40, 868), w = device.parentElement.clientWidth;
  const s = Math.min(1, avail / 868, w / 414);
  device.style.transform = 'scale(' + s + ')';
  device.parentElement.style.height = (868 * s) + 'px';
}
const ro = new ResizeObserver(fit); ro.observe(device.parentElement); addEventListener('resize', fit);

function anim(el, kf, opts){ return reduce ? Promise.resolve() : el.animate(kf, {duration: DUR, easing: EASE, fill: 'both', ...opts}).finished; }

async function show(id, mode){
  if (!exists(id) || busy || id === current) return;
  busy = true;
  const next = build(id), prev = screen.firstElementChild;
  const nm = modalOf(next), pm = prev && modalOf(prev);
  if (!prev || mode === 'none'){ screen.replaceChildren(next); }
  else if (nm && !pm){                       // ouverture d'une feuille ou d'un dialogue
    screen.append(next);
    const scrim = nm.previousElementSibling;
    const p = [anim(nm, nm.getAttribute('role') === 'dialog'
      ? [{transform:'translateY(100%)'},{transform:'none'}] : [{opacity:0, transform:'scale(.92)'},{opacity:1, transform:'none'}])];
    if (scrim) p.push(anim(scrim, [{opacity:0},{opacity:1}], {duration: 220}));
    await Promise.all(p); prev.remove();
  } else if (pm && !nm){                     // fermeture : la feuille redescend
    screen.prepend(next);
    const scrim = pm.previousElementSibling;
    const p = [anim(pm, pm.getAttribute('role') === 'dialog'
      ? [{transform:'none'},{transform:'translateY(100%)'}] : [{opacity:1},{opacity:0, transform:'scale(.96)'}], {duration: 260})];
    if (scrim) p.push(anim(scrim, [{opacity:1},{opacity:0}], {duration: 260}));
    await Promise.all(p); prev.remove();
  } else if (mode === 'tab'){                // onglet : fondu
    screen.append(next);
    await anim(next, [{opacity:0},{opacity:1}], {duration: 200}); prev.remove();
  } else {                                   // pousser ou revenir
    const back = mode === 'back';
    screen.append(next);
    if (back){ screen.insertBefore(next, prev); }
    await Promise.all(back
      ? [anim(prev, [{transform:'none'},{transform:'translateX(100%)'}]), anim(next, [{transform:'translateX(-28%)', filter:'brightness(.6)'},{transform:'none', filter:'none'}])]
      : [anim(next, [{transform:'translateX(100%)'},{transform:'none'}]), anim(prev, [{transform:'none', filter:'none'},{transform:'translateX(-28%)', filter:'brightness(.6)'}])]);
    prev.remove();
  }
  current = id; busy = false;
  titleEl.textContent = titleOf(id);
  stepEl.textContent = 'Étape ' + stack.length;
  trailEl.innerHTML = stack.map(s => '<span>' + titleOf(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])) + '</span>').join('');
  document.querySelectorAll('[data-jump]').forEach(a => a.classList.toggle('on', a.dataset.jump === id));
  if (location.hash.slice(1) !== id) history.replaceState(null, '', '#' + id);
}

function go(id, el){
  if (!exists(id) || busy) return;
  const prevId = stack[stack.length - 2];
  let mode = 'push';
  if (id === prevId || (el && el.getAttribute('aria-label') === 'Retour')) { mode = 'back'; if (id === prevId) stack.pop(); else stack.push(id); }
  else if (el && el.closest('nav') && NAV.includes(id)) { mode = 'tab'; stack.push(id); }
  else stack.push(id);
  show(id, mode);
}
function back(){ if (stack.length > 1 && !busy){ stack.pop(); show(stack[stack.length - 1], 'back'); } }
function begin(id){
  start = id; stack = [id]; current = null;
  document.querySelectorAll('.flow').forEach(f => f.classList.toggle('on', f.dataset.start === id));
  show(id, 'none');
}

screen.addEventListener('click', e => {
  const a = e.target.closest('a[href^="#"]');
  if (a && a.getAttribute('href').length > 1){ e.preventDefault(); go(a.getAttribute('href').slice(1), a); return; }
  if (e.target.closest('a')) e.preventDefault();
  if (!document.getElementById('hints').checked){ document.body.classList.add('hint'); setTimeout(() => document.body.classList.remove('hint'), 700); }
});
document.querySelectorAll('.flow').forEach(f => f.addEventListener('click', e => { e.preventDefault(); begin(f.dataset.start); }));
document.querySelectorAll('[data-jump]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); go(a.dataset.jump); }));
document.getElementById('back').addEventListener('click', back);
document.getElementById('restart').addEventListener('click', () => begin(start));
document.getElementById('hints').addEventListener('change', e => document.body.classList.toggle('hint', e.target.checked));
addEventListener('keydown', e => { if (e.key === 'Escape') back(); });
addEventListener('hashchange', () => { const id = location.hash.slice(1); if (id && id !== current && exists(id)) go(id); });

fit();
const first = location.hash.slice(1);
begin(exists(first) ? first : 'Accueil');
}
</script>
</body>
</html>
"""

out = PAGE.replace("__APPCSS__", app_css).replace("__FLOWS__", flows).replace("__LISTS__", lists).replace("__TEMPLATES__", "\n".join(templates))
os.makedirs(os.path.join(ROOT, "prototype"), exist_ok=True)
open(os.path.join(ROOT, "prototype", "index.html"), "w", encoding="utf-8").write(out)
print(len(SCREENS), "écrans,", len(out) // 1024, "Ko")
