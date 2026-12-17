# Fons actius o indexats? · Prototip de l'eina del TFG

Aplicació interactiva (Python + Streamlit) que, a partir de les dades de l'usuari,
construeix carteres de fons i ETF, les simula amb dades reals 2016-2025, en calcula
els indicadors i n'interpreta els resultats amb regles fixes.

Eina educativa: no és assessorament financer.

## Què fa

| Pestanya | Contingut |
|---|---|
| **La meva cartera** | L'usuari entra capital inicial, aportació i periodicitat, perfil de risc, nombre de fons, tipus de producte (només fons / només ETF / barreja), criteri de selecció i any d'inici. L'eina prepara la cartera del perfil, una de més arriscada i una de menys, i en mostra capital final, rendibilitat neta, volatilitat, Sharpe, màxim drawdown, TER i costos, amb gràfics, interpretació i recomanació. |
| **Recerca (H1-H3)** | Fons actius de la CNMV (Renda Variable Internacional, inclosos els desapareguts) contra l'ETF MSCI World: H1 rendibilitat neta, H2 relació TER-rendibilitat, H3 experiment de selecció (observació 2016-2020, comprovació 2021-2025). |
| **Validació** | Proves amb resposta coneguda i comparació amb els resultats del pilot en Excel. |
| **Base de dades** | Mida de la base, fonts i cercador de fons. |

## Dades

- **CNMV**: fitxers oberts mensuals (12/2015 – 12/2025). Valor liquidatiu de final de mes, vocació inversora,
  tipus de fons, comissions, TER i patrimoni de 5.035 classes de fons, incloses les 2.082 que desapareixen.
- **Yahoo Finance**: preus mensuals ajustats per dividends de 7 ETF UCITS en euros.
- **BCE**: Euribor 3M mensual, com a tipus sense risc (del pilot).

## Regles principals

- La cartera es tria amb la informació disponible a la data d'inici (sense mirar el futur).
- Pes igual dins de cada bloc; el perfil fixa el % de renda variable (20 / 40 / 60 / 80 / 100 %).
- Si un fons desapareix, els diners es traspassen a l'ETF de referència del seu bloc.
- Una sola classe per fons (la de més patrimoni); patrimoni mínim de 20 M€; es descarten sèries amb salts > 40 % en un mes.
- La interpretació i la recomanació surten de regles fixes aplicades als indicadors (no de text generat amb IA).

## Com executar-la

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

Per regenerar les dades (cal descarregar abans els ZIP mensuals de la CNMV en una carpeta):

```bash
.venv/bin/python etl_cnmv.py <carpeta_zip>
.venv/bin/python etl_etf.py
.venv/bin/python validacio.py
```

## Fitxers

- `app.py`: interfície.
- `calculs.py`: fórmules (rendibilitat anualitzada, volatilitat, Sharpe, drawdown, simulació).
- `cartera.py`: univers de fons, construcció de carteres, interpretació i recomanació.
- `recerca.py`: hipòtesis H1-H3.
- `validacio.py`: proves.
- `etl_cnmv.py`, `etl_etf.py`, `dades.py`: preparació i càrrega de dades.
