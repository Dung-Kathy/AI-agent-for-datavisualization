"""Agent ReAct (LangGraph) connecté au serveur MCP CO2 + tool local make_dashboard.

Chemin d'une question :
  question → LLM llama3.2 (Ollama) → le LLM choisit un tool
  → tool MCP : MultiServerMCPClient lance mcp_vo_server.py (sous-processus, stdio, JSON-RPC) → texte
  → ou tool local make_dashboard (viz.py) → fichier HTML + texte
  → le LLM lit le résultat → réponse finale.
MemorySaver garde l'historique de chaque conversation (clé = thread_id).
"""
import os
import sys

# [TP S10 — cellule « Configuration appliquée »] Sous Windows + Jupyter, le client MCP a besoin du
# "vrai" flux d'erreur pour lancer le serveur en sous-processus. À faire AVANT d'importer le client MCP.
sys.stderr = sys.__stderr__

from langchain_mcp_adapters.client import MultiServerMCPClient   # client MCP (S10)
from langchain_openai import ChatOpenAI                           # LLM via Ollama (S9, S10)
from langgraph.checkpoint.memory import MemorySaver               # mémoire (S9 étape 4A)
from langgraph.prebuilt import create_react_agent                 # agent ReAct (S9)

from viz import make_dashboard                                    # notre tool local (viz.py)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_PATH = os.path.join(BASE_DIR, "mcp_vo_server.py")

# [TP S9 — Étape 7A] Notre system prompt : rôle, ORDRE des tools, interdiction d'inventer des chiffres
SYSTEM_PROMPT = """Tu es un analyste des émissions de CO2 dans le monde (données de la Banque mondiale, de 1960 à 2011).

Ordre d'appel des tools :
1. D'abord un tool d'analyse : describe_dataset, top_emitters, country_trend, region_summary ou income_comparison.
2. Si l'utilisateur demande un graphique ou un dashboard : make_dashboard, en dernier.
3. Puis tu réponds.

Règles :
- N'invente jamais de chiffre : utilise seulement les chiffres renvoyés par les tools.
- Les noms de pays sont en français (Chine, États-Unis, Inde, France, Allemagne...).
- Si l'année n'est pas précisée, utilise 2011. Les données s'arrêtent en 2011.
- Si la question ne précise pas le pays ou l'année, reprends ceux de la question précédente.
- Si la question n'a rien à voir avec les émissions de CO2, dis que tu ne peux pas répondre, sans appeler de tool.

Ta réponse finale recopie les résultats du tool tels quels (mêmes noms, mêmes chiffres, mêmes unités), en français."""

# [TP S9 — Étape 4A] La mémoire : créée UNE seule fois, partagée par tous les appels à run_agent.
# Même thread_id = même conversation (l'agent se souvient) ; thread_id différent = nouvelle conversation.
memory = MemorySaver()


async def run_agent(question: str, thread_id: str = "default"):
    """Pose une question à l'agent et retourne (reponse, etapes).
    etapes = liste des tools appelés pour CETTE question, avec leurs arguments et leur résultat."""

    # [TP S10 — exercice final] client MCP : lance le serveur avec sys.executable (jamais "python" en dur)
    client = MultiServerMCPClient({
        "co2": {
            "command": sys.executable,       # le Python actuel
            "args": [SERVER_PATH],           # le fichier serveur à lancer
            "transport": "stdio",            # communication par stdin/stdout
        }
    })
    tools_mcp = await client.get_tools()     # le client demande la liste des tools au serveur

    # [TP S10 — cellule « Setup LLM »] llama3.2 via Ollama en mode compatible OpenAI
    llm = ChatOpenAI(model="llama3.2", base_url="http://localhost:11434/v1",
                     api_key="ollama",       # clé fictive : Ollama est local, aucune vraie clé d'API
                     temperature=0)          # réponses stables (S7 ex. 7, S9 étape 7B)

    # [TP S9] l'agent ReAct : LLM + tools MCP + tool local + mémoire + system prompt
    agent = create_react_agent(llm, tools_mcp + [make_dashboard],
                               checkpointer=memory, prompt=SYSTEM_PROMPT)

    config = {"configurable": {"thread_id": thread_id}}
    # ainvoke (et pas invoke) car les tools MCP sont asynchrones (S10)
    result = await agent.ainvoke({"messages": [("user", question)]}, config)
    messages = result["messages"]            # tout l'historique de la conversation

    # On ne garde que les messages de CETTE question : ceux après le dernier message de l'utilisateur
    debut = max(i for i, m in enumerate(messages) if m.type == "human")
    etapes = []
    for m in messages[debut + 1:]:
        if m.type == "ai" and m.tool_calls:              # le LLM demande un tool
            for tc in m.tool_calls:
                etapes.append({"tool": tc["name"], "args": tc["args"], "resultat": ""})
        elif m.type == "tool" and etapes:                # le résultat du tool
            texte = m.content if isinstance(m.content, str) else str(m.content)
            for e in etapes:                             # on le range dans la première étape sans résultat
                if e["resultat"] == "":
                    e["resultat"] = texte[:300]
                    break

    reponse = messages[-1].content           # le dernier message = la réponse finale du LLM
    return reponse, etapes
