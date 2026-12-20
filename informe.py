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
VERD = (31, 111, 120)
GRIS = (107, 124, 134)
COLORS_MPL = {"jo": "#1f6f78", "menys": "#6aa9c8", "mes": "#e07a5f"}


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


def crear_pdf(nom, perfil, perfil_test, punts, prefs: dict, x: dict, txt: list, rec: list) -> bytes:
    pdf = _PDF(format="A4")
    pdf.add_font("dv", "", str(FONTS / "DejaVuSans.ttf"))
    pdf.add_font("dv", "B", str(FONTS / "DejaVuSans-Bold.ttf"))
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_margins(16, 16, 16)
    pdf.add_page()
    w = pdf.epw

    # capçalera
    pdf.set_fill_color(*VERD)
    pdf.rect(0, 0, 210, 34, "F")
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

    # composició
    titol(f"6. Composició de la teva cartera ({perfil.lower()})")
    cart = x["carts"][perfil]
    pdf.set_font("dv", "B", 8.5)
    pdf.set_fill_color(234, 242, 243)
    amples = [w - 78, 26, 16, 22, 14]
    for a, h in zip(amples, ["Fons", "Tipus", "TER", "Estat", "Pes"]):
        pdf.cell(a, 6, h, fill=True)
    pdf.ln()
    pdf.set_font("dv", "", 8.5)
    for _, f in cart.iterrows():
        nom_f = f["nom_mostra"] if len(f["nom_mostra"]) <= 62 else f["nom_mostra"][:60] + "…"
        estat = "Viu" if f["estat"] == "Viu" else "Desaparegut"
        for a, v in zip(amples, [nom_f, f["tipus"], f"{f['ter']:.2f} %".replace(".", ","), estat,
                                 f"{f['pes'] * 100:.1f} %".replace(".", ",")]):
            pdf.cell(a, 5.5, v)
        pdf.ln()
    pdf.ln(2)
    pdf.set_font("dv", "", 8)
    pdf.set_text_color(*GRIS)
    pdf.multi_cell(0, 4, "Metodologia: els fons es trien amb la informació disponible a la data d'inici. "
                   "Pes igual dins de cada bloc i reequilibri mensual. Si un fons desapareix, els diners passen "
                   "a l'ETF de referència del seu bloc. Sharpe calculat amb l'Euribor a 3 mesos.")
    return bytes(pdf.output())
