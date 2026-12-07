# GestStock v3 — Premium Business Dark, bleu nuit + émeraude. Briques partagées.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ds import ICONS as _I

LOGO = "/_blob/8cce4f1a2a9e9df386d4c5ea8eadd70d"
ICONS = dict(_I)
ICONS.update({
    'basket': '<path d="M3 10h18l-1.6 9.2a1.5 1.5 0 0 1-1.5 1.3H6.1a1.5 1.5 0 0 1-1.5-1.3z"/><path d="m8 10 3-6M16 10l-3-6M9 14v3M15 14v3M12 14v3"/>',
    'droplet': '<path d="M12 3s6.5 7 6.5 11.3A6.5 6.5 0 0 1 5.5 14.3C5.5 10 12 3 12 3z"/>',
    'sparkles': '<path d="M12 3.5 13.8 9l5.7 1.8-5.7 1.8L12 18.3l-1.8-5.7-5.7-1.8L10.2 9z"/><path d="M19 3v3M17.5 4.5h3"/>',
    'filter': '<path d="M4 5h16l-6 7.5V19l-4 1.5v-8z"/>',
    'more-vertical': '<circle cx="12" cy="5.5" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="12" cy="18.5" r="1.3"/>',
    'trash': '<path d="M4 7h16M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/><path d="M10 11v5.5M14 11v5.5"/>',
    'image': '<rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><circle cx="9" cy="10" r="1.8"/><path d="m20.5 16-5-5-9 8.5"/>',
    'key': '<circle cx="8" cy="15" r="4"/><path d="m11 12 9-9M16.5 6.5l2.5 2.5M14 9l2 2"/>',
    'credit-card': '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="M3 10h18M7 15h3"/>',
    'bar-chart': '<path d="M5 20V11M10 20V5M15 20v-7M20 20V9"/>',
    'info-circle': '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8v.2"/>',
    'calendar-range': '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4M8 14h3M13 17h3"/>',
    'pause': '<rect x="7" y="5" width="3.5" height="14" rx="1"/><rect x="13.5" y="5" width="3.5" height="14" rx="1"/>',
})

C = dict(
    bg="#101A30", card="#172640", surf="#203451",
    em="#087F78", em_press="#0A6863", em_bg="#14413F", em_txt="#35BDB0", em_hover="#0A746E",
    t1="#F4F6FA", t2="#A9B5C8", t3="#66758D",
    ok="#22C58B", warn="#E5A84B", err="#EF6262", info="#6CA8FF",
    line="#24375A", line2="#2E4469", sunk="#0C1427",
)


def _mix(h, t, base=C["card"]):
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(a, b))


TON = {k: (C[k], _mix(C[k], 0.12), _mix(C[k], 0.4)) for k in ("ok", "warn", "err", "info")}
TON["err"] = ("#F47C7C", TON["err"][1], TON["err"][2])
TON["neutre"] = (C["t2"], C["surf"], C["line2"])
TON["brand"] = (C["em_txt"], C["em_bg"], C["em"])

DISPLAY = "font-family: Manrope, Inter, sans-serif;"


def ic(name, size=20, color=C["t1"], sw=1.75):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex-shrink: 0">{ICONS[name]}</svg>')


def amount(v, size=28, color=C["t1"], unit=None):
    u = unit or max(12, round(size * 0.4))
    return (f'<span style="display: inline-flex; align-items: baseline; gap: {max(3, size // 8)}px; white-space: nowrap">'
            f'<span class="amt" style="font-size: {size}px; line-height: 1.12; color: {color}">{v}</span>'
            f'<span style="font-size: {u}px; font-weight: 600; color: {C["t2"]}">FCFA</span></span>')


def title(t, size=24):
    return f'<h1 style="{DISPLAY} font-size: {size}px; font-weight: 800; letter-spacing: -0.02em; line-height: {size + 6}px">{t}</h1>'


def h2(t, right=""):
    return (f'<div class="row" style="justify-content: space-between; gap: 12px"><h2 style="{DISPLAY} font-size: 18px; font-weight: 700; letter-spacing: -0.01em; line-height: 24px">{t}</h2>{right}</div>')


