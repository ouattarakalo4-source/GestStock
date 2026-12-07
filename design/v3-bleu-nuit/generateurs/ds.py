# Briques partagées du système de design GestStock v2 (Premium Business Dark).
LOGO = "/_blob/a1a5ca9bdf15fe00bb058ef0a52eac3d"

C = dict(
    app="#101B35", creuse="#0B1428", surface="#192844", sureleve="#22345A",
    ligne="#24365A", ligne_forte="#34496F",
    t1="#F4F6FA", t2="#A8B3C7", t3="#8592AB",
    accent="#FF8A24", accent_presse="#E9761A", sur_accent="#1B1206",
    succes="#3CCB8C", attention="#F5B841", erreur="#FF6B6B", info="#62AEF5", neutre="#A8B3C7",
)


def _mix(h, t, base=C["surface"]):
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(a, b))


TON = {k: (C[k], _mix(C[k], 0.14), _mix(C[k], 0.38)) for k in ("succes", "attention", "erreur", "info", "neutre", "accent")}

ICONS = {
 'home':'<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9v11h14V9"/><path d="M10 20v-6h4v6"/>',
 'cart':'<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2.5 3h2.6l2.4 12h11.2l2-8.5H6.3"/>',
 'package':'<path d="M12 2.8 20.5 7.5v9L12 21.2 3.5 16.5v-9z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9.2"/>',
 'receipt':'<path d="M5.5 2.8h13v18.4l-2.6-1.6-2.6 1.6-2.6-1.6-2.6 1.6-2.6-1.6z"/><path d="M9 8h6M9 12h6M9 16h3.5"/>',
 'grid':'<rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/>',
 'search':'<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
 'scan':'<path d="M4 8V5.5A1.5 1.5 0 0 1 5.5 4H8M16 4h2.5A1.5 1.5 0 0 1 20 5.5V8M20 16v2.5a1.5 1.5 0 0 1-1.5 1.5H16M8 20H5.5A1.5 1.5 0 0 1 4 18.5V16"/><path d="M8 8.5v7M11 8.5v7M14 8.5v7M16.5 8.5v7"/>',
 'plus':'<path d="M12 5v14M5 12h14"/>','minus':'<path d="M5 12h14"/>','check':'<path d="m5 12.5 4.5 4.5L19 7.5"/>','x':'<path d="M6 6l12 12M18 6 6 18"/>',
 'chevron-right':'<path d="m9 6 6 6-6 6"/>','chevron-left':'<path d="m15 6-6 6 6 6"/>','chevron-down':'<path d="m6 9 6 6 6-6"/>','arrow-left':'<path d="M19 12H5M11 6l-6 6 6 6"/>',
 'store':'<path d="M4 9.5 5.6 4h12.8L20 9.5"/><path d="M4 9.5a2.7 2.7 0 0 0 5.3 0 2.7 2.7 0 0 0 5.4 0 2.7 2.7 0 0 0 5.3 0"/><path d="M5.5 11.5V20h13v-8.5M10 20v-4.5h4V20"/>',
 'cloud-check':'<path d="M7 19h10.5a4 4 0 0 0 .4-8A6 6 0 0 0 6.3 9.6 4.7 4.7 0 0 0 7 19z"/><path d="m9.5 14 2 2 3.5-3.5"/>',
 'cloud-off':'<path d="M7 19h10.5c.6 0 1.2-.1 1.7-.4M20.9 16a4 4 0 0 0-3-5A6 6 0 0 0 9.4 6.4M6.3 9.6A4.7 4.7 0 0 0 7 19"/><path d="m3 3 18 18"/>',
 'refresh':'<path d="M20 11.5A8 8 0 0 0 5.6 7M4 12.5A8 8 0 0 0 18.4 17"/><path d="M5 3v4.5h4.5M19 21v-4.5h-4.5"/>',
 'alert-triangle':'<path d="M12 3.5 21.5 20h-19z"/><path d="M12 10v4.5M12 17.3v.2"/>','alert-circle':'<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5M12 16v.2"/>',
 'info':'<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8v.2"/>','clock':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>',
 'upload-cloud':'<path d="M7 18.5a4.7 4.7 0 0 1-.7-9.3A6 6 0 0 1 17.9 10.5a4 4 0 0 1-.4 8"/><path d="M12 12v8M9 15l3-3 3 3"/>',
 'user':'<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
 'users':'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.2a6.5 6.5 0 0 1 3.5 5.8"/>',
 'tag':'<path d="M3.5 12.3V4.5a1 1 0 0 1 1-1h7.8l8.2 8.2a1.5 1.5 0 0 1 0 2.1l-6.6 6.6a1.5 1.5 0 0 1-2.1 0z"/><circle cx="8" cy="8" r="1.4"/>',
 'clipboard-check':'<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V2.8h6V4"/><path d="m9 13 2 2 4-4"/>',
 'truck':'<path d="M2.5 6h11.5v10H2.5zM14 10h4.2l3.3 3.3V16H14"/><circle cx="6.5" cy="18" r="1.8"/><circle cx="17.5" cy="18" r="1.8"/>',
 'trophy':'<path d="M8 4h8v5.5a4 4 0 0 1-8 0z"/><path d="M8 6H4.5a3.5 3.5 0 0 0 3.6 4.4M16 6h3.5a3.5 3.5 0 0 1-3.6 4.4M12 13.5V17M8.5 20.5h7M9.5 17h5v3.5h-5z"/>',
 'file-text':'<path d="M6 2.8h8.5L19 7.3v13.9H6z"/><path d="M14 2.8v5h5M9 12.5h6.5M9 16.5h6.5"/>',
 'wallet':'<rect x="3" y="6" width="18" height="14" rx="2.5"/><path d="M3 10h18M16 15h2"/><path d="M6 6 15.5 3l1 3"/>',
 'settings':'<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M2.5 12h3M18.5 12h3M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/>',
 'help':'<circle cx="12" cy="12" r="9"/><path d="M9.5 9.2a2.6 2.6 0 1 1 3.6 2.4c-.7.3-1.1 1-1.1 1.7v.4M12 16.8v.2"/>',
 'shield-check':'<path d="M12 2.8 19.5 6v5.5c0 4.6-3.2 8.6-7.5 9.7-4.3-1.1-7.5-5.1-7.5-9.7V6z"/><path d="m8.8 12 2.2 2.2 4.2-4.2"/>',
 'log-out':'<path d="M9.5 4H5.5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h4M15 8l4 4-4 4M19 12H9.5"/>',
 'printer':'<path d="M6.5 9V3.5h11V9"/><path d="M6.5 17.5h-2a1.5 1.5 0 0 1-1.5-1.5v-5.5A1.5 1.5 0 0 1 4.5 9h15a1.5 1.5 0 0 1 1.5 1.5V16a1.5 1.5 0 0 1-1.5 1.5h-2"/><path d="M6.5 14h11v6.5h-11z"/>',
 'eye':'<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
 'lock':'<rect x="4.5" y="10.5" width="15" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
 'mail':'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6 8.5 7 8.5-7"/>',
 'smartphone':'<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
 'server':'<rect x="3.5" y="3.5" width="17" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="17" height="7" rx="1.5"/><path d="M7 7h.1M7 17h.1"/>',
 'trending-up':'<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>','trending-down':'<path d="m3 7 6 6 4-4 8 8"/><path d="M15 17h6v-6"/>',
 'edit':'<path d="M4 20h4.2L19.5 8.7a2 2 0 0 0 0-2.9l-1.3-1.3a2 2 0 0 0-2.9 0L4 15.8z"/><path d="M14 6.5l3.5 3.5"/>',
 'arrow-up-down':'<path d="M7.5 3.5v17M3.5 7.5l4-4 4 4M16.5 20.5v-17M20.5 16.5l-4 4-4-4"/>',
 'merge':'<circle cx="6" cy="5.5" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><circle cx="6" cy="18.5" r="2.5"/><path d="M6 8v8M18 16V11a5 5 0 0 0-5-5H8.5"/>',
 'banknote':'<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 9.5v.1M18 14.4v.1"/>',
 'calendar':'<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
 'history':'<path d="M3.5 12a8.5 8.5 0 1 0 2.5-6"/><path d="M3.5 4v4.5H8M12 7.5V12l3 2"/>',
 'loader':'<path d="M12 3a9 9 0 1 1-9 9"/>',
 'package-plus':'<path d="M12 2.8 20.5 7.5v4.5M3.5 7.5v9L12 21.2l1.5-.8M3.5 7.5 12 12l8.5-4.5M12 12v9"/><path d="M19 15.5v6M16 18.5h6"/>',
 'arrow-down-in':'<path d="M12 4v12M7 11l5 5 5-5M5 20h14"/>','arrow-up-out':'<path d="M12 20V8M7 13l5-5 5 5M5 4h14"/>',
 'phone':'<path d="M5 3.5h3.5l1.8 4.5-2.3 1.4a11 11 0 0 0 6.6 6.6l1.4-2.3 4.5 1.8V19a2 2 0 0 1-2 2A16.5 16.5 0 0 1 3 5.5a2 2 0 0 1 2-2z"/>',
}


