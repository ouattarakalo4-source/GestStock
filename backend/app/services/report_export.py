"""Export PDF et Excel des rapports de période (T24), à partir de `PeriodReport`.

Le PDF est fait pour être lu ou imprimé (une à deux pages) ; l'Excel pour être retravaillé
(montants en nombres, une feuille par thème, détail de toutes les ventes).
"""

from datetime import timezone
from io import BytesIO
from pathlib import Path

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.services.reports import PeriodReport

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
NAVY = (16, 26, 48)
EMERALD = (8, 127, 120)
MUTED = (102, 117, 141)
LINE = (220, 226, 234)


def fcfa(n: int) -> str:
    return f"{n:,}".replace(",", " ") + " FCFA"


def pct(v: float | None) -> str:
    if v is None:
        return "—"
    return f"{'+' if v > 0 else ''}{v:.1f} %".replace(".", ",")


def _dt(d) -> str:
    d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    return d.strftime("%d/%m/%Y %H:%M")


def file_name(r: PeriodReport, ext: str) -> str:
    return f"geststock-rapport-{r.period_from.date().isoformat()}-{'semaine' if r.period == 'week' else 'mois'}.{ext}"


# --------------------------------------------------------------------------- #
# Excel
# --------------------------------------------------------------------------- #

HEAD_FONT = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="101A30")
MONEY = '#,##0" FCFA"'


