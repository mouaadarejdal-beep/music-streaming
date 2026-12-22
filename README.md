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
python -m unittest                      # tests
python -m benchmarks.run --max 1000000  # mesures de performance (tableaux Markdown)
```

## Organisation

| Dossier | Contenu |
|---|---|
| `models.py` | `Morceau`, `Utilisateur`, `Ecoute` |
| `data/generator.py` | catalogue, utilisateurs et historiques synthétiques (avec `seed`) |
| `catalog/` | **Piste 1** : recherche naïve, ABR par artiste, tri fusion, fusion multi-serveurs |
| `player/` | **Piste 2** : file FIFO, pile, playlist doublement chaînée, tas et top-k, table de hachage, `Lecteur` |
| `recommendation/` | **Piste 3** : playlist gloutonne, playlist optimale de 60 min (DP), graphe (Dijkstra, communautés), moteur de recommandation |
| `benchmarks/run.py` | comparaison des performances |
| `tests/` | tests unitaires |

Le plan détaillé (interfaces, complexités, choix) se trouve dans [docs/PLAN.md](docs/PLAN.md).
