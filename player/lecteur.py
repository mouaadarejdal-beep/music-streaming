"""Lecteur : assemble file d'attente, file prioritaire, historique et compteurs."""

from player.hash_table import TableHachage
from player.heap import FilePriorite, top_k
from player.playlist import Playlist
from player.queue import FileAttente
from player.stack import Pile


MAX_HISTORIQUE = 100  # morceaux d'historique conservés par `exporter`


class Lecteur:
    """Simule la lecture pour un utilisateur.

    - `ajouter_a_la_file` : file FIFO normale.
    - `jouer_ensuite` : file prioritaire, passe avant la file normale.
    - `suivant` / `precedent` : deux piles, comme les boutons d'un navigateur
      (historique en arrière, morceaux à rejouer en avant).
    - `compteurs` : nombre d'écoutes par id de morceau (table de hachage).
    """

    def __init__(self):
        self.en_cours = None
        self.file = FileAttente()
        self.prioritaire = FilePriorite()
        self.historique = Pile()
        self.a_rejouer = Pile()
        self.compteurs = TableHachage()
        self.playlists = TableHachage()
        self._par_id = TableHachage()

    # --- file de lecture ------------------------------------------------
    def ajouter_a_la_file(self, morceau):
        self.file.enfiler(morceau)

    def jouer_ensuite(self, morceau, priorite=1):
        self.prioritaire.ajouter(morceau, priorite)

    def charger_playlist(self, playlist):
        for morceau in playlist:
            self.file.enfiler(morceau)

    def suivant(self):
        """Passe au morceau suivant. Renvoie None s'il n'y a plus rien.

        Ordre : morceaux quittés par `precedent`, puis file prioritaire, puis file normale.
        """
        if not self.a_rejouer.est_vide():
            prochain = self.a_rejouer.depiler()
        elif not self.prioritaire.est_vide():
            prochain = self.prioritaire.extraire()
        elif not self.file.est_vide():
            prochain = self.file.defiler()
        else:
            return None
        if self.en_cours is not None:
            self.historique.empiler(self.en_cours)
        self._jouer(prochain)
        return prochain

    def precedent(self):
        """Revient au morceau précédent ; le morceau en cours sera rejoué par `suivant`."""
        if self.historique.est_vide():
            return None
        if self.en_cours is not None:
            self.a_rejouer.empiler(self.en_cours)
        self._jouer(self.historique.depiler())
        return self.en_cours

    def _jouer(self, morceau):
        self.en_cours = morceau
        self.compteurs.incrementer(morceau.id)
        self._par_id[morceau.id] = morceau

    # --- playlists ------------------------------------------------------
    def creer_playlist(self, nom, morceaux=()):
        playlist = Playlist(nom, morceaux)
        self.playlists[nom] = playlist
        return playlist

    # --- sauvegarde -----------------------------------------------------
    def exporter(self):
        """État complet sous forme d'ids, convertible en JSON. O(n)."""
        return {
            "en_cours": self.en_cours.id if self.en_cours else None,
            "file": [m.id for m in self.file],
            "prioritaire": [[m.id, p] for m, p in self.prioritaire.avec_priorites()],
            "historique": [m.id for m in self.historique][:MAX_HISTORIQUE],
            "a_rejouer": [m.id for m in self.a_rejouer],
            "compteurs": [[mid, nb] for mid, nb in self.compteurs.items()],
            "playlists": [[nom, [m.id for m in pl]] for nom, pl in self.playlists.items()],
        }

    @classmethod
    def restaurer(cls, etat, par_id):
        """Reconstruit un lecteur depuis `exporter`. Les ids inconnus sont ignorés. O(n)."""
        def morceaux(ids):
            return [par_id[i] for i in ids if i in par_id]

        lec = cls()
        lec.en_cours = par_id.get(etat["en_cours"])
        lec.file = FileAttente(morceaux(etat["file"]))
        for mid, priorite in etat["prioritaire"]:
            if mid in par_id:
                lec.jouer_ensuite(par_id[mid], int(priorite))
        # Les piles sont exportées du sommet vers le fond : on rempile à l'envers.
        lec.historique = Pile(reversed(morceaux(etat["historique"])))
        lec.a_rejouer = Pile(reversed(morceaux(etat["a_rejouer"])))
        for mid, nb in etat["compteurs"]:
            if mid in par_id:
                lec.compteurs[mid] = int(nb)
                lec._par_id[mid] = par_id[mid]
        for nom, ids in etat["playlists"]:
            lec.creer_playlist(str(nom), morceaux(ids))
        return lec

    # --- statistiques ---------------------------------------------------
    def top(self, k=10):
        """Les k morceaux les plus écoutés : liste de (morceau, nb_ecoutes). O(n log k)."""
        meilleurs = top_k(self.compteurs.items(), k, cle=lambda item: item[1])
        return [(self._par_id[mid], nb) for mid, nb in meilleurs]