def _sheet(wb: Workbook, title: str, headers: list[str], rows: list[list], money_cols: tuple[int, ...] = (), widths: list[int] | None = None):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for c in ws[1]:
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    for row in rows:
        ws.append(row)
    for col in money_cols:
        for cell in ws.iter_cols(min_col=col, max_col=col, min_row=2):
            for c in cell:
                c.number_format = MONEY
    for i, w in enumerate(widths or [18] * len(headers), start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    return ws


def to_xlsx(r: PeriodReport) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Résumé"
    ws["A1"] = f"GestStock — {r.store_name}"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = r.label
    ws["A3"] = f"Généré le {_dt(r.generated_at)} (heure d'Abidjan)"
    ws["A3"].font = Font(italic=True, color="66758D")
    summary = [
        ("Chiffre d'affaires (ventes validées)", r.sales_amount, True),
        ("Encaissé", r.paid_amount, True),
        ("Impayé", r.unpaid_amount, True),
        ("Nombre de ventes", r.sales_count, False),
        ("Panier moyen", r.average_basket, True),
        ("Articles vendus", r.items_sold, False),
        ("Ventes annulées", r.cancelled_count, False),
        ("Montant des ventes annulées", r.cancelled_amount, True),
        ("Chiffre d'affaires de la période précédente", r.previous_sales_amount, True),
        ("Évolution du chiffre d'affaires", pct(r.evolution_amount_pct), False),
        ("Produits actifs", r.products_count, False),
        ("Produits en rupture", r.out_of_stock_count, False),
        ("Produits en stock bas", r.low_stock_count, False),
        ("Valeur du stock (prix d'achat)", r.stock_value_purchase, True),
        ("Valeur du stock (prix de vente)", r.stock_value_sale, True),
    ]
    for i, (label, value, money) in enumerate(summary, start=5):
        ws.cell(row=i, column=1, value=label)
        c = ws.cell(row=i, column=2, value=value)
        if money:
            c.number_format = MONEY
        c.alignment = Alignment(horizontal="right")
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 22

    _sheet(wb, "Par jour", ["Jour", "Date", "Ventes", "Montant"],
           [[d["label"], d["day"], d["count"], d["amount"]] for d in r.days], money_cols=(4,), widths=[16, 14, 10, 18])
    _sheet(wb, "Paiements", ["Moyen", "Ventes", "Montant"],
           [[p["label"], p["count"], p["amount"]] for p in r.payment_methods], money_cols=(3,), widths=[18, 10, 18])
    _sheet(wb, "Produits", ["Rang", "Produit", "Quantité", "Montant", "Part du CA"],
           [[p["rank"], p["name"], p["quantity"], p["amount"], p["share"]] for p in r.top_products],
           money_cols=(4,), widths=[8, 36, 12, 18, 12])
    ws_p = wb["Produits"]
    for row in ws_p.iter_rows(min_row=2, min_col=5, max_col=5):
        for c in row:
            c.number_format = "0.0%"
    _sheet(wb, "Vendeurs", ["Vendeur", "Ventes", "Montant"],
           [[s["name"], s["count"], s["amount"]] for s in r.sellers], money_cols=(3,), widths=[28, 10, 18])
    _sheet(wb, "Stock", ["Mouvement", "Nombre", "Quantité"],
           [[m["label"], m["count"], m["quantity"]] for m in r.movements], widths=[28, 10, 12])
    _sheet(wb, "Ventes", ["Date", "Référence", "Vendeur", "Montant", "Statut", "Paiement", "Moyen", "Motif d'annulation"],
           [[_dt(s["occurred_at"]), s["reference"], s["seller"], s["amount"], s["status"], s["payment"], s["method"], s["cancel_reason"]]
            for s in r.sales],
           money_cols=(4,), widths=[17, 22, 22, 16, 11, 11, 15, 30])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #


class _Pdf(FPDF):
    def __init__(self, r: PeriodReport):
        super().__init__(format="A4")
        self.r = r
        self.add_font("Inter", "", str(FONTS / "Inter_400Regular.ttf"))
        self.add_font("Inter", "B", str(FONTS / "Inter_600SemiBold.ttf"))
        self.add_font("Manrope", "B", str(FONTS / "Manrope_800ExtraBold.ttf"))
        self.set_auto_page_break(True, margin=18)
        self.set_margins(16, 16, 16)

    def footer(self):
        self.set_y(-12)
        self.set_font("Inter", "", 8)
        self.set_text_color(*MUTED)
        self.cell(0, 5, f"GestStock · {self.r.store_name} · {self.r.label} · page {self.page_no()}/{{nb}}", align="C")

    def section(self, title: str):
        if self.get_y() > 250:
            self.add_page()
        self.ln(4)
        self.set_font("Inter", "B", 11)
        self.set_text_color(*NAVY)
        self.cell(0, 7, title, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*LINE)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(2)

    def table(self, headers: list[str], rows: list[list[str]], widths: list[float], align: list[str]):
        self.set_font("Inter", "B", 8.5)
        self.set_text_color(*MUTED)
        for h, w, a in zip(headers, widths, align):
            self.cell(w, 6, h, align=a)
        self.ln()
        self.set_font("Inter", "", 9)
        self.set_text_color(*NAVY)
        for row in rows:
            if self.get_y() > 270:
                self.add_page()
            for v, w, a in zip(row, widths, align):
                self.cell(w, 6, v, align=a)
            self.ln()
        if not rows:
            self.set_text_color(*MUTED)
            self.cell(0, 6, "Aucune donnée sur la période.", new_x="LMARGIN", new_y="NEXT")


def to_pdf(r: PeriodReport) -> bytes:
    pdf = _Pdf(r)
    pdf.alias_nb_pages()
    pdf.add_page()
    full = pdf.w - pdf.l_margin - pdf.r_margin

    pdf.set_font("Manrope", "B", 18)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 9, f"Rapport · {r.store_name}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Inter", "", 10)
    pdf.set_text_color(*MUTED)
    pdf.cell(0, 6, f"{r.label} — généré le {_dt(r.generated_at)}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Chiffres clés : 3 cartes par ligne
    cards = [
        ("Chiffre d'affaires", fcfa(r.sales_amount), f"{pct(r.evolution_amount_pct)} vs période précédente"),
        ("Encaissé", fcfa(r.paid_amount), f"Impayé : {fcfa(r.unpaid_amount)}"),
        ("Ventes", str(r.sales_count), f"Panier moyen : {fcfa(r.average_basket)}"),
        ("Articles vendus", str(r.items_sold), f"Annulées : {r.cancelled_count} ({fcfa(r.cancelled_amount)})"),
        ("Valeur du stock", fcfa(r.stock_value_sale), f"au prix d'achat : {fcfa(r.stock_value_purchase)}"),
        ("Alertes stock", f"{r.out_of_stock_count} rupture(s)", f"{r.low_stock_count} en stock bas · {r.products_count} produits"),
    ]
    cw, ch, gap = (full - 8) / 3, 22, 4
    y0 = pdf.get_y()
    for i, (title, value, sub) in enumerate(cards):
        x = pdf.l_margin + (i % 3) * (cw + gap)
        y = y0 + (i // 3) * (ch + gap)
        pdf.set_fill_color(244, 246, 250)
        pdf.rect(x, y, cw, ch, style="F")
        pdf.set_xy(x + 3, y + 2.5)
        pdf.set_font("Inter", "", 8)
        pdf.set_text_color(*MUTED)
        pdf.cell(cw - 6, 4, title)
        pdf.set_xy(x + 3, y + 7.5)
        pdf.set_font("Inter", "B", 12)
        pdf.set_text_color(*(EMERALD if i == 0 else NAVY))
        pdf.cell(cw - 6, 6, value)
        pdf.set_xy(x + 3, y + 14.5)
        pdf.set_font("Inter", "", 7.5)
        pdf.set_text_color(*MUTED)
        pdf.cell(cw - 6, 4, sub)
    pdf.set_xy(pdf.l_margin, y0 + ((len(cards) + 2) // 3) * (ch + gap))

    pdf.section("Ventes par jour")
    pdf.table(["Jour", "Ventes", "Montant"], [[d["label"], str(d["count"]), fcfa(d["amount"])] for d in r.days],
              [full * 0.5, full * 0.2, full * 0.3], ["L", "R", "R"])

    pdf.section("Produits les plus vendus")
    pdf.table(["#", "Produit", "Quantité", "Montant", "Part"],
              [[str(p["rank"]), p["name"][:48], str(p["quantity"]), fcfa(p["amount"]), f"{p['share'] * 100:.0f} %"] for p in r.top_products],
              [full * 0.07, full * 0.45, full * 0.13, full * 0.23, full * 0.12], ["L", "L", "R", "R", "R"])

    pdf.section("Moyens de paiement")
    pdf.table(["Moyen", "Ventes", "Montant"], [[p["label"], str(p["count"]), fcfa(p["amount"])] for p in r.payment_methods],
              [full * 0.5, full * 0.2, full * 0.3], ["L", "R", "R"])

    pdf.section("Vendeurs")
    pdf.table(["Vendeur", "Ventes", "Montant"], [[s["name"], str(s["count"]), fcfa(s["amount"])] for s in r.sellers],
              [full * 0.5, full * 0.2, full * 0.3], ["L", "R", "R"])

    pdf.section("Mouvements de stock")
    pdf.table(["Type", "Nombre", "Quantité"], [[m["label"], str(m["count"]), f"{m['quantity']:+d}"] for m in r.movements],
              [full * 0.5, full * 0.2, full * 0.3], ["L", "R", "R"])

    pdf.ln(4)
    pdf.set_font("Inter", "", 7.5)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(0, 4, "Chiffre d'affaires : ventes validées uniquement (les ventes annulées sont comptées à part). "
                         "GestStock n'encaisse aucun paiement : les moyens de paiement sont ceux notés à la vente. "
                         "Le détail de chaque vente est dans l'export Excel.")
    return bytes(pdf.output())
