"""Tool local de visualisation : make_dashboard.

[TP S9 — Étape 5A] Même principe que make_dashboard du TP :
  - un @tool LangChain avec une docstring "Args:" que le LLM lit ;
  - une figure make_subplots avec 2 graphiques côte à côte (go.Bar) ;
  - sauvegarde en HTML, et le tool retourne une str (chemin + résumé).

Différence avec les tools MCP : ce tool tourne DANS LE MÊME PROCESSUS que l'agent
(simple appel de fonction Python), alors que les tools MCP tournent dans le
sous-processus du serveur et sont appelés en JSON-RPC.
"""
import os

import pandas as pd
import plotly.graph_objects as go
from langchain_core.tools import tool
from plotly.subplots import make_subplots

# Chemins relatifs au fichier viz.py (comme pour le serveur MCP)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "co2_clean.csv")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def creer_figure(annee: int = 2011, n: int = 10):
    """Construit la figure du dashboard (2 graphiques). Utilisée par make_dashboard ET par app.py."""
    df = pd.read_csv(CSV_PATH)
    df = df[df["annee"] == annee]                       # on garde seulement l'année demandée

    # Graphique de gauche : top n en émissions totales ; à droite : top n par habitant.
    # sort_values du plus petit au plus grand → le plus grand en HAUT (comme en S9)
    top_total = df.nlargest(n, "co2_kt").sort_values("co2_kt")
    top_hab = df.nlargest(n, "co2_hab").sort_values("co2_hab")

    # make_subplots : 1 ligne, 2 colonnes (S9 étape 5A)
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.2,
                        subplot_titles=[f"Top {n} — émissions totales (kt)",
                                        f"Top {n} — émissions par habitant (t)"])
    fig.add_trace(go.Bar(x=top_total["co2_kt"], y=top_total["pays"], orientation="h",
                         name="Total (kt)"), row=1, col=1)
    fig.add_trace(go.Bar(x=top_hab["co2_hab"], y=top_hab["pays"], orientation="h",
                         name="Par habitant (t)"), row=1, col=2)
    fig.update_layout(title_text=f"Émissions de CO2 en {annee} : total ou par habitant ?",
                      height=550, showlegend=False, template="plotly_white")
    return fig


@tool
def make_dashboard(annee: int = 2011, n: int = 10) -> str:
    """Génère un dashboard HTML avec 2 graphiques : les pays qui émettent le plus de CO2 en total
    et les pays qui émettent le plus par habitant. À appeler EN DERNIER, seulement si
    l'utilisateur demande un graphique, une visualisation ou un dashboard.
    Args:
        annee: année entre 1960 et 2011 (par défaut 2011).
        n: nombre de pays dans chaque graphique (par défaut 10).
    """
    try:
        fig = creer_figure(annee, n)
        os.makedirs(ASSETS_DIR, exist_ok=True)               # crée assets/ s'il n'existe pas
        out = os.path.join(ASSETS_DIR, "dashboard.html")
        fig.write_html(out)                                  # sauvegarde en HTML (S9 5A)

        # Le tool renvoie aussi les VRAIS chiffres affichés (top 3 de chaque graphique) :
        # sans chiffres dans sa sortie, llama3.2 inventait des valeurs (voir section 9 du notebook).
        df = pd.read_csv(CSV_PATH)
        df = df[df["annee"] == annee]
        top3_total = ", ".join(f"{p} {v:,.0f} kt".replace(",", " ")
                               for p, v in zip(df.nlargest(3, "co2_kt")["pays"], df.nlargest(3, "co2_kt")["co2_kt"]))
        top3_hab = ", ".join(f"{p} {v:.1f} t"
                             for p, v in zip(df.nlargest(3, "co2_hab")["pays"], df.nlargest(3, "co2_hab")["co2_hab"]))
        return (f"Dashboard sauvegardé : assets/dashboard.html (année {annee}, top {n}). "
                f"Les 3 premiers en émissions totales : {top3_total}. "
                f"Les 3 premiers par habitant : {top3_hab}. "
                f"Le dashboard est déjà affiché à l'utilisateur : ne fais pas de tableau, "
                f"résume en 2 ou 3 phrases avec seulement ces chiffres.")
    except Exception as e:
        return f"Erreur make_dashboard : {e}"