# Fons actius o indexats? · Prototip de l'eina del TFG

Aplicació interactiva (Python + Streamlit) que, a partir de les dades de l'usuari,
construeix carteres de fons i ETF, les simula amb dades reals 2016-2025, en calcula
els indicadors i n'interpreta els resultats amb regles fixes.

Eina educativa: no és assessorament financer.

## Què fa

**Simulador** (recorregut en 4 passos):
1. **Benvinguda**: nom o identificador i correu opcional (només es fan servir durant la sessió; no es guarden).
2. **El teu perfil**: qüestionari de 5 preguntes (inspirat en el test MiFID) que assigna un perfil de risc.
3. **Preferències**: capital, aportació i periodicitat, àmbit geogràfic (zona euro / internacional), tipus de producte
   (fons / ETF / barreja), nombre de fons, criteri de selecció i any d'inici.
4. **Resultats**: la cartera del perfil, una de més arriscada i una de menys, amb rendibilitat neta, volatilitat,
   pitjor caiguda, Sharpe, TER i costos en euros; gràfics; conclusions i recomanació amb regles fixes;
   **informe en PDF** descarregable (i enviament per correu si s'hi configura un servidor SMTP).

**Actius o indexats? (recerca)**: hipòtesis H1-H3 amb tots els fons de Renda Variable Internacional de la CNMV.

**Dades i metodologia**: fonts, fórmules i cercador de fons.

La validació contra el pilot en Excel es fa amb `validacio.py` (fora de l'app).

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

- `app.py`: navegació entre pàgines.
- `pag_simulador.py`, `pag_recerca.py`, `pag_dades.py`: pàgines.
- `questionari.py`: qüestionari de perfil de risc.
- `informe.py`: informe en PDF. `correu.py`: enviament per correu (opcional).
- `ui.py`: estil visual i elements compartits.
- `calculs.py`: fórmules (rendibilitat anualitzada, volatilitat, Sharpe, drawdown, simulació).
- `cartera.py`: univers de fons, construcció de carteres, interpretació i recomanació.
- `recerca.py`: hipòtesis H1-H3.
- `validacio.py`: proves.
- `etl_cnmv.py`, `etl_etf.py`, `dades.py`: preparació i càrrega de dades.