def muted(t, size=13, color=None):
    return f'<span style="font-size: {size}px; font-weight: 500; line-height: {size + 5}px; color: {color or C["t2"]}">{t}</span>'


def strong(t, size=15):
    return f'<span style="font-size: {size}px; font-weight: 600; line-height: {size + 6}px; color: {C["t1"]}">{t}</span>'


def link(t, href="#"):
    return f'<a href="{href}" style="font-size: 14px; font-weight: 600; color: {C["em_txt"]}; padding: 12px 0">{t}</a>'


# ------------------------------------------------------------------ boutons
BTN = {
    "primaire": (C["em"], "#FFFFFF", "none"),
    "secondaire": (C["surf"], C["t1"], "none"),
    "contour": ("transparent", C["t1"], f"1px solid {C['line2']}"),
    "texte": ("transparent", C["em_txt"], "none"),
    "danger": (TON["err"][1], TON["err"][0], f"1px solid {TON['err'][2]}"),
}
STATE_BG = {"hover": {"primaire": C["em_hover"], "secondaire": "#273D5E"}, "pressed": {"primaire": C["em_press"], "secondaire": "#2A4266"}}


def button(kind, label, icon=None, size="L", full=True, state=None, href=None, extra=""):
    bg, fg, bd = BTN[kind]
    if state in ("hover", "pressed"):
        bg = STATE_BG[state].get(kind, C["surf"] if kind in ("contour", "texte") else bg)
    h = 52 if size == "L" else 44
    op = "opacity: 0.38;" if state == "disabled" else ""
    ring = f"box-shadow: 0 0 0 2px {C['bg']}, 0 0 0 4px {C['em_txt']};" if state == "focus" else ""
    inner = ic("loader", 20, fg, 2.2) if state == "loading" else (ic(icon, 20, fg, 2) if icon else "")
    w = "width: 100%;" if full else ""
    pad = 12 if kind == "texte" else (20 if size == "L" else 16)
    style = f'{w} height: {h}px; padding: 0 {pad}px; background: {bg}; color: {fg}; border: {bd}; font-size: 15px; {op}{ring}{extra}'
    if href:
        return f'<a class="btn" href="{href}" style="{style}">{inner}{label}</a>'
    return f'<button class="btn" style="{style}"{" disabled" if state == "disabled" else ""}>{inner}{label}</button>'


def icon_button(icon, label, filled=False, href=None, size=44, color=None):
    bg = C["surf"] if filled else "transparent"
    tag = "a" if href else "button"
    h = f' href="{href}"' if href else ""
    return (f'<{tag}{h} class="btn" aria-label="{label}" style="width: {size}px; height: {size}px; padding: 0; border-radius: {size // 2}px; background: {bg}; flex-shrink: 0">'
            f'{ic(icon, 22, color or C["t1"])}</{tag}>')


# ------------------------------------------------------------------ champs
def field(label, value="", icon=None, trailing=None, state="default", helper=None, placeholder=None, fid=None, mode="text"):
    fid = fid or ("f" + str(abs(hash(label + value)) % 100000))
    border = {"default": f"1px solid {C['line2']}", "focus": f"2px solid {C['em_txt']}", "error": f"2px solid {C['err']}",
              "disabled": f"1px solid {C['line']}", "filled": f"1px solid {C['line2']}"}[state]
    op = "opacity: 0.45;" if state == "disabled" else ""
    lead = ic(icon, 20, C["em_txt"] if state == "focus" else C["t2"]) if icon else ""
    lc = {"focus": C["em_txt"], "error": C["err"]}.get(state, C["t2"])
    hc = C["err"] if state == "error" else C["t2"]
    hi = ic("alert-circle", 14, C["err"], 2) if state == "error" else ""
    help_html = f'<span class="row" style="gap: 6px; font-size: 13px; font-weight: 500; line-height: 18px; color: {hc}">{hi}{helper}</span>' if helper else ""
    vstyle = f"color: {C['t1']}"
    return (f'<div class="col" style="gap: 6px; {op}"><label for="{fid}" style="font-size: 13px; font-weight: 600; color: {lc}">{label}</label>'
            f'<div class="row" style="height: 52px; gap: 10px; padding: 0 14px; border-radius: 12px; background: {C["card"]}; border: {border}">'
            f'{lead}<input id="{fid}" inputmode="{mode}" value="{value}" placeholder="{placeholder or ""}" style="flex: 1; min-width: 0; background: none; border: 0; outline: none; '
            f'font-family: Inter, sans-serif; font-size: 16px; font-weight: 500; {vstyle}"{" disabled" if state == "disabled" else ""}>{trailing or ""}</div>{help_html}</div>')


