"""
Construcció de carteres segons el perfil de l'inversor i regles d'interpretació.

Tot es decideix amb informació disponible a la data d'inici (sense mirar el futur):
vocació, TER i patrimoni del trimestre anterior, i rendibilitat passada fins a aquella data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import calculs as c
from dades import RF, RV

# % de renda variable i caiguda màxima que cada perfil hauria d'estar disposat a acceptar
PERFILS = {
    "Conservador": {"rv": 0.20, "caiguda_tolerada": -0.10},
    "Moderat": {"rv": 0.40, "caiguda_tolerada": -0.15},
    "Equilibrat": {"rv": 0.60, "caiguda_tolerada": -0.25},
    "Dinàmic": {"rv": 0.80, "caiguda_tolerada": -0.35},
    "Agressiu": {"rv": 1.00, "caiguda_tolerada": -0.50},
}
NOMS_PERFILS = list(PERFILS)
FEM = {"Conservador": "conservadora", "Moderat": "moderada", "Equilibrat": "equilibrada",
       "Dinàmic": "dinàmica", "Agressiu": "agressiva"}  # "la cartera moderada"
PATRIMONI_MINIM = 20e6  # € : deixa fora fons molt petits
SALT_EXTREM = 0.40
TER_MIN_FONS, TER_MAX_FONS = 0.15, 5.0  # % anual  # rendibilitat mensual > 40 % en valor absolut = dada sospitosa


def rendiments_tots(d) -> pd.DataFrame:
    """Rendibilitats mensuals de tots els fons CNMV i ETF, en una sola taula."""
    vl = pd.concat([d["vl"], d["etf"], d["int_vl"]], axis=1)
    return c.rendiments(vl).iloc[1:]


# On vol invertir l'usuari: vocacions CNMV acceptades a cada bloc
AMBITS = {
    "Zona euro (inclou Espanya)": {"rv": ["Renta Variable Euro"],
                                   "rf": ["Renta Fija Euro", "Monetario", "Monetario a corto plazo"]},
    "Internacional": {"rv": ["Renta Variable Internacional"],
                      "rf": ["Renta Fija Internacional", "Renta Fija Euro"]},
    "Tots dos": {"rv": RV, "rf": RF},
}


COLS = ["isin", "isin_real", "nom_mostra", "gestora", "vocacio", "tipus", "ter", "patrimoni", "estat", "grup", "clau_index"]

# Diversificació dels ETF: zona que cobreix l'índex (i, per a la renda fixa, el tipus de bons)
ZONES = [("Món", r"world|acwi|all.?world|global|international"),
         ("Emergents", r"emerging|\bem\b|china|india|brazil|latin|frontier|gcc|saudi|mexico"),
         ("Àsia i Japó", r"japan|topix|nikkei|asia|pacific|korea|taiwan|australia"),
         ("Zona euro", r"euro stoxx|eurostoxx|\bemu\b|eurozone|euro area|euroland|dax|cac 40|ibex|mib|"
                       r"german|france|italy|spain|eurogov|\batx\b|austria|netherlands|belgi|finland|portugal|ireland"),
         ("EUA", r"\busa?\b|u\.s\.|s&p 500|s&p500|america|nasdaq|russell|\bus\b"),
         ("Europa", r"europe|european|stoxx 600|\buk\b|ftse 100|swiss|switzerland|nordic"),
         ("Zona euro", r"\beuro\b|€|\beur\b")]
TIPUS_BONS = [("inflació", r"inflation|linker|tips"), ("alt rendiment", r"high yield|\bhy\b"),
              ("corporatius", r"corp|credit"), ("curt termini", r"0-1|1-3|short|ultrashort|cash|overnight|money"),
              ("governs", r"gov|treasur|sovereign|bund|gilt")]


def _grup(nom: str, index: str, vocacio: str) -> str:
    import re
    t = f"{nom} {index}".lower()
    zona = next((z for z, p in ZONES if re.search(p, t)), "Altres")
    if vocacio.startswith("Renta Variable"):
        return zona
    tb = next((b for b, p in TIPUS_BONS if re.search(p, t)), "agregat")
    return f"{zona} · {tb}"


def _clau_index(nom: str, index) -> str:
    import re
    if isinstance(index, str) and index.strip():
        return index.strip().lower()
    return re.sub(r"\b(acc|dist|dis|ucits|etf|eur|usd|hedged|\(.*?\)|\d?c|\d?d)\b", "", nom.lower()).strip()


def univers(d, r_tots: pd.DataFrame, t0: pd.Timestamp, producte: str,
            ambit: str = "Tots dos") -> pd.DataFrame:
    """Fons candidats a la data t0, amb la informació coneguda en aquell moment."""
    voc = AMBITS[ambit]["rv"] + AMBITS[ambit]["rf"]
    files = []
    if producte in ("Només fons", "Barreja"):
        trim = d["trim"][d["trim"]["data"] <= t0].sort_values("data")
        trim = trim.drop_duplicates("isin", keep="last")
        trim = trim[(trim["data"] > t0 - pd.DateOffset(months=6))]  # informació recent
        f = d["fons"][["isin", "nom", "compartiment", "classe", "gestora", "ultim_mes", "desaparegut"]]
        u = trim.merge(f, on="isin")
        # TER creïble: per sota del 0,15 % un fons no cotitzat sol ser una dada incompleta o un període
        # especial (p. ex. un antic garantit sense comissions); per sobre del 5 %, un error de la dada
        u = u[u["vocacio"].isin(voc) & (u["divisa"] == "EUR") & (u["patrimoni"] >= PATRIMONI_MINIM)
              & u["ter"].between(TER_MIN_FONS, TER_MAX_FONS)]
        # ha de tenir valor liquidatiu a t0
        vl_t0 = d["vl"].loc[t0]
        u = u[u["isin"].map(vl_t0).notna()]
        # control de qualitat: sense salts extrems
        salts = r_tots[u["isin"]].abs().max() > SALT_EXTREM
        u = u[~u["isin"].map(salts)]
        # una sola classe per fons: la de més patrimoni
        u = u.sort_values("patrimoni", ascending=False).drop_duplicates(["nom", "compartiment"])
        u["tipus"] = np.where(u["clase_fondo"].str.contains("replica", case=False, na=False),
                              "Fons indexat", "Fons actiu")
        u["nom_mostra"] = np.where(u["compartiment"].str.upper().str.startswith("COMPARTIMENTO 0")
                                   | (u["compartiment"] == u["nom"]),
                                   u["nom"], u["nom"] + " – " + u["compartiment"])
        u["estat"] = np.where(u["desaparegut"], "Desaparegut " + u["ultim_mes"].dt.strftime("%m/%Y"), "Viu")
        u["isin_real"] = u["isin"]
        u["grup"] = u["clau_index"] = u["isin"]  # els fons no es dupliquen entre ells
        files.append(u[COLS])
        # fons internacionals (Luxemburg): només si tenen valor a t0 i TER conegut
        fi = d["int_fons"]
        if len(fi):
            fi = fi[fi["isin"].map(d["int_vl"].loc[t0]).notna() & fi["vocacio"].isin(voc)
                    & fi["ter"].between(TER_MIN_FONS, TER_MAX_FONS)].copy()
            if len(fi):
                fi = fi[~fi["isin"].map(r_tots[fi["isin"]].abs().max() > SALT_EXTREM).astype(bool)]
        if len(fi):
            fi["isin_real"], fi["nom_mostra"], fi["estat"] = fi["isin"], fi["nom"].str.title(), "Viu"
            fi["gestora"] = fi["gestora"].str.title() + " · " + fi["pais"]
            fi["patrimoni"] = np.nan
            fi["grup"] = fi["clau_index"] = fi["isin"]
            files.append(fi[COLS])
    if producte in ("Només ETF", "Barreja"):
        e = d["etf_fons"].copy()
        e = e[e["isin"].map(d["etf"].loc[t0]).notna() & e["vocacio"].isin(voc) & (e["ter"] > 0)]
        e = e[~e["isin"].map(r_tots[e["isin"]].abs().max() > SALT_EXTREM)]  # preus amb errors
        e["nom_mostra"], e["estat"] = e["nom"], "Viu"
        idx = e["index"] if "index" in e else pd.Series("", index=e.index)
        e["grup"] = [_grup(n, str(i) if isinstance(i, str) else "", v) for n, i, v in zip(e["nom"], idx, e["vocacio"])]
        e["clau_index"] = [_clau_index(n, i) for n, i in zip(e["nom"], idx)]
        e["patrimoni"] = np.nan
        if d.get("etf_aum") is not None:  # patrimoni a l'últim desembre conegut a t0
            a = d["etf_aum"][d["etf_aum"]["data"] <= t0]
            a = a[a["data"] == a["data"].max()].set_index("isin_real")["patrimoni"]
            e["patrimoni"] = e["isin_real"].map(a)
        files.append(e[COLS])
    u = pd.concat(files, ignore_index=True)
    u["bloc"] = np.where(u["vocacio"].isin(RV), "Renda variable", "Renda fixa")
    # rendibilitat dels 12 mesos anteriors a t0 (si n'hi ha)
    passat = r_tots.loc[t0 - pd.DateOffset(months=12) + pd.offsets.MonthEnd(0):t0]
    if len(passat) >= 12:
        u["rend_12m"] = u["isin"].map((1 + passat).prod(min_count=12) - 1)
    else:
        u["rend_12m"] = np.nan
    return u


CRITERIS = {
    "Cost més baix (TER)": ("ter", True),
    "Fons més grans (patrimoni)": ("patrimoni", False),
    "Millor rendibilitat dels últims 12 mesos": ("rend_12m", False),
}


def _tria(cand: pd.DataFrame, n: int, criteri: str, barreja: bool) -> pd.DataFrame:
    col, asc = CRITERIS[criteri]
    if col == "patrimoni":  # els ETF no tenen patrimoni a la base: queden al final
        cand = cand.assign(patrimoni=cand["patrimoni"].fillna(-1))
    # empat (mateix valor): desempata per ISIN, perquè el resultat sigui sempre el mateix
    cand = cand.dropna(subset=[col]).sort_values([col, "isin"], ascending=[asc, True], kind="mergesort")
    cand = cand.drop_duplicates("clau_index")  # un sol producte per índex (classes Acc/Dist, etc.)
    if not barreja:
        return _diversa(cand, n)
    # barreja: meitat fons i meitat ETF, alternant
    es_etf = cand["tipus"].str.startswith("ETF")
    fons, etf = cand[~es_etf], cand[es_etf]
    n_etf = min(len(etf), n // 2)
    return pd.concat([_diversa(etf, n_etf), fons.head(n - n_etf)])


def _diversa(cand: pd.DataFrame, n: int) -> pd.DataFrame:
    """Primer el millor de cada grup (zona/tipus); si en falten, els següents millors."""
    primers = cand.drop_duplicates("grup").head(n)
    if len(primers) < n:
        primers = pd.concat([primers, cand.drop(primers.index).head(n - len(primers))])
    return primers.loc[[i for i in cand.index if i in primers.index]]


def construir(u: pd.DataFrame, perfil: str, n_fons: int, criteri: str, producte: str) -> pd.DataFrame:
    """Tria els fons i en calcula el pes. Pes igual dins de cada bloc."""
    w_rv = PERFILS[perfil]["rv"]
    if w_rv in (0, 1):
        n_rv = n_fons if w_rv == 1 else 0
    else:
        n_rv = min(max(1, round(n_fons * w_rv)), n_fons - 1)
    trossos = []
    for bloc, n, w in [("Renda variable", n_rv, w_rv), ("Renda fixa", n_fons - n_rv, 1 - w_rv)]:
        if n == 0 or w == 0:
            continue
        t = _tria(u[u["bloc"] == bloc], n, criteri, producte == "Barreja")
        if len(t):
            trossos.append(t.assign(pes=w / len(t)))
    if not trossos:
        raise ValueError("No hi ha cap fons que compleixi aquestes condicions.")
    cart = pd.concat(trossos)
    cart["pes"] = cart["pes"] / cart["pes"].sum()
    return cart


# On van els diners si un fons desapareix: l'ETF de referència del mateix bloc
ETF_REFUGI = {"Renda variable": "IWDA.AS", "Renda fixa": "IEAG.AS"}
NOM_REFUGI = {"Renda variable": "iShares Core MSCI World", "Renda fixa": "iShares Core € Aggregate Bond"}


def avaluar(cart, r_tots, rf, inici, capital, aportacio, cada):
    rr = r_tots.loc[inici:, cart["isin"]].copy()
    for isin, bloc in zip(cart["isin"], cart["bloc"]):
        # després de desaparèixer (o si falta algun mes), es fa servir l'ETF del bloc
        rr[isin] = rr[isin].fillna(r_tots.loc[inici:, ETF_REFUGI[bloc]])
    r = c.rend_cartera(rr, cart.set_index("isin")["pes"])
    rend_fons = {i: c.rend_anualitzada(rr[i].dropna()) for i in rr.columns}
    ind = c.indicadors(r, rf)
    sim = c.simular(r, capital, aportacio, cada)
    ter = float((cart["ter"] * cart["pes"]).sum())
    # cost aproximat: TER aplicat cada mes sobre el capital invertit
    cost = float((sim["capital"].shift(1).dropna() * ter / 100 / 12).sum())
    return {"r": r, "ind": ind, "sim": sim, "ter": ter, "cost": cost, "rend_fons": rend_fons,
            "final": sim["capital"].iloc[-1], "aportat": sim["aportat"].iloc[-1]}


def composicio(cart: pd.DataFrame, res: dict, capital: float) -> pd.DataFrame:
    """
    Composició exacta d'una cartera: cada producte amb el seu ISIN, pes, diners invertits
    al principi i valor al final. Com que la cartera es reequilibra cada mes al pes objectiu,
    el valor final de cada posició és el seu pes per el capital final.
    """
    t = cart.copy()
    t["codi"] = t["isin"]
    t["isin"] = t["isin_real"].fillna(t["isin"])
    t["inicial"] = t["pes"] * capital
    t["final"] = t["pes"] * res["final"]
    t["rend"] = t["codi"].map(res["rend_fons"])
    t["que_passa"] = np.where(
        t["estat"] == "Viu", "Es manté fins al final",
        t["estat"].str.replace("Desaparegut ", "Desapareix el ", regex=False)
        + " → els diners passen a " + t["bloc"].map(NOM_REFUGI))
    ordre = {"Renda variable": 0, "Renda fixa": 1}
    t = t.sort_values(["bloc", "pes"], key=lambda s: s.map(ordre) if s.name == "bloc" else -s, kind="mergesort")
    return t[["nom_mostra", "isin", "gestora", "tipus", "bloc", "ter", "pes", "inicial", "final", "rend", "que_passa"]]


# ---------- dates i durada ----------

MESOS = ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre",
         "novembre", "desembre"]


def data_text(d) -> str:
    """1 de gener de 2016, 31 d'octubre de 2025..."""
    m = MESOS[d.month - 1]
    return f"{d.day} {'d' + chr(39) if m[0] in 'aeiou' else 'de '}{m} de {d.year}"


