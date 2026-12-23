# music-streaming
INPT · Algorithmique et programmation · Projet 8, groupe 10 — Catalogue, playlists et recommandations musicales en Python.

Application musicale inspirée de Spotify, construite avec les structures de
données et algorithmes du cours. Toutes les structures (file, pile, liste
chaînée, tas, table de hachage, graphe) sont écrites à la main, et le projet
n'utilise que la bibliothèque standard.

## Lancer

Python 3.10 ou plus récent ; aucune dépendance.

```bash
python main.py                          # démonstration complète (50 000 morceaux)
python main.py --morceaux 1000000       # à l'échelle du million
python main.py --reel                   # 500 vrais morceaux (data/morceaux.csv)
python -m data.telecharger_pochettes    # pochettes en local, pour l'usage hors ligne
python -m web.server                    # application web : http://localhost:8000
python -m unittest                      # tests
python -m benchmarks.run --max 1000000  # mesures de performance (tableaux Markdown)
```

## Organisation

| Dossier | Contenu |
|---|---|
| `models.py` | `Morceau`, `Utilisateur`, `Ecoute` |
| `data/generator.py` | catalogue, utilisateurs et historiques synthétiques (avec `seed`) |
| `data/morceaux.csv` | 500 vrais morceaux avec l'adresse de leur pochette (source : API Deezer), lus par `data/catalogue_reel.py`, régénérés par `python -m data.importer_deezer` |
| `catalog/` | **Piste 1** : recherche naïve, ABR par artiste, tri fusion, fusion multi-serveurs |
| `player/` | **Piste 2** : file FIFO, pile, playlist doublement chaînée, tas et top-k, table de hachage, `Lecteur` |
| `recommendation/` | **Piste 3** : playlist gloutonne, playlist optimale de 60 min (DP), graphe (Dijkstra, communautés), moteur de recommandation |
| `api/index.py`, `vercel.json` | déploiement sur Vercel : pages statiques et une fonction Python pour `/api` |
| `web/` | application web : serveur `http.server` (API JSON branchée sur nos algorithmes) et interface HTML/CSS/JS (lecteur, playlists, playlist 60 min, explorer, quiz) |
| `benchmarks/run.py` | comparaison des performances |
| `tests/` | tests unitaires |

Le plan détaillé (interfaces, complexités, choix) se trouve dans [docs/PLAN.md](docs/PLAN.md).