def search(placeholder="Nom, référence ou code-barres", scan=True, scan_href=None):
    s = ""
    if scan:
        tag = "a" if scan_href else "button"
        h = f' href="{scan_href}"' if scan_href else ""
        s = (f'<{tag}{h} class="btn" aria-label="Scanner un code-barres" style="width: 52px; height: 52px; padding: 0; border-radius: 14px; background: {C["em"]}; flex-shrink: 0">'
             f'{ic("scan", 24, "#FFFFFF", 2)}</{tag}>')
    return (f'<div class="row" style="gap: 10px"><div class="row" style="flex: 1; height: 52px; gap: 10px; padding: 0 16px; border-radius: 26px; background: {C["card"]}; border: 1px solid {C["line2"]}">'
            f'{ic("search", 20, C["t2"])}<input aria-label="Rechercher un produit" placeholder="{placeholder}" style="flex: 1; min-width: 0; background: none; border: 0; outline: none; '
            f'font-family: Inter, sans-serif; font-size: 15px; color: {C["t1"]}"></div>{s}</div>')


# ------------------------------------------------------------------ sélection
def chip(label, selected=False, count=None, icon=None):
    if selected:
        bg, fg, bd = C["em_bg"], C["em_txt"], C["em"]
        lead = ic("check", 16, C["em_txt"], 2.2)
    else:
        bg, fg, bd = "transparent", C["t1"], C["line2"]
        lead = ic(icon, 16, C["t2"]) if icon else ""
    n = f'<span style="color: {C["em_txt"] if selected else C["t2"]}; font-weight: 500">{count}</span>' if count is not None else ""
    return (f'<button class="btn" aria-pressed="{"true" if selected else "false"}" style="height: 36px; padding: 0 14px 0 {10 if lead else 14}px; gap: 6px; border-radius: 10px; background: {bg}; '
            f'color: {fg}; border: 1px solid {bd}; font-size: 14px; font-weight: 600; flex-shrink: 0">{lead}{label}{n}</button>')


def segmented(options, active=0, hrefs=None):
    items = []
    for i, o in enumerate(options):
        on = i == active
        sep = f"border-left: 1px solid {C['line2']};" if i else ""
        h = (hrefs or {}).get(i)
        tag, hh = ("a", f' href="{h}"') if h else ("button", "")
        items.append(f'<{tag}{hh} class="btn" role="tab" aria-selected="{"true" if on else "false"}" style="flex: 1; height: 44px; border-radius: 0; gap: 6px; padding: 0 8px; font-size: 14px; font-weight: 600; {sep}'
                     f'background: {C["em_bg"] if on else "transparent"}; color: {C["em_txt"] if on else C["t1"]}">{ic("check", 16, C["em_txt"], 2.2) if on else ""}{o}</{tag}>')
    return f'<div class="row" role="tablist" style="border: 1px solid {C["line2"]}; border-radius: 22px; overflow: hidden">{"".join(items)}</div>'


def stepper(q, small=False):
    s = 36 if small else 40
    b = f"width: {s}px; height: {s}px; padding: 0; border-radius: {s // 2}px; background: {C['surf']}"
    return (f'<div class="row" style="gap: 2px; flex-shrink: 0"><button class="btn" style="{b}" aria-label="Retirer un">{ic("minus", 18)}</button>'
            f'<span class="amt" style="width: 30px; text-align: center; font-size: 17px">{q}</span>'
            f'<button class="btn" style="{b}; background: {C["em"]}" aria-label="Ajouter un">{ic("plus", 18, "#FFFFFF", 2.2)}</button></div>')


