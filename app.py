"""Interface Streamlit — Assistant d'analyse des émissions de CO2.

Lancement (depuis la racine du projet) : python -m streamlit run app.py
Prérequis : `ollama serve` lancé et `ollama pull llama3.2` effectué.

[TP S8 — Exercice 3] Même principe que app_s8_bis.py : st.set_page_config, st.title,
st.plotly_chart, st.text_input + st.button, st.spinner, st.success / st.error.
L'agent vient de agent.py (run_agent), les graphiques de viz.py (creer_figure).
"""
import asyncio
import os

import pandas as pd
import plotly.express as px
import requests                      # requests : appel HTTP pour vérifier qu'Ollama répond (S10, partie 1)
import streamlit as st

from agent import run_agent          # notre agent (agent.py)
from viz import creer_figure         # la figure du dashboard (viz.py)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "co2_clean.csv")
SERVER_PATH = os.path.join(BASE_DIR, "mcp_vo_server.py")

# --- Configuration de la page (S8 étape 3A) ---
st.set_page_config(page_title="Assistant CO2", layout="wide")
st.title("Assistant d'analyse des émissions de CO2 dans le monde")
st.caption("Données Banque mondiale, 1960 → 2011 · agent ReAct (llama3.2 via Ollama) + serveur MCP")


# --- Vérification des services : message d'erreur clair si Ollama ou le serveur MCP manque (README 3.5) ---
def ollama_disponible():
    """Retourne True si Ollama répond sur le port 11434 (simple requête HTTP GET, comme en S10)."""
    try:
        reponse = requests.get("http://localhost:11434/api/tags", timeout=3)
        return reponse.status_code == 200          # 200 = OK (S10 : codes de statut HTTP)
    except requests.exceptions.RequestException:
        return False


ollama_ok = ollama_disponible()
mcp_ok = os.path.exists(SERVER_PATH) and os.path.exists(CSV_PATH)

st.sidebar.header("État des services")
if ollama_ok:
    st.sidebar.success("Ollama : actif")
else:
    st.sidebar.error("Ollama est injoignable : lancez `ollama serve` puis `ollama pull llama3.2`.")
if mcp_ok:
    st.sidebar.success("Serveur MCP : fichiers présents")
else:
    st.sidebar.error("Serveur MCP indisponible : mcp_vo_server.py ou data/co2_clean.csv manquant "
                     "(exécutez d'abord le notebook).")

st.sidebar.header("Exemples de questions")
st.sidebar.markdown(
    "- Quels sont les 5 pays qui émettent le plus de CO2 en 2011 ?\n"
    "- Et par habitant ?\n"
    "- Comment ont évolué les émissions de la Chine ?\n"
    "- Les pays riches émettent-ils plus de CO2 par habitant ?\n"
    "- Génère un dashboard pour 1990."
)

# --- Mémoire de la page ---
# ⚠️ PAS DANS LES TP : st.session_state. Streamlit relance tout le script à chaque clic ;
# st.session_state garde des valeurs entre deux clics. On y range l'historique affiché.
# La mémoire de l'AGENT, elle, est le MemorySaver de agent.py (même thread_id = même conversation).
if "historique" not in st.session_state:
    st.session_state.historique = []        # liste de (question, réponse, étapes)

onglet_chat, onglet_graph = st.tabs(["💬 Assistant", "📊 Vue d'ensemble"])


def afficher_echange(question, reponse, etapes):
    """Affiche une question, la réponse de l'agent, le dashboard (si make_dashboard a été appelé)
    et les étapes de l'agent. Utilisée pour l'historique ET pour la nouvelle réponse."""
    st.markdown(f"**Vous :** {question}")
    st.markdown(f"**Assistant :** {reponse}")

    # Si l'agent a appelé make_dashboard, on affiche le dashboard avec les mêmes arguments
    for e in etapes:
        if e["tool"] == "make_dashboard":
            annee = int(e["args"].get("annee", 2011))
            n = int(e["args"].get("n", 10))
            st.plotly_chart(creer_figure(annee, n), width="stretch")

    if etapes:
        with st.expander(f"Étapes de l'agent ({len(etapes)} tool(s) appelé(s))"):   # S8 étape 3B : st.expander
            for e in etapes:
                st.markdown(f"**{e['tool']}** — arguments : `{e['args']}`")
                st.text(e["resultat"])
    st.divider()


# ============================ Onglet 1 : le chat ============================
with onglet_chat:
    # Historique de la conversation (avec les dashboards déjà générés)
    for question, reponse, etapes in st.session_state.historique:
        afficher_echange(question, reponse, etapes)

    # Zone de question (S8 étape 3B : st.text_input + st.button)
    question = st.text_input("Votre question :", placeholder="Quels sont les 5 pays qui émettent le plus de CO2 en 2011 ?")
    if st.button("Envoyer", type="primary", disabled=not (ollama_ok and mcp_ok)) and question:
        with st.spinner("L'agent interroge les données (10 à 40 secondes)..."):
            try:
                # asyncio.run : lance la fonction asynchrone run_agent et attend son résultat
                reponse, etapes = asyncio.run(run_agent(question, thread_id="streamlit"))
                st.session_state.historique.append((question, reponse, etapes))
                afficher_echange(question, reponse, etapes)    # réponse + dashboard + étapes
            except Exception as erreur:
                # Message d'erreur clair (S8 étape 3B : st.error)
                st.error("L'agent n'a pas pu répondre. Vérifiez qu'Ollama tourne (`ollama serve`) "
                         "et que le serveur MCP démarre (`python mcp_vo_server.py`).")
                with st.expander("Détail de l'erreur"):
                    st.write(str(erreur))

# ===================== Onglet 2 : 2 graphiques fixes (README : au moins 2) =====================
with onglet_graph:
    if not os.path.exists(CSV_PATH):
        st.error("Données absentes : exécutez d'abord le notebook (section 4).")
    else:
        df = pd.read_csv(CSV_PATH)

        # Graphique 1 : évolution par région (même code que le graphique 1 du notebook, S10 1B)
        par_region = df.groupby(["annee", "region"])["co2_kt"].sum().reset_index()
        fig1 = px.line(par_region, x="annee", y="co2_kt", color="region",
                       title="Émissions totales de CO2 par région (kt), 1960-2011",
                       labels={"annee": "Année", "co2_kt": "Émissions de CO2 (kt)", "region": "Région"})
        st.plotly_chart(fig1, width="stretch")

        # Graphique 2 : moyenne par habitant selon le revenu (même code que le graphique 4 du notebook)
        annee = st.slider("Année pour le graphique par revenu", 1960, 2011, 2011)   # curseur pour choisir l'année
        par_revenu = (df[df["annee"] == annee].groupby("revenu")["co2_hab"].mean()
                      .sort_values().reset_index())
        fig2 = px.bar(par_revenu, x="revenu", y="co2_hab", text_auto=".1f",
                      title=f"Émissions moyennes de CO2 par habitant selon le revenu du pays ({annee})",
                      labels={"revenu": "Groupe de revenu", "co2_hab": "Tonnes de CO2 par habitant"})
        st.plotly_chart(fig2, width="stretch")
