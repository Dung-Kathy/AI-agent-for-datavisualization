# Assistant d'analyse des émissions de CO2 dans le monde

Un assistant conversationnel qui répond en français à des questions sur les émissions de CO2 des pays du monde (1960-2011), grâce à un agent ReAct (llama3.2) connecté à un serveur MCP, avec des graphiques Plotly dans une interface Streamlit.

**Auteur :** VO NGUYEN Hanh Dung — novembre 2026

---

## 1. Jeu de données

| | |
|---|---|
| **Source** | Banque mondiale — World Development Indicators : [EN.ATM.CO2E.KT](http://data.worldbank.org/indicator/EN.ATM.CO2E.KT) (émissions totales) et [EN.ATM.CO2E.PC](http://data.worldbank.org/indicator/EN.ATM.CO2E.PC) (émissions par habitant) |
| **Licence** | Creative Commons Attribution 4.0 (CC BY 4.0) |
| **Fichier** | `data/world_bank_co2.xlsx` (récupéré le 28/11/2026) → nettoyé dans `data/co2_clean.csv` |
| **Taille** | 11 127 lignes brutes (214 pays × 52 ans) → 9 029 lignes après nettoyage (199 pays) |
| **Période** | 1960 → 2011 |

**Colonnes principales (après nettoyage) :** `code` (code pays), `pays`, `region` (7 régions), `annee`, `co2_kt` (émissions totales en kilotonnes), `co2_hab` (tonnes par habitant), `revenu` (groupe de revenu du pays, issu de la feuille « Métadonnées - Pays »).

Détails des colonnes et limites : voir [`data/SOURCE.md`](data/SOURCE.md).

## 2. Questions auxquelles le projet répond

Utilisateur visé : un chargé d'études en politique climatique qui veut comparer des pays sans écrire de code.

1. **Les plus gros émetteurs :** quels pays et quelles régions émettent le plus de CO2, et comment leurs émissions ont-elles évolué depuis 1960 ?
2. **Total ou par habitant :** le classement change-t-il quand on regarde les émissions par habitant ?
3. **Richesse et émissions :** les pays riches émettent-ils plus de CO2 par habitant que les pays pauvres ?

## 3. Architecture

![Architecture](assets/architecture.png)

| Fichier | Rôle |
|---|---|
| `notebooks/01_exploration.ipynb` | Exploration, nettoyage, 4 graphiques, tests des tools, de l'agent et du dashboard, limites |
| `mcp_vo_server.py` | Serveur MCP (FastMCP, stdio) : 5 tools qui retournent une `str` — `describe_dataset`, `top_emitters`, `country_trend`, `region_summary`, `income_comparison` |
| `viz.py` | Tool local `@tool make_dashboard` : 2 graphiques (`make_subplots`) enregistrés dans `assets/dashboard.html` |
| `agent.py` | Agent ReAct (`create_react_agent`), system prompt, mémoire `MemorySaver`, fonction `run_agent(question, thread_id)` |
| `app.py` | Interface Streamlit : chat avec historique, étapes de l'agent, 2 graphiques, dashboard |

**Chemin d'une question :** l'utilisateur écrit dans `app.py` → `run_agent()` envoie la question à llama3.2 (Ollama) → le LLM choisit un tool → soit un tool MCP (le client lance `mcp_vo_server.py` en sous-processus et lui parle en JSON-RPC sur stdio), soit `make_dashboard` (appel Python direct) → le tool lit `data/co2_clean.csv` avec pandas et renvoie du texte → le LLM rédige la réponse → l'app l'affiche, avec le dashboard si besoin.

## 4. Installation

```bash
pip install -r requirements.txt
ollama pull llama3.2
```

Ollama doit être lancé (`ollama serve`). Aucune clé d'API n'est nécessaire : le modèle tourne en local.

Avant la première utilisation, exécuter le notebook `notebooks/01_exploration.ipynb` (« Redémarrer et tout exécuter ») : il crée `data/co2_clean.csv`.

## 5. Lancement

Depuis la racine du projet, avec Ollama déjà lancé (`ollama serve`) :

```bash
python -m streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501. La barre latérale indique si Ollama et le serveur MCP sont disponibles.

## 6. Exemples de questions testées

Réponses obtenues avec llama3.2 (notebook, section 7) :

| Question | Tools appelés | Réponse obtenue |
|---|---|---|
| « Quels sont les 5 pays qui émettent le plus de CO2 en 2011 ? » | `top_emitters` | « Les 5 premiers pays par émissions de CO2 en 2011 étaient la Chine, les États-Unis, l'Inde, la Russie et le Japon. La Chine était le premier pays par émissions de CO2 en 2011 avec 9 019 518 kilotons. » |
| « Quels pays émettent le plus de CO2 par habitant en 2011 ? Ensuite génère un dashboard. » | `top_emitters` puis `make_dashboard` | « Le Qatar est le pays avec les émissions de CO2 les plus élevées par habitant en 2011, avec 44 tonnes par habitant. Les trois premiers pays par émissions totales sont la Chine, les États-Unis et l'Inde. Les trois premiers pays par émissions par habitant sont le Qatar, la Trinité-et-Tobago et le Koweït. » |
| « Et en 1990 ? » (question de suivi, même conversation) | `top_emitters(annee=1990)` | « Les 10 premiers pays par émissions de CO2 en 1990 étaient les États-Unis, la Chine, le Japon, l'Inde, le Royaume-Uni, le Canada, l'Italie, la France, la Pologne et l'Afrique du Sud. » |
| « Quel temps fait-il à Paris aujourd'hui ? » (hors sujet) | aucun | « Je ne peux pas répondre à cette question car elle n'a rien à voir avec les émissions de CO2. » |

Autres questions possibles : « Comment ont évolué les émissions de la Chine ? », « Quelle région émet le plus en 2011 ? », « Les pays riches émettent-ils plus de CO2 par habitant ? », « Génère un dashboard pour 1990. »

## 7. Limites connues

- **Modèle local de 3 milliards de paramètres :** 10 à 40 s par question ; il peut se tromper d'unité ou ajouter des phrases inventées. Deux erreurs observées (chiffres inventés) ont été corrigées en modifiant la sortie des tools et le system prompt (notebook, section 9).
- **Question de suivi :** la mémoire fonctionne (même `thread_id`), mais l'agent ne reprend pas toujours tous les paramètres de la question précédente (ex. « par habitant »).
- **Sans mémoire**, une question comme « Et en 1990 ? » n'a plus de sens et l'agent devine un sujet.
- **Données :** elles s'arrêtent en 2011 ; 15 pays n'ont aucune mesure ; les pays de l'ex-URSS n'apparaissent qu'à partir de 1992 (la Russie est absente des classements avant) ; seul le CO2 est mesuré.
- **Noms de pays en français** (« Chine ») : un nom anglais renvoie un message d'erreur au LLM.
- **Lecture du CSV à chaque appel de tool** (≈ 9 000 lignes, rapide) : pour un jeu beaucoup plus gros, une base de données serait préférable.
