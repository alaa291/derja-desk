import sqlite3
import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()

db = sqlite3.connect("tickets.db")
db.execute("CREATE TABLE IF NOT EXISTS tickets (message TEXT, type TEXT)")

def classer_ia(message):
    client = genai.Client()
    r = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="""Classe ce message écrit en derja tunisienne.
Maintenance : un appareil ne marche pas (wa9ef, khayeb, tkasser).
Réclamation : un client se plaint d'un service ou d'une commande.
Commande : quelqu'un veut acheter (n7eb, ab3athli).
À vérifier : message incompréhensible ou hors sujet.
Réponds par le nom de la catégorie uniquement.
Message : """ + message,
    )
    return r.text.strip()

st.title("💬 Derja Desk (AI)")

message = st.text_area("Message", placeholder="ex: el frigo wa9ef")

if st.button("Analyser"):
    if message.strip():
        try:
            type_ = classer_ia(message)
            st.success("Type : " + type_)
            db.execute("INSERT INTO tickets VALUES (?, ?)", (message, type_))
            db.commit()
        except Exception as e:
            st.error(f"Erreur : {e}")
    else:
        st.warning("Ekteb message 9bal.")

rows = db.execute("SELECT message, type FROM tickets").fetchall()
st.table([{"message": m, "type": t} for m, t in rows])