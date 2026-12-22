"""File d'attente FIFO par liste simplement chaînée."""


class _Maillon:
    __slots__ = ("valeur", "suivant")

    def __init__(self, valeur):
        self.valeur = valeur
        self.suivant = None


class FileAttente:
    """File FIFO : enfiler en queue, défiler en tête, tout en O(1)."""

    def __init__(self, elements=()):
        self._tete = None
        self._queue = None
        self._taille = 0
        for e in elements:
            self.enfiler(e)

    def enfiler(self, valeur):
        maillon = _Maillon(valeur)
        if self._queue is None:
            self._tete = maillon
        else:
            self._queue.suivant = maillon
        self._queue = maillon
        self._taille += 1

    def defiler(self):
        if self._tete is None:
            raise IndexError("defiler sur une file vide")
        maillon = self._tete
        self._tete = maillon.suivant
        if self._tete is None:
            self._queue = None
        self._taille -= 1
        return maillon.valeur

    def premier(self):
        if self._tete is None:
            raise IndexError("premier sur une file vide")
        return self._tete.valeur

    def est_vide(self):
        return self._taille == 0

    def vider(self):
        self._tete = self._queue = None
        self._taille = 0

    def __len__(self):
        return self._taille

    def __iter__(self):
        courant = self._tete
        while courant is not None:
            yield courant.valeur
            courant = courant.suivant

    def __repr__(self):
        return f"FileAttente({list(self)!r})"
