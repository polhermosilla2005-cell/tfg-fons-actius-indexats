"""Informe personal en PDF amb els resultats de la simulació."""
from __future__ import annotations

import io
import re
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from fpdf import FPDF  # noqa: E402

import cartera as k  # noqa: E402

FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
VERD = (15, 118, 110)
NIT = (11, 37, 64)
GRIS = (107, 124, 134)
COLORS_MPL = {"jo": "#0f766e", "menys": "#3b82c4", "mes": "#e2725b"}


def _net(t: str) -> str:
    """Treu el format markdown i els emojis (la font del PDF no els té)."""
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub("[\U0001F000-\U0001FFFF\u2139\u2600-\u27BF\uFE0F]", "", t)
    return t.replace("−", "-").strip()


def _grafic(x, perfil) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    j = k.NOMS_PERFILS.index(perfil)
    for p in x["perfils"]:
        i = k.NOMS_PERFILS.index(p)
        col = COLORS_MPL["jo" if i == j else ("menys" if i < j else "mes")]
        s = x["res"][p]["sim"]
        ax.plot(s.index, s["capital"], color=col, lw=2.4 if p == perfil else 1.4, label=f"Cartera {k.FEM[p]}")
    s = x["res"][perfil]["sim"]
    ax.plot(s.index, s["aportat"], color="#9aa5b1", ls=":", lw=1.4, label="Diners aportats")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f} €".replace(",", ".")))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=.3)
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper left")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


class _PDF(FPDF):
    def footer(self):
        self.set_y(-14)
        self.set_font("dv", size=7.5)
        self.set_text_color(*GRIS)
        self.multi_cell(0, 3.6, "Eina educativa elaborada per a un Treball de Fi de Grau (ADE). Resultats calculats "
                        "amb dades reals passades (CNMV, Yahoo Finance, BCE): no garanteixen rendibilitats "
                        f"futures i no són assessorament financer. Pàgina {self.page_no()}.", align="C")