def amb_article(d) -> str:
    """'l'1 de gener de 2016' o 'el 31 de desembre de 2025'."""
    return ("l'" if d.day in (1, 11) else "el ") + data_text(d)


def durada(inici, fi) -> str:
    """Temps entre dues dates (ambdues incloses) en anys, mesos i dies."""
    from dateutil.relativedelta import relativedelta
    rd = relativedelta(pd.Timestamp(fi) + pd.Timedelta(days=1), pd.Timestamp(inici))

    def u(n, sing, plur):
        return f"{n} {sing if n == 1 else plur}"
    return f"{u(rd.years, 'any', 'anys')}, {u(rd.months, 'mes', 'mesos')} i {u(rd.days, 'dia', 'dies')}"


def periode(t0) -> dict:
    """Dates reals de la inversió: es compra l'endemà de t0 i es valora a l'últim dia de dades."""
    inici = pd.Timestamp(t0) + pd.Timedelta(days=1)
    fi = pd.Timestamp("2025-12-31")
    return {"inici": inici, "fi": fi, "durada": durada(inici, fi),
            "text": f"Entre {amb_article(inici)} i {amb_article(fi)} ({durada(inici, fi)})",
            "curt": f"{inici:%d/%m/%Y} – {fi:%d/%m/%Y}"}


