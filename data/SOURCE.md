# Source des données

- **Nom :** World Bank CO2 — Émissions de CO2 par pays (World Development Indicators, Banque mondiale)
- **URL :** http://data.worldbank.org/indicator/EN.ATM.CO2E.KT et http://data.worldbank.org/indicator/EN.ATM.CO2E.PC
- **Date de récupération :** 28/11/2026
- **Licence :** CC BY 4.0
- **Fichier :** `world_bank_co2.xlsx`
- **Couverture :** 214 pays, 7 régions, 1960 → 2011

## Description des colonnes (feuille « Données CO2 nettoyées »)

| Colonne | Type | Description |
|---|---|---|
| Code de pays | texte | Code ISO à 3 lettres (ex. FRA) |
| Nom de pays | texte | Nom du pays en français |
| Région | texte | Une des 7 régions de la Banque mondiale |
| Année | entier | De 1960 à 2011 |
| Émissions de CO2 (kt) | nombre | Émissions totales en kilotonnes |
| Émissions de CO2 par habitant (tonnes métriques) | nombre | Émissions divisées par la population |

Feuille « Métadonnées - Pays » : colonne **IncomeGroup** = groupe de revenu du pays (Low income, Lower middle income, Upper middle income, High income).

## Limites
Environ 19 % de valeurs manquantes, 15 pays sans aucune donnée, données arrêtées en 2011, valeurs extrêmes pour les petits pays pétroliers, CO2 seulement.