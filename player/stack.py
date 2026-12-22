"""Pile LIFO par liste simplement chaînée (historique de lecture)."""


class _Maillon:
    __slots__ = ("valeur", "suivant")

    def __init__(self, valeur, suivant):
        self.valeur = valeur
        self.suivant = suivant


class Pile:
    """Pile LIFO : empiler et dépiler au sommet en O(1)."""

    def __init__(self, elements=()):
        self._sommet = None
        self._taille = 0
        for e in elements:
            self.empiler(e)

    def empiler(self, valeur):
        self._sommet = _Maillon(valeur, self._sommet)
        self._taille += 1

    def depiler(self):
        if self._sommet is None:
            raise IndexError("depiler sur une pile vide")
        maillon = self._sommet
        self._sommet = maillon.suivant
        self._taille -= 1
        return maillon.valeur

    def sommet(self):
        if self._sommet is None:
            raise IndexError("sommet d'une pile vide")
        return self._sommet.valeur

    def est_vide(self):
        return self._taille == 0

    def __len__(self):
        return self._taille

    def __iter__(self):
        """Du sommet (plus récent) vers le fond (plus ancien)."""
        courant = self._sommet
        while courant is not None:
            yield courant.valeur
            courant = courant.suivant

    def __repr__(self):
        return f"Pile({list(self)!r})"
