"""Graphe non orienté pondéré : BFS, Dijkstra, composantes, communautés."""

import random

from player.heap import Tas
from player.queue import FileAttente

INFINI = float("inf")


class Graphe:
    """Listes d'adjacence : sommet -> {voisin: poids}."""

    def __init__(self):
        self._adj = {}

    def ajouter_sommet(self, s):
        self._adj.setdefault(s, {})

    def ajouter_arete(self, u, v, poids=1, cumuler=False):
        """Ajoute (ou met à jour) l'arête u–v. Avec cumuler=True, le poids s'additionne."""
        if u == v:
            return
        self.ajouter_sommet(u)
        self.ajouter_sommet(v)
        nouveau = self._adj[u].get(v, 0) + poids if cumuler else poids
        self._adj[u][v] = nouveau
        self._adj[v][u] = nouveau

    def poids(self, u, v):
        return self._adj.get(u, {}).get(v)

    def voisins(self, s):
        """Couples (voisin, poids)."""
        return self._adj.get(s, {}).items()

    def sommets(self):
        return self._adj.keys()

    def degre(self, s):
        return len(self._adj.get(s, {}))

    def nb_sommets(self):
        return len(self._adj)

    def nb_aretes(self):
        return sum(len(v) for v in self._adj.values()) // 2

    def __contains__(self, s):
        return s in self._adj

    # --- algorithmes --------------------------------------------------
    def parcours_largeur(self, source, seuil=None):
        """Sommets atteignables depuis source, dans l'ordre du BFS. O(V + E).

        Si seuil est donné, seules les arêtes de poids ≥ seuil sont suivies.
        """
        if source not in self._adj:
            return []
        vus = {source}
        ordre = []
        file = FileAttente([source])
        while not file.est_vide():
            s = file.defiler()
            ordre.append(s)
            for v, p in self._adj[s].items():
                if v not in vus and (seuil is None or p >= seuil):
                    vus.add(v)
                    file.enfiler(v)
        return ordre

    def dijkstra(self, source, cout=None):
        """Distances minimales depuis source (coûts ≥ 0). O((V + E) log V).

        cout : fonction poids -> coût de l'arête (par défaut, le poids lui-même).
        Renvoie (distances, predecesseurs).
        """
        cout = cout or (lambda p: p)
        distances = {source: 0}
        predecesseurs = {source: None}
        tas = Tas(cle=lambda e: e[0], min=True)
        tas.inserer((0, source))
        fixes = set()
        while not tas.est_vide():
            d, s = tas.extraire()
            if s in fixes:
                continue  # entrée périmée (suppression paresseuse)
            fixes.add(s)
            for v, p in self._adj.get(s, {}).items():
                nd = d + cout(p)
                if nd < distances.get(v, INFINI):
                    distances[v] = nd
                    predecesseurs[v] = s
                    tas.inserer((nd, v))
        return distances, predecesseurs

    def plus_court_chemin(self, source, cible, cout=None):
        """Renvoie (distance, chemin) ; (inf, []) si la cible est inatteignable."""
        if source not in self._adj or cible not in self._adj:
            return INFINI, []
        distances, pred = self.dijkstra(source, cout)
        if cible not in distances:
            return INFINI, []
        chemin = []
        s = cible
        while s is not None:
            chemin.append(s)
            s = pred[s]
        chemin.reverse()
        return distances[cible], chemin

    def composantes(self, seuil=None):
        """Composantes connexes (arêtes de poids ≥ seuil), de la plus grande à la plus petite."""
        vus = set()
        resultat = []
        for s in self._adj:
            if s not in vus:
                comp = self.parcours_largeur(s, seuil)
                vus.update(comp)
                resultat.append(comp)
        resultat.sort(key=len, reverse=True)
        return resultat

    def propagation_etiquettes(self, iterations=20, seed=0):
        """Détection de communautés par propagation d'étiquettes pondérée.

        Chaque sommet démarre avec sa propre étiquette. À chaque tour, dans un
        ordre aléatoire (graine fixe), il adopte l'étiquette de plus fort poids
        cumulé parmi ses voisins. On s'arrête quand plus rien ne change.
        O(iterations · (V + E)). Renvoie les communautés, de la plus grande à la plus petite.
        """
        rng = random.Random(seed)
        etiquette = {s: i for i, s in enumerate(self._adj)}
        ordre = list(self._adj)
        for _ in range(iterations):
            rng.shuffle(ordre)
            change = False
            for s in ordre:
                if not self._adj[s]:
                    continue
                poids_par_etiquette = {}
                for v, p in self._adj[s].items():
                    e = etiquette[v]
                    poids_par_etiquette[e] = poids_par_etiquette.get(e, 0) + p
                meilleur_poids = max(poids_par_etiquette.values())
                # À égalité, on garde l'étiquette actuelle si possible, sinon la plus petite.
                candidates = [e for e, p in poids_par_etiquette.items() if p == meilleur_poids]
                nouvelle = etiquette[s] if etiquette[s] in candidates else min(candidates)
                if nouvelle != etiquette[s]:
                    etiquette[s] = nouvelle
                    change = True
            if not change:
                break

        groupes = {}
        for s, e in etiquette.items():
            groupes.setdefault(e, []).append(s)
        return sorted(groupes.values(), key=len, reverse=True)
