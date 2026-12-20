"""
Enviament de l'informe per correu (SMTP).

Només s'activa si l'app té configurats els "secrets" de Streamlit, per exemple:

    [smtp]
    host = "smtp.gmail.com"
    port = 465
    usuari = "compte@gmail.com"
    contrasenya = "contrasenya d'aplicació"
    remitent = "Simulador TFG <compte@gmail.com>"

Les credencials no es guarden mai al codi ni a GitHub.
"""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage

import streamlit as st


def _config():
    try:
        return st.secrets["smtp"]
    except Exception:
        return None


def configurat() -> bool:
    return _config() is not None


def enviar(desti: str, nom: str, pdf: bytes):
    c = _config()
    m = EmailMessage()
    m["Subject"] = "El teu informe de simulació d'inversió"
    m["From"] = c.get("remitent", c["usuari"])
    m["To"] = desti
    m.set_content(f"Hola {nom},\n\nT'adjuntem l'informe amb els resultats de la simulació que has fet.\n\n"
                  "Recorda que és una eina educativa: els resultats són històrics i no són assessorament "
                  "financer.\n\nSimulador de carteres · TFG")
    m.add_attachment(pdf, maintype="application", subtype="pdf", filename="informe_inversio.pdf")
    with smtplib.SMTP_SSL(c["host"], int(c.get("port", 465)), context=ssl.create_default_context()) as s:
        s.login(c["usuari"], c["contrasenya"])
        s.send_message(m)