def perfils_veins(perfil: str) -> list[str]:
    i = NOMS_PERFILS.index(perfil)
    return NOMS_PERFILS[max(0, i - 1): i + 2]


# ---------- interpretació i recomanació (regles fixes, sense IA) ----------

def eur(x):
    return f"{x:,.0f} €".replace(",", ".")


def pct(x, dec=1):
    return f"{x * 100:.{dec}f} %".replace(".", ",")


def interpretar(perfil: str, res: dict, alternativa_etf: dict | None,
                per: dict | None = None) -> tuple[list[str], list[str]]:
    """
    Retorna (interpretació, recomanacions). Cada frase surt d'una regla
    aplicada als indicadors calculats; no hi ha text generat lliurement.
    """
    jo = res[perfil]
    ind = jo["ind"]
    tol = PERFILS[perfil]["caiguda_tolerada"]
    txt, rec = [], []

    guany = jo["final"] - jo["aportat"]
    txt.append((f"{per['text']}, a" if per else "A") + f"mb la cartera **{FEM[perfil]}** hauries aportat {eur(jo['aportat'])} i "
               f"n'hauries acabat tenint {eur(jo['final'])}: un {'guany' if guany >= 0 else 'pèrdua'} "
               f"de {eur(abs(guany))}. La rendibilitat neta va ser del {pct(ind['Rendibilitat anualitzada'])} anual.")
    txt.append(f"El pitjor moment va ser una caiguda del {pct(ind['Màxim drawdown'])} des del màxim. "
               f"Amb 10.000 € invertits, hauries vist el saldo baixar fins a uns "
               f"{eur(10000 * (1 + ind['Màxim drawdown']))}.")

    for altre, r2 in res.items():
        if altre == perfil:
            continue
        dif = r2["ind"]["Rendibilitat anualitzada"] - ind["Rendibilitat anualitzada"]
        mes = PERFILS[altre]["rv"] > PERFILS[perfil]["rv"]
        txt.append(f"La cartera **{FEM[altre]}** ({'més' if mes else 'menys'} arriscada) hauria donat "
                   f"{'+' if dif >= 0 else '−'}{abs(dif) * 100:.1f} punts l'any".replace(".", ",")
                   + f", amb una caiguda màxima del {pct(r2['ind']['Màxim drawdown'])} "
                   f"i un capital final de {eur(r2['final'])}.")

    txt.append(f"Les despeses dels fons (TER mitjà del {jo['ter']:.2f} % anual)".replace(".", ",")
               + f" s'haurien emportat aproximadament {eur(jo['cost'])} durant el període.")

    # Regla 1: risc dins del que tolera el perfil?
    if ind["Màxim drawdown"] < tol:
        rec.append(f"⚠️ La caiguda màxima ({pct(ind['Màxim drawdown'])}) supera el que sol tolerar un perfil "
                   f"{perfil.lower()} ({pct(tol, 0)}). Valora una cartera menys arriscada.")
    else:
        rec.append(f"✅ La caiguda màxima ({pct(ind['Màxim drawdown'])}) entra dins del que tolera un perfil "
                   f"{perfil.lower()} ({pct(tol, 0)}).")
    # Regla 2: la cartera veïna compensa el risc millor (Sharpe)?
    millor = max(res, key=lambda k: res[k]["ind"]["Sharpe"])
    if millor != perfil and res[millor]["ind"]["Sharpe"] - ind["Sharpe"] > 0.10:
        rec.append(f"📊 La cartera {FEM[millor]} va tenir una ràtio de Sharpe més alta "
                   f"({res[millor]['ind']['Sharpe']:.2f} contra {ind['Sharpe']:.2f}): ".replace(".", ",")
                   + "va compensar millor el risc assumit.")
    else:
        rec.append("📊 Entre les tres carteres, la del teu perfil té una relació rendibilitat-risc "
                   "(Sharpe) igual o molt semblant a la millor.")
    # Regla 3: costos
    if alternativa_etf is not None:
        dif = alternativa_etf["final"] - jo["final"]
        if dif > 0:
            rec.append(f"💶 Amb una cartera del mateix perfil feta només amb ETF (TER {alternativa_etf['ter']:.2f} %)".replace(".", ",")
                       + f" hauries acabat amb {eur(dif)} més. Els costos pesen: compara'ls abans d'invertir.")
        else:
            rec.append(f"💶 Tot i tenir costos més alts, la teva selecció va superar l'alternativa amb ETF "
                       f"en {eur(-dif)}. Recorda que això no garanteix que es repeteixi.")
    rec.append("ℹ️ Resultats amb dades passades. No asseguren rendibilitats futures i no són assessorament financer.")
    return txt, rec