def ic(name, size=20, color=C["t1"], sw=1.75):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex-shrink: 0">{ICONS[name]}</svg>')


def amount(v, size=34, unit=None, color=C["t1"]):
    u = unit or max(11, round(size * 0.42))
    return (f'<span style="display: inline-flex; align-items: baseline; gap: {max(3, size // 7)}px; white-space: nowrap">'
            f'<span class="amt" style="font-size: {size}px; line-height: 1.1; color: {color}">{v}</span>'
            f'<span style="font-size: {u}px; font-weight: 700; color: {C["t2"]}">FCFA</span></span>')


def pill(tone, label, dot=True):
    fg, bg, bd = TON[tone]
    d = f'<span style="width: 6px; height: 6px; border-radius: 3px; background: {fg}"></span>' if dot else ""
    return (f'<span style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px 4px 8px; border-radius: 999px; '
            f'background: {bg}; color: {fg}; font-size: 12px; font-weight: 700; white-space: nowrap; flex-shrink: 0">{d}{label}</span>')


SYNC = {"ok": ("succes", "cloud-check", "Synchronisé"), "attente": ("attention", "upload-cloud", "3 en attente"),
        "horsligne": ("neutre", "cloud-off", "Hors ligne"), "encours": ("info", "refresh", "Envoi…"),
        "echec": ("erreur", "alert-triangle", "Échec d’envoi"), "conflit": ("erreur", "merge", "1 conflit")}


