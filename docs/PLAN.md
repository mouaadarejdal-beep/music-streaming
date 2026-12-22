# Plan détaillé — Projet 8 : Music Streaming (groupe 10)

Ce document complète `docs/info.txt` : il fixe le modèle de données, l'interface
de chaque module, les tests et les benchmarks attendus.

## 1. Règles communes

- **Python 3.10+, bibliothèque standard uniquement.**
- **Structures écrites à la main** : file, pile, liste chaînée, tas et table de
  hachage n'utilisent ni `collections.deque`, ni `heapq`, ni `dict` comme
  implémentation. On s'autorise `list` comme tableau, `random`, `time`,
  `dataclasses`, `unittest`. Les `dict`/`set` Python restent permis comme
  simples conteneurs ailleurs (index, graphe) quand la structure n'est pas
  l'objet de l'exercice.
- Identifiants et docstrings en français, comme le code existant.
- Données reproductibles : chaque générateur accepte un paramètre `seed`.
- Chaque fonction publique a une docstring qui annonce sa complexité.

## 2. Arborescence

```
music-streaming/
├── main.py                  démonstration de bout en bout
├── models.py                Morceau, Utilisateur, Ecoute
├── data/generator.py        catalogue, utilisateurs, historiques
├── catalog/
│   ├── search.py            recherche naïve
│   ├── bst.py               ABR par artiste
│   ├── sorting.py           tri fusion
│   └── merge_servers.py     fusion des classements multi-serveurs
├── player/
│   ├── queue.py             file FIFO (liste chaînée)
│   ├── stack.py             pile LIFO (historique)
│   ├── playlist.py          liste doublement chaînée
│   ├── heap.py              tas binaire, file de priorité, top-k
│   ├── hash_table.py        table de hachage à chaînage
│   └── lecteur.py           lecteur qui assemble les structures ci-dessus
├── recommendation/
│   ├── greedy.py            playlist gloutonne
│   ├── dynamic.py           playlist optimale de 60 min (sac à dos 0/1)
│   ├── graph.py             graphe pondéré : BFS, Dijkstra, communautés
│   └── recommend.py         construction du graphe des goûts + recommandations
├── benchmarks/run.py        mesures de performance comparées
└── tests/                   unittest, un fichier par paquet
```

`lecteur.py`, `merge_servers.py` et `recommend.py` s'ajoutent à la structure
v1 : ils séparent l'assemblage des structures de base.

## 3. Modèle de données (`models.py`)

| Classe | Champs |
|---|---|
| `Morceau` | `id: int`, `titre`, `artiste`, `album`, `duree: int` (s), `genre` |
| `Utilisateur` | `id: int`, `pseudo`, `genres_preferes: list[str]`, `artistes_favoris: list[str]` |
| `Ecoute` | `utilisateur_id`, `morceau_id`, `horodatage: int` |

Dataclasses à `slots=True` pour tenir un million de morceaux en mémoire.
Les algorithmes accèdent aux champs par `getattr(m, cle)` pour rester génériques.

## 4. Génération des données (`data/generator.py`)

- `generer_artistes(n, rng)` : noms uniques construits par syllabes, avec des
  initiales variées pour que la recherche par intervalle de lettres serve à
  quelque chose. Chaque artiste a un genre principal.
- `generer_catalogue(n, nb_artistes=None, seed=None) -> list[Morceau]` :
  `id = indice`, durée de 120 à 360 s, 85 % des morceaux dans le genre
  principal de l'artiste. Il faut tenir 1 000 000 de morceaux.
- `generer_utilisateurs(n, catalogue, seed)` : 1 ou 2 genres préférés, de
  3 à 8 artistes favoris pris dans ces genres.
- `generer_historique(utilisateurs, catalogue, ecoutes_par_utilisateur, seed)`
  `-> list[Ecoute]` : 70 % des écoutes vont aux artistes favoris, 30 % à
  d'autres morceaux des genres préférés (biais vers les plus populaires).
  Horodatages croissants pour chaque utilisateur.

## 5. Piste 1 — Catalogue et recherche (fait, puis réorganisé)

| Fonction | Complexité |
|---|---|
| `recherche_naive(catalogue, artiste)` | O(n) |
| `ABRCatalogue.inserer / rechercher_artiste` | O(h), h ∈ [log n, n] ; insertion itérative |
| `ABRCatalogue.lister_entre_lettres(a, b)` | O(h + k) |
| `ABRCatalogue.hauteur()` | O(n) itératif |
| `tri_fusion(morceaux, cle, decroissant)` (cle : attribut ou fonction) | O(n log n), stable |
| `fusionner_classements(classements, cle, decroissant)` | O(n log k) par fusions deux à deux |

Corrections apportées : noms d'artistes variés (avant, tous valaient
« Artiste N »), identifiants de morceaux, insertion ABR itérative pour éviter
`RecursionError` sur un catalogue trié, fusion multi-serveurs en
O(n log k) au lieu de O(n·k).

## 6. Piste 2 — Gestion de la lecture (`player/`)

