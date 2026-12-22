"""Playlist par liste doublement chaînée."""


class _Noeud:
    __slots__ = ("morceau", "precedent", "suivant")

    def __init__(self, morceau):
        self.morceau = morceau
        self.precedent = None
        self.suivant = None


class Playlist:
    """Liste doublement chaînée de morceaux.

    Ajout/retrait aux extrémités en O(1) ; accès par position ou par id en O(n).
    """

    def __init__(self, nom, morceaux=()):
        self.nom = nom
        self._tete = None
        self._queue = None
        self._taille = 0
        for m in morceaux:
            self.ajouter(m)

    # --- ajout ---------------------------------------------------------
    def ajouter(self, morceau):
        """Ajoute en fin. O(1)."""
        noeud = _Noeud(morceau)
        if self._queue is None:
            self._tete = self._queue = noeud
        else:
            noeud.precedent = self._queue
            self._queue.suivant = noeud
            self._queue = noeud
        self._taille += 1

    def ajouter_debut(self, morceau):
        """Ajoute en tête. O(1)."""
        noeud = _Noeud(morceau)
        if self._tete is None:
            self._tete = self._queue = noeud
        else:
            noeud.suivant = self._tete
            self._tete.precedent = noeud
            self._tete = noeud
        self._taille += 1

    def inserer(self, position, morceau):
        """Insère à la position donnée (0 = tête, len = fin). O(n)."""
        if not 0 <= position <= self._taille:
            raise IndexError("position hors de la playlist")
        if position == 0:
            self.ajouter_debut(morceau)
        elif position == self._taille:
            self.ajouter(morceau)
        else:
            apres = self._noeud_a(position)
            noeud = _Noeud(morceau)
            noeud.precedent = apres.precedent
            noeud.suivant = apres
            apres.precedent.suivant = noeud
            apres.precedent = noeud
            self._taille += 1

    # --- retrait -------------------------------------------------------
    def supprimer(self, morceau_id):
        """Retire la première occurrence du morceau d'id donné. O(n). Renvoie le morceau."""
        noeud = self._noeud_id(morceau_id)
        if noeud is None:
            raise KeyError(morceau_id)
        self._detacher(noeud)
        return noeud.morceau

    def deplacer(self, morceau_id, nouvelle_position):
        """Déplace un morceau à une nouvelle position. O(n)."""
        if not 0 <= nouvelle_position < self._taille:
            raise IndexError("position hors de la playlist")
        morceau = self.supprimer(morceau_id)
        self.inserer(nouvelle_position, morceau)

    def inverser(self):
        """Inverse l'ordre en place. O(n)."""
        courant = self._tete
        while courant is not None:
            courant.precedent, courant.suivant = courant.suivant, courant.precedent
            courant = courant.precedent
        self._tete, self._queue = self._queue, self._tete

    # --- consultation --------------------------------------------------
    def contient(self, morceau_id):
        return self._noeud_id(morceau_id) is not None

    def duree_totale(self):
        return sum(m.duree for m in self)

    def __getitem__(self, position):
        if not 0 <= position < self._taille:
            raise IndexError("position hors de la playlist")
        return self._noeud_a(position).morceau

    def __len__(self):
        return self._taille

    def __iter__(self):
        courant = self._tete
        while courant is not None:
            yield courant.morceau
            courant = courant.suivant

    def __reversed__(self):
        courant = self._queue
        while courant is not None:
            yield courant.morceau
            courant = courant.precedent

    def __repr__(self):
        return f"Playlist({self.nom!r}, {self._taille} morceaux)"

    # --- interne -------------------------------------------------------
    def _noeud_a(self, position):
        # On part de l'extrémité la plus proche.
        if position < self._taille // 2:
            courant = self._tete
            for _ in range(position):
                courant = courant.suivant
        else:
            courant = self._queue
            for _ in range(self._taille - 1 - position):
                courant = courant.precedent
        return courant

    def _noeud_id(self, morceau_id):
        courant = self._tete
        while courant is not None:
            if courant.morceau.id == morceau_id:
                return courant
            courant = courant.suivant
        return None

    def _detacher(self, noeud):
        if noeud.precedent is None:
            self._tete = noeud.suivant
        else:
            noeud.precedent.suivant = noeud.suivant
        if noeud.suivant is None:
            self._queue = noeud.precedent
        else:
            noeud.suivant.precedent = noeud.precedent
        noeud.precedent = noeud.suivant = None
        self._taille -= 1