def sync(state, label=None):
    tone, icon, lab = SYNC[state]
    fg, bg, bd = TON[tone]
    return (f'<button class="btn" style="height: 32px; padding: 0 12px 0 10px; gap: 6px; border-radius: 999px; background: {bg}; '
            f'border: 1px solid {bd}; color: {fg}; font-size: 12px" aria-label="État de synchronisation : {label or lab}">{ic(icon, 16, fg)}{label or lab}</button>')


BTN = {"principal": (C["accent"], C["sur_accent"], "none"), "secondaire": (C["sureleve"], C["t1"], "none"),
       "tertiaire": ("transparent", C["t1"], f"1px solid {C['ligne_forte']}"),
       "danger": (TON["erreur"][1], C["erreur"], f"1px solid {TON['erreur'][2]}"),
       "lien": ("transparent", C["accent"], "none")}


def button(kind, label, icon=None, size="L", full=True, state=None, extra=""):
    bg, fg, bd = BTN[kind]
    h = 56 if size == "L" else 44
    fs = 16 if size == "L" else 15
    op = "opacity: 0.4;" if state == "disabled" else ""
    inner = ic("loader", 20, fg, 2.2) if state == "loading" else (ic(icon, 20, fg, 2) if icon else "")
    w = "width: 100%;" if full else ""
    return (f'<button class="btn" style="{w} height: {h}px; padding: 0 {20 if size == "L" else 16}px; background: {bg}; color: {fg}; '
            f'border: {bd}; font-size: {fs}px; {op}{extra}"{" disabled" if state == "disabled" else ""}>{inner}{label}</button>')


def field(label, value="", icon=None, trailing=None, state="default", helper=None, placeholder=None, fid=None):
    fid = fid or ("f" + str(abs(hash(label)) % 100000))
    border = {"default": f"1px solid {C['ligne_forte']}", "focus": f"1.5px solid {C['accent']}",
              "error": f"1.5px solid {C['erreur']}", "disabled": f"1px solid {C['ligne']}"}[state]
    ring = "box-shadow: 0 0 0 4px rgba(255,138,36,0.16);" if state == "focus" else ""
    op = "opacity: 0.5;" if state == "disabled" else ""
    lead = ic(icon, 20, C["t2"]) if icon else ""
    trail = trailing or ""
    hcol = C["erreur"] if state == "error" else C["t2"]
    hicon = ic("alert-circle", 14, C["erreur"], 2) if state == "error" else ""
    help_html = (f'<span class="row" style="gap: 6px; font-size: 13px; font-weight: 500; color: {hcol}">{hicon}{helper}</span>' if helper else "")
    val_style = f"color: {C['t3']}" if placeholder else f"color: {C['t1']}"
    return (f'<div class="col" style="gap: 8px; {op}"><label for="{fid}" style="font-size: 13px; font-weight: 600; color: {C["t2"]}">{label}</label>'
            f'<div class="row" style="height: 52px; gap: 10px; padding: 0 14px; border-radius: 12px; background: {C["creuse"]}; border: {border}; {ring}">'
            f'{lead}<input id="{fid}" value="{value}" placeholder="{placeholder or ""}" style="flex: 1; min-width: 0; background: none; border: 0; outline: none; '
            f'font-size: 16px; font-weight: 600; {val_style}"{" disabled" if state == "disabled" else ""}>{trail}</div>{help_html}</div>')


