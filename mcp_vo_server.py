"""Serveur MCP "CO2" (FastMCP, transport stdio) — mini-projet dataviz.

[TP S10 — Étapes 2B et 2D] Même structure que mcp_jobs_server.py :
  1. on crée le serveur avec FastMCP,
  2. on expose des fonctions avec @mcp.tool(),
  3. on démarre le serveur avec mcp.run().

Règles du README respectées :
  - chaque tool retourne une str (jamais un DataFrame) ;
  - le chemin du CSV est relatif au fichier (os.path.dirname(__file__)) ;
  - chaque tool est dans un try/except : en cas d'erreur, il renvoie un message lisible ;
  - pas de SQL : on filtre avec pandas, donc pas de risque d'injection SQL.
"""
import os

import pandas as pd
from mcp.server.fastmcp import FastMCP

# 1. Créer le serveur avec un nom descriptif (S10 « Anatomie d'un serveur FastMCP »)
mcp = FastMCP("CO2Server")

# Chemin du CSV nettoyé, RELATIF au fichier du serveur (correction du bug du TP S10 : '../Seance9/...')
CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "co2_clean.csv")


def load_co2():
    """Lit le CSV nettoyé par le notebook (même rôle que load_jobs() dans le TP S10)."""
    return pd.read_csv(CSV_PATH)


@mcp.tool()
def describe_dataset() -> str:
    """Présente le jeu de données : période, nombre de pays, régions, groupes de revenu et colonnes.
    À utiliser en premier si on ne sait pas quel tool choisir."""
    try:
        df = load_co2()
        return (
            f"Emissions de CO2 (Banque mondiale) : {len(df)} lignes, {df['pays'].nunique()} pays.\n"
            f"Periode : de {df['annee'].min()} a {df['annee'].max()}.\n"
            f"Colonnes : {', '.join(df.columns)}.\n"
            f"co2_kt = emissions totales en kilotonnes ; co2_hab = tonnes de CO2 par habitant.\n"
            f"Regions : {', '.join(sorted(df['region'].unique()))}.\n"
            f"Groupes de revenu : {', '.join(sorted(df['revenu'].unique()))}."
        )
    except Exception as e:
        return f"Erreur describe_dataset : {e}"


@mcp.tool()
def top_emitters(annee: int = 2011, n: int = 10, par_habitant: bool = False) -> str:
    """Classe les pays qui émettent le plus de CO2 pour une année donnée.
    Args:
        annee: année entre 1960 et 2011 (par défaut 2011, la plus récente).
        n: nombre de pays à afficher (par défaut 10).
        par_habitant: False = émissions totales en kt ; True = tonnes de CO2 par habitant.
    """
    try:
        df = load_co2()
        df = df[df["annee"] == annee]                     # on garde seulement l'année demandée
        if len(df) == 0:
            return f"Aucune donnee pour l'annee {annee}. Choisis une annee entre 1960 et 2011."
        colonne = "co2_hab" if par_habitant else "co2_kt"
        unite = "tonnes par habitant" if par_habitant else "kt"
        top = df.nlargest(n, colonne)                     # les n plus grandes valeurs
        result = f"Top {n} des pays par emissions {'par habitant' if par_habitant else 'totales'} en {annee} :\n"
        for i, (pays, valeur) in enumerate(zip(top["pays"], top[colonne]), start=1):
                        # format français : espace comme séparateur de milliers (9 019 518 kt) ; 1 décimale par habitant (44.0 t)
            nombre = f"{valeur:.1f}" if par_habitant else f"{valeur:,.0f}".replace(",", " ")
            result += f"  {i}. {pays} : {nombre} {unite}\n"
        return result.strip()
    except Exception as e:
        return f"Erreur top_emitters : {e}"


@mcp.tool()
def country_trend(pays: str) -> str:
    """Montre l'évolution des émissions de CO2 d'un pays de 1960 à 2011 (une valeur tous les 10 ans).
    Args:
        pays: nom du pays EN FRANÇAIS (ex. 'Chine', 'États-Unis', 'France') ou code à 3 lettres (ex. 'CHN').
    """
    try:
        df = load_co2()
        # On compare en minuscules pour accepter 'chine', 'Chine' ou 'CHN'
        choix = df[(df["pays"].str.lower() == pays.strip().lower()) | (df["code"].str.lower() == pays.strip().lower())]
        if len(choix) == 0:
            # Comme _col_not_found_msg du TP S9 : on renvoie au LLM des noms valides pour qu'il se corrige
            exemples = ", ".join(df["pays"].unique()[:40])
            return f"Pays '{pays}' introuvable. Utilise un nom en francais, par exemple : {exemples}..."
        nom = choix["pays"].iloc[0]
        annees = [1960, 1970, 1980, 1990, 2000, 2011]
        lignes = choix[choix["annee"].isin(annees)]
        result = f"Evolution des emissions de CO2 de {nom} :\n"
        for _, ligne in lignes.iterrows():
            result += f"  - {ligne['annee']} : {ligne['co2_kt']:,.0f} kt ({ligne['co2_hab']:.2f} t par habitant)\n"
        pic = choix.loc[choix["co2_kt"].idxmax()]          # l'année où le pays a le plus émis
        result += f"Annee record : {pic['annee']} ({pic['co2_kt']:,.0f} kt)."
        return result
    except Exception as e:
        return f"Erreur country_trend : {e}"


@mcp.tool()
def region_summary(annee: int = 2011) -> str:
    """Donne les émissions totales et la part du total mondial de chaque région pour une année.
    Args:
        annee: année entre 1960 et 2011 (par défaut 2011).
    """
    try:
        df = load_co2()
        df = df[df["annee"] == annee]
        if len(df) == 0:
            return f"Aucune donnee pour l'annee {annee}. Choisis une annee entre 1960 et 2011."
        regions = df.groupby("region")["co2_kt"].sum().sort_values(ascending=False)
        total = regions.sum()
        result = f"Emissions de CO2 par region en {annee} (total mondial : {total:,.0f} kt) :\n"
        for region, valeur in regions.items():
            result += f"  - {region} : {valeur:,.0f} kt ({valeur / total:.1%} du total)\n"
        return result.strip()
    except Exception as e:
        return f"Erreur region_summary : {e}"


@mcp.tool()
def income_comparison(annee: int = 2011) -> str:
    """Compare les émissions moyennes de CO2 par habitant selon le groupe de revenu des pays (pays pauvres / riches).
    Args:
        annee: année entre 1960 et 2011 (par défaut 2011).
    """
    try:
        df = load_co2()
        df = df[df["annee"] == annee]
        if len(df) == 0:
            return f"Aucune donnee pour l'annee {annee}. Choisis une annee entre 1960 et 2011."
        groupes = df.groupby("revenu")["co2_hab"].agg(["mean", "median", "count"]).sort_values("mean")
        result = f"Emissions de CO2 par habitant selon le revenu du pays en {annee} :\n"
        for revenu, ligne in groupes.iterrows():
            result += (f"  - {revenu} : moyenne {ligne['mean']:.2f} t, mediane {ligne['median']:.2f} t "
                       f"({int(ligne['count'])} pays)\n")
        return result.strip()
    except Exception as e:
        return f"Erreur income_comparison : {e}"


# 3. Point d'entrée : démarre le serveur en mode stdio (S10)
if __name__ == "__main__":
    mcp.run()