def crear_pdf(nom, perfil, perfil_test, punts, prefs: dict, x: dict, txt: list, rec: list,
              capital: float = 0) -> bytes:
    pdf = _PDF(format="A4")
    pdf.add_font("dv", "", str(FONTS / "DejaVuSans.ttf"))
    pdf.add_font("dv", "B", str(FONTS / "DejaVuSans-Bold.ttf"))
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_margins(16, 16, 16)
    pdf.add_page()
    w = pdf.epw

    # capçalera
    pdf.set_fill_color(*NIT)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_fill_color(*VERD)
    pdf.rect(0, 34, 210, 1.6, "F")
    pdf.set_xy(16, 9)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("dv", "B", 17)
    pdf.cell(0, 8, "Informe de simulació d'inversió", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("dv", "", 10)
    pdf.cell(0, 6, f"{nom} · {date.today():%d/%m/%Y}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(42)
    pdf.set_text_color(29, 43, 54)

    def titol(t):
        pdf.ln(2)
        pdf.set_font("dv", "B", 12)
        pdf.set_text_color(*VERD)
        pdf.cell(0, 7, t, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(29, 43, 54)
        pdf.set_font("dv", "", 9.5)

    # perfil i preferències
    titol("1. El teu perfil i les teves preferències")
    linia = f"Perfil segons el qüestionari: {perfil_test.lower()} ({punts} punts de 20)."
    if perfil != perfil_test:
        linia += f" Has triat simular amb el perfil {perfil.lower()}."
    pdf.multi_cell(0, 5, linia, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    for clau, val in prefs.items():
        pdf.set_font("dv", "B", 9.5)
        pdf.cell(42, 5.2, clau)
        pdf.set_font("dv", "", 9.5)
        pdf.cell(0, 5.2, str(val), new_x="LMARGIN", new_y="NEXT")

    # taula comparativa
    titol("2. Comparació de carteres")
    files = [("Renda variable", lambda r, p: f"{k.PERFILS[p]['rv']:.0%}"),
             ("Capital final", lambda r, p: k.eur(r["final"])),
             ("Total aportat", lambda r, p: k.eur(r["aportat"])),
             ("Rendibilitat neta anual", lambda r, p: k.pct(r["ind"]["Rendibilitat anualitzada"])),
             ("Volatilitat", lambda r, p: k.pct(r["ind"]["Volatilitat"])),
             ("Pitjor caiguda", lambda r, p: k.pct(r["ind"]["Màxim drawdown"])),
             ("Ràtio de Sharpe", lambda r, p: f"{r['ind']['Sharpe']:.2f}".replace(".", ",")),
             ("TER mitjà", lambda r, p: f"{r['ter']:.2f} %".replace(".", ",")),
             ("Costos aproximats", lambda r, p: k.eur(r["cost"]))]
    c0 = 50
    cw = (w - c0) / len(x["perfils"])
    pdf.set_font("dv", "B", 9)
    pdf.set_fill_color(234, 242, 243)
    pdf.cell(c0, 7, "", fill=True)
    for p in x["perfils"]:
        pdf.cell(cw, 7, f"{p}{' (tu)' if p == perfil else ''}", align="C", fill=True)
    pdf.ln()
    for i, (etq, f) in enumerate(files):
        pdf.set_font("dv", "", 9)
        fill = i % 2 == 1
        pdf.set_fill_color(247, 250, 250)
        pdf.cell(c0, 6, etq, fill=fill)
        for p in x["perfils"]:
            pdf.set_font("dv", "B" if p == perfil else "", 9)
            pdf.cell(cw, 6, f(x["res"][p], p), align="C", fill=fill)
        pdf.ln()

    # gràfic
    titol("3. Evolució del capital")
    pdf.image(_grafic(x, perfil), w=w)

    # conclusions
    titol("4. Conclusions")
    for t in txt:
        pdf.multi_cell(0, 5, "•  " + _net(t), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(0.8)
    titol("5. Recomanació")
    for t in rec:
        pdf.multi_cell(0, 5, "•  " + _net(t), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(0.8)

    # composició exacta de cada cartera
    carteres = [(p, x["carts"][p], x["res"][p]) for p in x["perfils"]]
    if x.get("alt") is not None and "cart" in x["alt"]:
        carteres.append((f"{perfil} només amb ETF", x["alt"]["cart"], x["alt"]))
    pdf.add_page()
    titol("6. Composició exacta de cada cartera")
    pdf.set_font("dv", "", 8.5)
    pdf.set_text_color(*GRIS)
    pdf.multi_cell(0, 4.2, "Pes de cada producte, diners invertits el primer dia (capital inicial), valor al final "
                   "del període i rendibilitat anual del producte. Les aportacions periòdiques es reparteixen "
                   "amb els mateixos pesos.", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(29, 43, 54)
    amples = [w - 100, 27, 13, 13, 23, 24]
    for nom_c, cart, r in carteres:
        comp = k.composicio(cart, r, capital)
        if pdf.get_y() > 240:
            pdf.add_page()
        pdf.ln(2)
        pdf.set_font("dv", "B", 10)
        pdf.set_text_color(*NIT)
        etq = nom_c if "ETF" in nom_c else f"Cartera {k.FEM[nom_c]}{' (la teva)' if nom_c == perfil else ''}"
        pdf.cell(0, 6, f"{etq} · capital final {k.eur(r['final'])}", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(29, 43, 54)
        pdf.set_font("dv", "B", 7.5)
        pdf.set_fill_color(234, 242, 243)
        for a, h in zip(amples, ["Producte", "ISIN", "TER", "Pes", "Invertit inici", "Valor final"]):
            pdf.cell(a, 5.5, h, fill=True, align="L" if h in ("Producte", "ISIN") else "R")
        pdf.ln()
        for _, f in comp.iterrows():
            pdf.set_font("dv", "", 7.5)
            nom_f = f["nom_mostra"] if len(f["nom_mostra"]) <= 52 else f["nom_mostra"][:50] + "…"
            vals = [nom_f, f["isin"], f"{f['ter']:.2f} %".replace(".", ","), k.pct(f["pes"]),
                    k.eur(f["inicial"]), k.eur(f["final"])]
            for a, v, al in zip(amples, vals, "LLRRRR"):
                pdf.cell(a, 4.8, v, align=al)
            pdf.ln()
            if not f["que_passa"].startswith("Es manté"):
                pdf.set_font("dv", "", 7)
                pdf.set_text_color(180, 83, 9)
                pdf.cell(0, 4, "     " + f["que_passa"], new_x="LMARGIN", new_y="NEXT")
                pdf.set_text_color(29, 43, 54)
    pdf.ln(2)
    pdf.set_font("dv", "", 8)
    pdf.set_text_color(*GRIS)
    pdf.multi_cell(0, 4, "Metodologia: els fons es trien amb la informació disponible a la data d'inici. "
                   "Pes igual dins de cada bloc i reequilibri mensual. Si un fons desapareix, els diners passen "
                   "a l'ETF de referència del seu bloc. Sharpe calculat amb l'Euribor a 3 mesos.")
    return bytes(pdf.output())