def radio(label, sub=None, on=False):
    dot = (f'<span class="row" style="width: 20px; height: 20px; justify-content: center; border-radius: 10px; border: 2px solid {C["em_txt"] if on else C["t2"]}; flex-shrink: 0">'
           + (f'<span style="width: 10px; height: 10px; border-radius: 5px; background: {C["em_txt"]}"></span>' if on else "") + '</span>')
    s = muted(sub) if sub else ""
    return f'<label class="row" style="gap: 14px; min-height: 48px; align-items: center">{dot}<span class="col" style="gap: 2px">{strong(label)}{s}</span></label>'


def checkbox(label, on=False):
    box = (f'<span class="row" style="width: 20px; height: 20px; justify-content: center; border-radius: 4px; flex-shrink: 0; '
           + (f'background: {C["em"]}">{ic("check", 14, "#FFFFFF", 3)}' if on else f'border: 2px solid {C["t2"]}">') + '</span>')
    return f'<label class="row" style="gap: 14px; min-height: 48px">{box}{strong(label)}</label>'


def switch(label, on=False, sub=None):
    track = (f'<span class="row" role="switch" aria-checked="{"true" if on else "false"}" style="width: 52px; height: 32px; padding: 0 4px; border-radius: 16px; flex-shrink: 0; '
             f'justify-content: {"flex-end" if on else "flex-start"}; background: {C["em"] if on else C["surf"]}; border: 2px solid {C["em"] if on else C["t3"]}">'
             f'<span class="row" style="width: {24 if on else 16}px; height: {24 if on else 16}px; justify-content: center; border-radius: 12px; background: {"#FFFFFF" if on else C["t2"]}">'
             f'{ic("check", 14, C["em"], 3) if on else ""}</span></span>')
    s = muted(sub) if sub else ""
    return f'<label class="row" style="gap: 14px; min-height: 52px; justify-content: space-between"><span class="col" style="gap: 2px">{strong(label)}{s}</span>{track}</label>'


# ------------------------------------------------------------------ statuts
def pill(tone, label, dot=True):
    fg, bg, _ = TON[tone]
    d = f'<span style="width: 6px; height: 6px; border-radius: 3px; background: {fg}"></span>' if dot else ""
    return (f'<span style="display: inline-flex; align-items: center; gap: 6px; height: 26px; padding: 0 10px 0 {8 if dot else 10}px; border-radius: 13px; '
            f'background: {bg}; color: {fg}; font-size: 12px; font-weight: 600; white-space: nowrap; flex-shrink: 0">{d}{label}</span>')


SYNC = {"ok": ("ok", "cloud-check", "Synchronisé"), "attente": ("warn", "upload-cloud", "3 en attente"),
        "horsligne": ("neutre", "cloud-off", "Hors ligne"), "encours": ("info", "refresh", "Envoi…"),
        "echec": ("err", "alert-triangle", "Échec d’envoi"), "conflit": ("err", "merge", "1 conflit")}


def sync(state, label=None, href="#"):
    tone, icon, lab = SYNC[state]
    fg, bg, bd = TON[tone]
    return (f'<a class="btn" href="{href}" style="height: 36px; padding: 0 12px 0 10px; gap: 6px; border-radius: 18px; background: {bg}; '
            f'color: {fg}; font-size: 13px; font-weight: 600" aria-label="État de synchronisation : {label or lab}">{ic(icon, 16, fg, 2)}{label or lab}</a>')


