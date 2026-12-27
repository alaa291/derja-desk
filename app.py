
import json
import os
import sqlite3
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()

TYPES = ["Maintenance", "Réclamation", "Commande", "À vérifier"]
URGENCES = ["Haute", "Moyenne", "Basse"]
LANGUES = {"Français": "français", "English": "anglais", "العربية": "arabe"}
MODELES = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"]

db = sqlite3.connect(Path(__file__).with_name("tickets.db"))
db.execute("CREATE TABLE IF NOT EXISTS tickets_v2 "
           "(message TEXT, type TEXT, urgence TEXT, resume TEXT, reponse TEXT)")


def analyser(message, langue):
    consigne = f"""Analyse le message d'un client, écrit dans n'importe quelle langue ou en derja tunisienne.
Réponds en JSON avec :
"type": une valeur parmi {TYPES},
"urgence": une valeur parmi {URGENCES},
"resume": une phrase courte en {langue},
"reponse": la réponse au client.

Règles pour "reponse" :
- Même langue et même écriture que le message (derja latine, derja arabe, français, anglais).
- En derja : parler tunisien naturel et simple, pas d'arabe littéraire ni de dialecte d'un autre pays.
- 2 ou 3 phrases courtes : saluer, montrer qu'on a compris le problème précis, demander l'information qui manque.
- Ne rien promettre (ni délai, ni remboursement) et ne rien inventer.

Exemple en derja latine :
Message : el commande mte3i ma wsletch
Réponse : Aslema, sam7ouna 3al ta3til. Tnajem tab3athelna numéro mta3 el commande bech nthabtou fiha?

Message : {message}"""
    client = genai.Client()
    for modele in MODELES:
        try:
            r = client.models.generate_content(
                model=modele,
                contents=consigne,
                config={"response_mime_type": "application/json"},
            )
            return json.loads(r.text)
        except Exception:
            if modele == MODELES[-1]:
                raise


mdp = os.getenv("APP_PASSWORD")
if mdp and st.text_input("Mot de passe", type="password") != mdp:
    st.stop()

st.title("💬 Derja Desk")
langue = st.selectbox("Langue du résumé", list(LANGUES))
message = st.text_area("Message", placeholder="ex: el frigo wa9ef")

if st.button("Analyser") and message.strip():
    try:
        st.session_state.res = {**analyser(message, LANGUES[langue]), "message": message}
    except Exception as e:
        st.session_state.pop("res", None)
        st.error(f"Erreur : {e}")

if "res" in st.session_state:
    res = st.session_state.res
    type_ = st.selectbox("Type", TYPES,
                         index=TYPES.index(res["type"]) if res.get("type") in TYPES else 3)
    urgence = st.selectbox("Urgence", URGENCES,
                           index=URGENCES.index(res["urgence"]) if res.get("urgence") in URGENCES else 1)
    st.write(res.get("resume", ""))
    reponse = st.text_area("Réponse proposée", res.get("reponse", ""))
    if st.button("Valider et enregistrer"):
        db.execute("INSERT INTO tickets_v2 VALUES (?, ?, ?, ?, ?)",
                   (res["message"], type_, urgence, res.get("resume", ""), reponse))
        db.commit()
        del st.session_state.res
        st.rerun()

rows = db.execute("SELECT type, urgence, message, resume, reponse FROM tickets_v2").fetchall()
if rows:
    st.subheader("Tickets")
    for col, t in zip(st.columns(4), TYPES):
        col.metric(t, sum(r[0] == t for r in rows))
    rows.sort(key=lambda r: URGENCES.index(r[1]))
    st.dataframe([dict(zip(["type", "urgence", "message", "résumé", "réponse"], r)) for r in rows])
    