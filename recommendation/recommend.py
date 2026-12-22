"""Graphe des goûts musicaux et recommandations."""

from player.hash_table import TableHachage
from player.heap import top_k
from recommendation.graph import Graphe


class MoteurRecommandation:
    """Construit, à partir du catalogue et de l'historique :

    - `ecoutes` : TableHachage morceau_id -> nombre d'écoutes ;
    - `profils` : TableHachage utilisateur_id -> TableHachage artiste -> écoutes ;
    - `graphe` : graphe des artistes, où le poids d'une arête compte les
      utilisateurs qui écoutent les deux artistes.
    """

    def __init__(self, catalogue, historique, artistes_par_profil=15):
        self.par_id = {m.id: m for m in catalogue}
        self.morceaux_par_artiste = {}
        for m in catalogue:
            self.morceaux_par_artiste.setdefault(m.artiste, []).append(m)

        self.ecoutes = TableHachage()
        self.profils = TableHachage()
        self.deja_ecoutes = TableHachage()  # utilisateur_id -> set de morceau_id
        for e in historique:
            self.ecoutes.incrementer(e.morceau_id)
            profil = self.profils.get(e.utilisateur_id)
            if profil is None:
                profil = TableHachage()
                self.profils[e.utilisateur_id] = profil
                self.deja_ecoutes[e.utilisateur_id] = set()
            profil.incrementer(self.par_id[e.morceau_id].artiste)
            self.deja_ecoutes[e.utilisateur_id].add(e.morceau_id)

        self.graphe = self._construire_graphe(artistes_par_profil)

    def _construire_graphe(self, artistes_par_profil):
        """Chaque utilisateur relie entre eux ses artistes les plus écoutés. O(U · a²)."""
        graphe = Graphe()
        for _, profil in self.profils.items():
            artistes = [a for a, _ in top_k(profil.items(), artistes_par_profil, cle=lambda x: x[1])]
            for a in artistes:
                graphe.ajouter_sommet(a)
            for i in range(len(artistes)):
                for j in range(i + 1, len(artistes)):
                    graphe.ajouter_arete(artistes[i], artistes[j], 1, cumuler=True)
        return graphe

    # --- classements ---------------------------------------------------
    def top_morceaux(self, k=10):
        """Les k morceaux les plus écoutés : liste de (morceau, nb_ecoutes). O(n log k)."""
        meilleurs = top_k(self.ecoutes.items(), k, cle=lambda x: x[1])
        return [(self.par_id[mid], nb) for mid, nb in meilleurs]

    # --- recommandations ----------------------------------------------
    def artistes_similaires(self, artiste, k=5):
        """Les k voisins les plus proches dans le graphe : liste de (artiste, poids)."""
        return top_k(self.graphe.voisins(artiste), k, cle=lambda x: x[1])

    def recommander_morceaux(self, utilisateur_id, k=10, nb_artistes=10):
        """Recommande k morceaux encore jamais écoutés par l'utilisateur.

        1. affinité(b) = Σ écoutes_u(a) × poids(a, b), sur les artistes a écoutés
           par u et les voisins b qu'il n'écoute pas encore ;
        2. on garde les nb_artistes meilleurs b ;
        3. score d'un morceau = affinité(artiste) × (1 + écoutes globales).
        Sans historique ni voisin, on se replie sur le top global.
        """
        profil = self.profils.get(utilisateur_id)
        deja = self.deja_ecoutes.get(utilisateur_id, set())
        if profil is None:
            return [m for m, _ in self.top_morceaux(k)]

        affinite = TableHachage()
        for a, nb in profil.items():
            for b, poids in self.graphe.voisins(a):
                if b not in profil:
                    affinite.incrementer(b, nb * poids)

        meilleurs_artistes = top_k(affinite.items(), nb_artistes, cle=lambda x: x[1])
        candidats = []
        for b, aff in meilleurs_artistes:
            for m in self.morceaux_par_artiste.get(b, ()):
                if m.id not in deja:
                    candidats.append((m, aff * (1 + self.ecoutes.get(m.id, 0))))

        recommandes = [m for m, _ in top_k(candidats, k, cle=lambda x: x[1])]
        if len(recommandes) < k:  # complète avec le top global
            vus = deja | {m.id for m in recommandes}
            for m, _ in self.top_morceaux(k + len(vus)):
                if m.id not in vus:
                    recommandes.append(m)
                    if len(recommandes) == k:
                        break
        return recommandes

    def chemin_entre_artistes(self, depart, arrivee):
        """Plus court chemin où une arête coûte 1 / poids (artistes proches = chemin court)."""
        return self.graphe.plus_court_chemin(depart, arrivee, cout=lambda p: 1 / p)

    def communautes(self, seed=0):
        """Communautés d'artistes par propagation d'étiquettes pondérée."""
        return self.graphe.propagation_etiquettes(seed=seed)

    def composantes(self, seuil=2):
        """Groupes d'artistes reliés par des arêtes de poids ≥ seuil (composantes connexes)."""
        return self.graphe.composantes(seuil)