def track(stage, big=False):
    """Signature : piste Téléphone → En attente → Serveur. stage: 1 local, 2 en attente, 3 confirmé."""
    col = {1: C["info"], 2: C["warn"], 3: C["ok"]}[stage]
    if not big:
        parts = []
        for i in range(3):
            on = i < stage
            parts.append(f'<span style="width: 7px; height: 7px; border-radius: 4px; background: {col if on else "transparent"}; border: 1.5px solid {col if on else C["t3"]}"></span>')
            if i < 2:
                parts.append(f'<span style="width: 8px; height: 1.5px; background: {col if i + 1 < stage else C["t3"]}"></span>')
        lab = {1: "Sur ce téléphone", 2: "En attente d’envoi", 3: "Confirmé par le serveur"}[stage]
        return f'<span class="row" style="gap: 3px" title="{lab}" aria-label="{lab}">{"".join(parts)}<span style="margin-left: 6px; font-size: 12px; font-weight: 600; color: {col}">{lab}</span></span>'
    steps = [("smartphone", "Téléphone"), ("upload-cloud", "En attente"), ("server", "Serveur")]
    out = []
    for i, (icn, lab) in enumerate(steps):
        on = i < stage
        c = col if on else C["t3"]
        out.append(f'<div class="col" style="align-items: center; gap: 6px; width: 76px"><span class="row" style="width: 44px; height: 44px; justify-content: center; border-radius: 22px; '
                   f'background: {TON["ok" if stage == 3 else "warn" if stage == 2 else "info"][1] if on else C["surf"]}; border: 1.5px solid {c}">{ic(icn, 20, c, 2)}</span>'
                   f'<span style="font-size: 12px; font-weight: 600; color: {C["t1"] if on else C["t2"]}">{lab}</span></div>')
        if i < 2:
            out.append(f'<div style="flex: 1; height: 2px; margin-top: 21px; background: {col if i + 1 < stage else C["line2"]}"></div>')
    return f'<div class="row" style="align-items: flex-start">{"".join(out)}</div>'


# ------------------------------------------------------------------ conteneurs
def card(inner, gap=12, pad=16, radius=16, bg=None, extra=""):
    return (f'<div class="col" style="gap: {gap}px; padding: {pad}px; border-radius: {radius}px; background: {bg or C["card"]}; {extra}">{inner}</div>')


def group(rows, extra=""):
    out = [f'<div style="{f"border-top: 1px solid {C["line"]};" if i else ""}">{r}</div>' for i, r in enumerate(rows)]
    return f'<div class="col" style="background: {C["card"]}; border-radius: 16px; overflow: hidden; {extra}">{"".join(out)}</div>'


def tile(icon, tone=None, size=40, radius=12):
    if tone:
        fg, bg, _ = TON[tone]
    else:
        fg, bg = C["t1"], C["surf"]
    return (f'<span class="row" style="width: {size}px; height: {size}px; justify-content: center; border-radius: {radius}px; background: {bg}; flex-shrink: 0">'
            f'{ic(icon, round(size * 0.5), fg)}</span>')


CAT = {"Alimentation": ("basket", "#203B52"), "Boissons": ("droplet", "#1E3A55"), "Hygiène": ("sparkles", "#2A3352"), "Épicerie": ("package", "#203451")}


def thumb(cat, size=48):
    icn, bg = CAT.get(cat, ("package", C["surf"]))
    return (f'<span class="row" role="img" aria-label="{cat}" style="width: {size}px; height: {size}px; justify-content: center; border-radius: 12px; background: {bg}; flex-shrink: 0">'
            f'{ic(icn, round(size * 0.46), C["t2"])}</span>')


def menu_row(icon, label, sub=None, end="chevron", danger=False, href="#", locked=False):
    tc = C["err"] if danger else C["t1"]
    s = muted(sub) if sub else ""
    e = ic("chevron-right", 20, C["t2"]) if end == "chevron" else (end or "")
    if locked:
        e = f'<span class="row" style="gap: 6px">{pill("neutre", "Premium", False)}{ic("lock", 16, C["t2"])}</span>'
    return (f'<a href="{href}" class="row" style="gap: 16px; padding: 12px 16px; min-height: 56px; color: {tc}">{ic(icon, 22, C["err"] if danger else C["t2"])}'
            f'<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 15px; font-weight: 500">{label}</span>{s}</span>{e}</a>')