def chip(label, active=False, count=None):
    bg = C["accent"] if active else C["surface"]
    fg = C["sur_accent"] if active else C["t1"]
    bd = C["accent"] if active else C["ligne_forte"]
    n = (f'<span style="font-weight: 600; color: {C["sur_accent"] if active else C["t2"]}">{count}</span>' if count is not None else "")
    return (f'<button class="btn" style="height: 36px; padding: 0 14px; gap: 6px; border-radius: 999px; background: {bg}; color: {fg}; '
            f'border: 1px solid {bd}; font-size: 14px; flex-shrink: 0">{label}{n}</button>')


def segmented(options, active=0):
    items = "".join(
        f'<button class="btn" style="flex: 1; height: 40px; border-radius: 10px; font-size: 14px; '
        f'background: {C["sureleve"] if i == active else "transparent"}; color: {C["t1"] if i == active else C["t2"]}">{o}</button>'
        for i, o in enumerate(options))
    return f'<div class="row" role="tablist" style="padding: 4px; gap: 4px; border-radius: 14px; background: {C["creuse"]}; border: 1px solid {C["ligne"]}">{items}</div>'


def stepper(q):
    b = f"width: 36px; height: 36px; border-radius: 10px; background: {C['sureleve']}; color: {C['t1']}"
    return (f'<div class="row" style="gap: 4px; flex-shrink: 0"><button class="btn" style="{b}" aria-label="Retirer un">{ic("minus", 18)}</button>'
            f'<span class="amt" style="width: 32px; text-align: center; font-size: 17px">{q}</span>'
            f'<button class="btn" style="{b}" aria-label="Ajouter un">{ic("plus", 18)}</button></div>')


def group(rows, extra=""):
    out = []
    for i, r in enumerate(rows):
        sep = f"border-top: 1px solid {C['ligne']};" if i else ""
        out.append(f'<div style="{sep}">{r}</div>')
    return f'<div class="col" style="background: {C["surface"]}; border: 1px solid {C["ligne"]}; border-radius: 14px; overflow: hidden; {extra}">{"".join(out)}</div>'


def tile(icon, tone="neutre", size=40, radius=12):
    fg, bg, _ = TON[tone]
    col = C["t1"] if tone == "neutre" else fg
    return (f'<span class="row" style="width: {size}px; height: {size}px; justify-content: center; border-radius: {radius}px; '
            f'background: {bg if tone != "neutre" else C["sureleve"]}; flex-shrink: 0">{ic(icon, round(size * 0.5), col)}</span>')


def menu_row(icon, title, sub=None, end="chevron", tone="neutre", danger=False):
    tc = C["erreur"] if danger else C["t1"]
    s = f'<span style="font-size: 13px; font-weight: 500; color: {C["t2"]}">{sub}</span>' if sub else ""
    e = ic("chevron-right", 18, C["t3"]) if end == "chevron" else (end or "")
    return (f'<a href="#" class="row" style="gap: 14px; padding: 14px 16px; min-height: 60px; color: {tc}">'
            f'{tile(icon, "erreur" if danger else tone, 36, 10)}<span class="col" style="flex: 1; gap: 2px"><span style="font-size: 15px; font-weight: 600">{title}</span>{s}</span>{e}</a>')


TABS = [("home", "Accueil"), ("cart", "Caisse"), ("package", "Produits"), ("receipt", "Ventes"), ("grid", "Plus")]


def tabbar(active):
    items = []
    for icon, lab in TABS:
        on = lab == active
        col = C["accent"] if on else C["t2"]
        bar = f'<span style="position: absolute; top: 0; width: 28px; height: 3px; border-radius: 0 0 3px 3px; background: {C["accent"]}"></span>' if on else ""
        items.append(f'<a href="#" class="col" style="position: relative; flex: 1; align-items: center; gap: 4px; padding-top: 12px; color: {col}" '
                     f'{"aria-current=\"page\"" if on else ""}>{bar}{ic(icon, 24, col, 2 if on else 1.75)}<span style="font-size: 11px; font-weight: {800 if on else 600}">{lab}</span></a>')
    return (f'<nav class="row" aria-label="Navigation principale" style="position: absolute; left: 0; right: 0; bottom: 0; height: 84px; align-items: flex-start; '
            f'background: {C["surface"]}; border-top: 1px solid {C["ligne"]}">{"".join(items)}</nav>')