| Structure | Opérations | Complexité |
|---|---|---|
| `FileAttente` (chaînage simple, tête et queue) | `enfiler`, `defiler`, `premier`, `est_vide`, `len`, itération | O(1) |
| `Pile` (chaînage simple) | `empiler`, `depiler`, `sommet`, `est_vide`, `len`, itération du sommet vers le fond | O(1) |
| `Playlist` (double chaînage) | `ajouter`, `ajouter_debut`, `inserer(pos, m)`, `supprimer(id)`, `deplacer(id, pos)`, `inverser`, `duree_totale`, `contient`, itération | O(1) aux extrémités, O(n) ailleurs |
| `Tas` (tableau, `cle`, min ou max) | `inserer`, `extraire`, `sommet`, `len` | O(log n) |
| `FilePriorite` | `ajouter(element, priorite)`, `extraire` ; FIFO à priorité égale | O(log n) |
| `top_k(elements, k, cle)` | tas-min de taille k | O(n log k) |
| `TableHachage` (chaînage, redimensionnement au facteur de charge 0,75) | `[]`, `get`, `in`, `del`, `incrementer`, `cles`, `valeurs`, `items`, `len` | O(1) en moyenne |

La fonction de hachage est écrite à la main : polynôme (base 31, mod 2^61−1)
pour les chaînes, identité pour les entiers, combinaison pour les tuples.

`Lecteur` assemble : une file d'attente normale, une file prioritaire
(morceaux « à jouer ensuite »), une pile d'historique pour « précédent », une
`TableHachage` de compteurs d'écoute et un `top(k)` qui s'appuie sur `top_k`.

## 7. Piste 3 — Données et recommandations (`recommendation/`)

- **Glouton** : `playlist_gloutonne(candidats, duree_max, score)` trie par
  `score / durée` décroissant et ajoute tout ce qui rentre. O(n log n). C'est
  une approximation, sans garantie d'optimalité.
- **Programmation dynamique** : `playlist_optimale(candidats, duree_max=3600,
  score=None, pas=1)` est un sac à dos 0/1. Sans `score`, elle maximise la
  durée remplie (somme de sous-ensemble au plus près de 60 min). La
  reconstruction passe par une table de choix. O(n·W/pas) en temps et en
  mémoire.
- **Graphe** (`Graphe`, non orienté, pondéré, listes d'adjacence) :
  `ajouter_arete`, `voisins`, `parcours_largeur`, `dijkstra(source, cible,
  cout)` avec notre `Tas` (O((V+E) log V)), `composantes(seuil)` par BFS sur
  les arêtes de poids ≥ seuil, `propagation_etiquettes()` pour détecter des
  communautés (O(itérations · (V+E)), graine fixe).
- **Graphe des goûts** : un nœud par artiste, une arête pondérée par le nombre
  d'utilisateurs qui écoutent les deux artistes. Le coût d'une arête pour
  Dijkstra vaut `1 / poids`, si bien que deux artistes proches sont reliés
  par un chemin court.
- **Recommandations** : la classe `MoteurRecommandation(catalogue, historique)`
  construit une seule fois les compteurs d'écoutes et les profils
  (`TableHachage`) ainsi que le graphe, puis propose :
  - `top_morceaux(k)` : le Top 10, via `top_k`.
  - `artistes_similaires(artiste, k)` : voisins les plus lourds, via `top_k`.
  - `recommander_morceaux(utilisateur_id, k)` :
    l'affinité d'un artiste vaut la somme des poids des arêtes qui le relient
    aux artistes déjà écoutés par l'utilisateur, pondérée par ses écoutes. On
    renvoie ensuite les morceaux les plus écoutés, pas encore entendus, des
    artistes de meilleure affinité. Sans historique, on se replie sur le top global.
  - `chemin_entre_artistes(a, b)` : Dijkstra.
  - `communautes()` : propagation d'étiquettes pondérée. Sur les données
    générées, elle retrouve les 6 genres (environ 90 % de pureté), alors que les
    composantes connexes (`composantes(seuil)`, gardées pour comparer) donnent
    soit un bloc géant, soit des miettes.

## 8. Tests (`tests/`, `python -m unittest`)

Un test par opération publique, avec les cas limites : structure vide, un seul
élément, doublons, clés en collision, redimensionnement. Pour la DP, on vérifie
l'optimalité par force brute sur 12 éléments ; le glouton ne doit jamais faire
mieux que la DP. Pour Dijkstra, on teste un petit graphe dont le chemin est
connu.

## 9. Benchmarks (`benchmarks/run.py`)

Mesures en ms (moyenne de plusieurs exécutions) pour 1 000, 10 000, 100 000
et 1 000 000 morceaux. L'option `--max` limite la taille (100 000 par défaut).
L'ABR dégénéré n'est mesuré que jusqu'à 10 000 morceaux, car sa construction
coûte O(n · nb_artistes). La table de hachage n'est mesurée que jusqu'à 100 000.

1. Recherche naïve contre ABR construit aléatoirement contre ABR construit sur un catalogue trié, avec la hauteur.
2. `tri_fusion` contre `sorted` (référence).
3. Top 10 : `top_k` contre tri complet.
4. Recherche par identifiant : `TableHachage` contre parcours de liste.
5. Playlist de 60 min : glouton contre DP (temps et durée obtenue).

## 10. Livraison

Une branche par étape, empilées :
`restructure-catalog` → `track-2-player` → `track-3-recommendation`.
Commits locaux ; les PR sont ouvertes par l'équipe.