def banner(tone, ttl, msg=None, icon=None, action=None):
    fg, bg, bd = TON[tone]
    icon = icon or {"ok": "check", "warn": "alert-triangle", "err": "alert-circle", "info": "info", "neutre": "info", "brand": "info"}[tone]
    m = muted(msg) if msg else ""
    a = f'<div style="margin-top: 4px">{action}</div>' if action else ""
    return (f'<div class="row" role="status" style="align-items: flex-start; gap: 12px; padding: 14px 16px; border-radius: 16px; background: {bg}">'
            f'{ic(icon, 20, fg, 2)}<span class="col" style="flex: 1; gap: 2px">{strong(ttl, 14)}{m}{a}</span></div>')


def snackbar(text, action=None, bottom=96):
    a = f'<a href="#" style="font-size: 14px; font-weight: 700; color: {C["em_press"]}; padding: 10px 4px">{action}</a>' if action else ""
    return (f'<div class="row" role="status" style="position: absolute; left: 16px; right: 16px; bottom: {bottom}px; min-height: 48px; padding: 4px 8px 4px 16px; gap: 12px; '
            f'justify-content: space-between; border-radius: 8px; background: #E6EBF3; box-shadow: 0 6px 16px rgba(0,0,0,0.35)">'
            f'<span style="font-size: 14px; font-weight: 500; color: #101A30">{text}</span>{a}</div>')


def scrim():
    return '<div style="position: absolute; inset: 0; background: rgba(4,8,18,0.62)"></div>'


def sheet(inner, top=None):
    t = f"top: {top}px;" if top else ""
    return (f'<div class="col" role="dialog" style="position: absolute; left: 0; right: 0; bottom: 0; {t} gap: 16px; padding: 10px 20px 28px; border-radius: 28px 28px 0 0; background: {C["card"]}">'
            f'<span style="align-self: center; width: 32px; height: 4px; border-radius: 2px; background: {C["t3"]}"></span>{inner}</div>')


def dialog(icon, tone, ttl, text, actions, top=200):
    return (f'<div class="col" role="alertdialog" aria-label="{ttl}" style="position: absolute; left: 24px; right: 24px; top: {top}px; gap: 16px; padding: 24px; border-radius: 28px; background: {C["surf"]}">'
            f'{ic(icon, 24, TON[tone][0], 2)}<h2 style="{DISPLAY} font-size: 22px; font-weight: 700; line-height: 28px">{ttl}</h2>{muted(text, 14, C["t2"])}'
            f'<div class="row" style="justify-content: flex-end; gap: 8px; margin-top: 8px">{actions}</div></div>')


def empty(icon, ttl, text, action):
    return (f'<div class="col" style="align-items: center; gap: 12px; padding: 32px 16px; text-align: center">{tile(icon, "brand", 64, 20)}'
            f'<h2 style="{DISPLAY} font-size: 18px; font-weight: 700">{ttl}</h2><p style="font-size: 14px; line-height: 20px; color: {C["t2"]}; max-width: 280px">{text}</p>'
            f'<div style="width: 100%; max-width: 280px; margin-top: 4px">{action}</div></div>')


def skeleton_rows(n=3):
    sk = lambda w, h=12: f'<div style="width: {w}; height: {h}px; border-radius: 6px; background: {C["surf"]}"></div>'
    return group([f'<div class="row" style="gap: 12px; padding: 14px 16px"><div style="width: 48px; height: 48px; border-radius: 12px; background: {C["surf"]}"></div>'
                  f'<div class="col" style="flex: 1; gap: 8px">{sk("68%", 14)}{sk("42%")}</div>{sk("56px", 14)}</div>' for _ in range(n)])


# ------------------------------------------------------------------ navigation
NAV = [("home", "Accueil", "Accueil.dc.html"), ("cart", "Vente", "Vente.dc.html"),
       ("package", "Produits", "Produits.dc.html"), ("receipt", "Ventes", "Ventes.dc.html"),
       ("grid", "Plus", "Plus.dc.html")]


