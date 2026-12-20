"""
Qüestionari de perfil de risc (inspirat en el test d'idoneïtat MiFID).
Cada resposta suma d'1 a 4 punts; el total (5-20) assigna un dels cinc perfils.
"""
from __future__ import annotations

PREGUNTES = [
    ("Durant quant de temps penses mantenir la inversió?",
     ["Menys de 2 anys", "Entre 2 i 5 anys", "Entre 5 i 10 anys", "Més de 10 anys"]),
    ("Quin és el teu objectiu principal?",
     ["No perdre diners", "Guanyar una mica més que amb un dipòsit",
      "Fer créixer els estalvis a llarg termini", "Aconseguir la màxima rendibilitat possible"]),
    ("Si en un any la teva inversió perdés un 20 %, què faries?",
     ["Ho vendria tot", "En vendria una part", "Esperaria que es recuperés",
      "Hi invertiria més, aprofitant la baixada"]),
    ("Quina experiència tens invertint?",
     ["Cap", "Comptes d'estalvi i dipòsits", "Fons d'inversió", "Accions, ETF o altres productes"]),
    ("Quina pèrdua en un any podries suportar sense angoixar-te?",
     ["Fins a un 5 %", "Fins a un 10 %", "Fins a un 20 %", "Més d'un 30 %"]),
]

# punts màxims de cada perfil (5 a 20)
TALLS = [(7, "Conservador"), (10, "Moderat"), (13, "Equilibrat"), (16, "Dinàmic"), (20, "Agressiu")]

DESCRIPCIO = {
    "Conservador": "Prioritzes no perdre diners. Acceptes poca rendibilitat a canvi de pocs sotracs.",
    "Moderat": "Vols una mica més de rendibilitat que un dipòsit, amb oscil·lacions petites.",
    "Equilibrat": "Busques un equilibri entre fer créixer els estalvis i controlar les caigudes.",
    "Dinàmic": "Prioritzes el creixement a llarg termini i acceptes caigudes importants.",
    "Agressiu": "Busques la màxima rendibilitat i pots suportar caigudes molt fortes.",
}


def puntuacio(respostes: list[int]) -> int:
    """respostes = índex (0-3) de l'opció triada a cada pregunta."""
    return sum(r + 1 for r in respostes)


def perfil(punts: int) -> str:
    for tall, nom in TALLS:
        if punts <= tall:
            return nom
    return TALLS[-1][1]