def head_main(store="Boutique Cocody", state="ok", role="Propriétaire"):
    return (f'<header class="row" style="justify-content: space-between; gap: 12px; padding: 56px 20px 8px">'
            f'<button class="btn" style="background: none; padding: 0; gap: 10px; color: {C["t1"]}; text-align: left" aria-label="Changer de boutique">'
            f'{tile("store", "neutre", 40, 12)}<span class="col" style="gap: 1px; align-items: flex-start"><span class="row" style="gap: 4px; font-size: 16px; font-weight: 700">{store}{ic("chevron-down", 16, C["t2"], 2)}</span>'
            f'<span style="font-size: 12px; font-weight: 600; color: {C["t2"]}">{role}</span></span></button>{sync(state)}</header>')


def head_back(title, action=None, sub=None):
    a = (f'<button class="btn" style="width: 44px; height: 44px; border-radius: 12px; background: {C["surface"]}; color: {C["t1"]}" aria-label="{action[1]}">{ic(action[0], 20)}</button>'
         if action else '<span style="width: 44px"></span>')
    s = f'<span style="font-size: 12px; font-weight: 600; color: {C["t2"]}">{sub}</span>' if sub else ""
    return (f'<header class="row" style="gap: 8px; padding: 52px 16px 8px"><a href="#" class="row" style="width: 44px; height: 44px; justify-content: center; border-radius: 12px; '
            f'background: {C["surface"]}; color: {C["t1"]}" aria-label="Retour">{ic("arrow-left", 20)}</a>'
            f'<span class="col" style="flex: 1; align-items: center; gap: 1px"><span style="font-size: 17px; font-weight: 700">{title}</span>{s}</span>{a}</header>')


def banner(tone, title, msg=None, icon=None):
    fg, bg, bd = TON[tone]
    icon = icon or {"succes": "check", "attention": "alert-triangle", "erreur": "alert-circle", "info": "info", "neutre": "info", "accent": "info"}[tone]
    m = f'<span style="font-size: 13px; font-weight: 500; line-height: 18px; color: {C["t2"]}">{msg}</span>' if msg else ""
    return (f'<div class="row" role="status" style="align-items: flex-start; gap: 12px; padding: 14px; border-radius: 14px; background: {bg}; border: 1px solid {bd}">'
            f'{ic(icon, 20, fg, 2)}<span class="col" style="gap: 2px"><span style="font-size: 14px; font-weight: 700; color: {C["t1"]}">{title}</span>{m}</span></div>')


def section_title(t, right=""):
    return f'<div class="row" style="justify-content: space-between; margin-top: 8px"><h2 style="margin: 0; font-size: 17px; font-weight: 700; letter-spacing: -0.01em">{t}</h2>{right}</div>'


def link(t):
    return f'<a href="#" style="font-size: 14px; font-weight: 700; color: {C["accent"]}">{t}</a>'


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
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&display=swap" rel="stylesheet">
<style>
body{{margin:0;background:#0B1428}}
*{{box-sizing:border-box}}
.m{{font-family:Manrope,system-ui,sans-serif;color:#F4F6FA;-webkit-font-smoothing:antialiased}}
.amt{{font-weight:800;letter-spacing:-0.035em;font-variant-numeric:tabular-nums}}
.btn{{font-family:inherit;border:0;display:flex;align-items:center;justify-content:center;gap:8px;border-radius:12px;font-weight:700;cursor:pointer}}
.row{{display:flex;align-items:center}}
.col{{display:flex;flex-direction:column}}
a{{color:inherit;text-decoration:none}}
a:hover{{color:#FFA552}}
h1,h2,h3,p{{margin:0}}
:focus-visible{{outline:2px solid #FF8A24;outline-offset:2px}}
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


def page(title, w, h, body):
    return HEAD.format(title=title) + body + TAIL.format(w=w, h=h)


def phone(title, h, inner, tab=None):
    t = tabbar(tab) if tab else ""
    body = (f'<main class="m" style="width: 390px; height: {h}px; background: {C["app"]}; position: relative; overflow: hidden">'
            f'{inner}{t}</main>')
    return page(title, 390, h, body)