def navbar(active, absolute=True):
    items = []
    for icon, lab, href in NAV:
        on = lab == active
        ind = (f'<span class="row" style="width: 64px; height: 32px; justify-content: center; border-radius: 16px; background: {C["em_bg"] if on else "transparent"}">'
               f'{ic(icon, 24, C["em_txt"] if on else C["t2"], 2 if on else 1.75)}</span>')
        items.append(f'<a href="{href}" class="col" style="flex: 1; align-items: center; gap: 4px; padding-top: 12px; color: {C["t1"] if on else C["t2"]}"'
                     f'{" aria-current=\"page\"" if on else ""}>{ind}<span style="font-size: 12px; font-weight: {700 if on else 500}">{lab}</span></a>')
    pos = "position: absolute; left: 0; right: 0; bottom: 0;" if absolute else "width: 390px;"
    return f'<nav class="row" aria-label="Navigation principale" style="{pos} height: 80px; align-items: flex-start; background: {C["card"]}">{"".join(items)}</nav>'


def appbar_main(store="Boutique Cocody", state="ok", role="Propriétaire", sync_href="Synchronisation.dc.html"):
    return (f'<header class="row" style="justify-content: space-between; gap: 12px; padding: 48px 20px 8px">'
            f'<a href="#" class="row" style="gap: 12px" aria-label="Changer de boutique">{tile("store", None, 40, 12)}'
            f'<span class="col" style="gap: 1px"><span class="row" style="gap: 4px; {DISPLAY} font-size: 16px; font-weight: 700">{store}{ic("chevron-down", 16, C["t2"], 2)}</span>'
            f'<span style="font-size: 12px; font-weight: 500; color: {C["t2"]}">{role}</span></span></a>{sync(state, href=sync_href)}</header>')


def appbar_title(t, state="ok", action=None):
    a = action or sync(state, href="Synchronisation.dc.html")
    return f'<header class="row" style="justify-content: space-between; gap: 12px; padding: 48px 20px 12px">{title(t)}{a}</header>'


def appbar_back(t, back="#", actions="", sub=None):
    s = f'<span style="font-size: 12px; font-weight: 500; color: {C["t2"]}">{sub}</span>' if sub else ""
    return (f'<header class="row" style="gap: 4px; padding: 44px 8px 8px">{icon_button("arrow-left", "Retour", href=back)}'
            f'<span class="col" style="flex: 1; gap: 0; padding-left: 4px"><span style="{DISPLAY} font-size: 20px; font-weight: 700; line-height: 26px">{t}</span>{s}</span>{actions}</header>')


# ------------------------------------------------------------------ page
HEAD = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap" rel="stylesheet">
<style>
body{{margin:0;background:#0C1427}}
*{{box-sizing:border-box}}
.m{{font-family:Inter,system-ui,sans-serif;color:#F4F6FA;-webkit-font-smoothing:antialiased}}
.amt{{font-family:Manrope,Inter,sans-serif;font-weight:800;letter-spacing:-0.03em;font-variant-numeric:tabular-nums}}
.btn{{font-family:Inter,sans-serif;border:0;display:flex;align-items:center;justify-content:center;gap:8px;border-radius:26px;font-weight:600;cursor:pointer;text-decoration:none}}
.row{{display:flex;align-items:center}}
.hs{{scrollbar-width:none}}.hs::-webkit-scrollbar{{display:none}}
.col{{display:flex;flex-direction:column}}
a{{color:inherit;text-decoration:none}}
h1,h2,h3,p{{margin:0}}
::selection{{background:#14413F;color:#F4F6FA}}
:focus-visible{{outline:2px solid #35BDB0;outline-offset:2px}}
</style>
</helmet>
"""
TAIL = """
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{
  renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
"""


def page(t, w, h, body):
    return HEAD.format(title=t) + body + TAIL.format(w=w, h=h)


def phone(t, h, inner, nav=None, overlay=""):
    n = navbar(nav) if nav else ""
    return page(t, 390, h, f'<main class="m" style="width: 390px; height: {h}px; background: {C["bg"]}; position: relative; overflow: hidden">{inner}{n}{overlay}</main>')
