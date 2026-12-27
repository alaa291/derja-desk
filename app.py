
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

STYLE = """
<style>
.stApp {background: linear-gradient(135deg, #FFE3EC, #E5DBFF, #D0EBFF, #D3F9D8);}
[data-testid="stHeader"] {background: transparent;}
h1 {background: linear-gradient(90deg, #7C3AED, #DB2777, #F97316);
    color: white !important; padding: 20px !important;
    border-radius: 18px; text-align: center;}
.stButton button {background: linear-gradient(90deg, #7C3AED, #DB2777);
    color: white; border: none; border-radius: 12px; font-weight: bold;}
.stButton button:hover {color: white; transform: scale(1.05);}
[data-testid="stMetric"] {background: white; padding: 12px;
    border-radius: 14px; border-top: 6px solid #7C3AED;}
</style>
"""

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
- Même langue et même écriture que le message.
- En derja : parler tunisien naturel et simple, pas d'arabe littéraire.
- 2 ou 3 phrases courtes : saluer, montrer qu'on a compris, demander l'information qui manque.
- Ne rien promettre et ne rien inventer.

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


st.markdown(STYLE, unsafe_allow_html=True)

mdp = os.getenv("APP_PASSWORD")
if mdp and st.text_input("Mot de passe", type="password") != mdp:
    st.stop()

st.title("💬 Derja Desk")
langue = st.selectbox("Langue du résumé", list(LANGUES))
message = st.text_area("Message", placeholder="ex: el frigo wa9ef")

if st.button("✨ Analyser") and message.strip():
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
    st.info(res.get("resume", ""))
    reponse = st.text_area("Réponse proposée", res.get("reponse", ""))
    if st.button("✅ Valider et enregistrer"):
        db.execute("INSERT INTO tickets_v2 VALUES (?, ?, ?, ?, ?)",
                   (res["message"], type_, urgence, res.get("resume", ""), reponse))
        db.commit()
        del st.session_state.res
        st.rerun()

rows = db.execute("SELECT type, urgence, message, resume, reponse FROM tickets_v2").fetchall()
if rows:
    st.subheader("📋 Tickets")
    icones = ["🔧", "😠", "🛒", "❓"]
    for col, icone, t in zip(st.columns(4), icones, TYPES):
        col.metric(f"{icone} {t}", sum(r[0] == t for r in rows))
    rows.sort(key=lambda r: URGENCES.index(r[1]))
    points = {"Haute": "🔴 Haute", "Moyenne": "🟠 Moyenne", "Basse": "🟢 Basse"}
    st.dataframe([{"type": r[0], "urgence": points[r[1]], "message": r[2],
                   "résumé": r[3], "réponse": r[4]} for r in rows])