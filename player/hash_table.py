"""Table de hachage à chaînage séparé, avec fonction de hachage écrite à la main."""

_MOD = (1 << 61) - 1  # nombre premier de Mersenne
_BASE = 31


def hacher(cle):
    """Hachage déterministe pour int, str, bool, tuple (indépendant de PYTHONHASHSEED)."""
    if isinstance(cle, bool):
        return int(cle)
    if isinstance(cle, int):
        return cle % _MOD
    if isinstance(cle, str):
        h = 0
        for c in cle:
            h = (h * _BASE + ord(c)) % _MOD
        return h
    if isinstance(cle, tuple):
        h = 7
        for elt in cle:
            h = (h * 1_000_003 + hacher(elt)) % _MOD
        return h
    raise TypeError(f"type de clé non supporté : {type(cle).__name__}")


_ABSENT = object()


class TableHachage:
    """Association clé → valeur. Opérations en O(1) en moyenne.

    Chaque alvéole est une liste de couples [clé, valeur]. Quand le facteur de
    charge dépasse 0,75, le nombre d'alvéoles double (rehachage en O(n)).
    """

    FACTEUR_MAX = 0.75

    def __init__(self, capacite=8):
        capacite = max(1, capacite)
        self._alveoles = [[] for _ in range(capacite)]
        self._taille = 0

    def _index(self, cle, nb=None):
        return hacher(cle) % (nb or len(self._alveoles))

    def _trouver(self, cle):
        for couple in self._alveoles[self._index(cle)]:
            if couple[0] == cle:
                return couple
        return None

    def __setitem__(self, cle, valeur):
        couple = self._trouver(cle)
        if couple is not None:
            couple[1] = valeur
            return
        self._alveoles[self._index(cle)].append([cle, valeur])
        self._taille += 1
        if self._taille > self.FACTEUR_MAX * len(self._alveoles):
            self._redimensionner(2 * len(self._alveoles))

    def __getitem__(self, cle):
        couple = self._trouver(cle)
        if couple is None:
            raise KeyError(cle)
        return couple[1]

    def get(self, cle, defaut=None):
        couple = self._trouver(cle)
        return defaut if couple is None else couple[1]

    def __contains__(self, cle):
        return self._trouver(cle) is not None

    def __delitem__(self, cle):
        alveole = self._alveoles[self._index(cle)]
        for i, couple in enumerate(alveole):
            if couple[0] == cle:
                alveole.pop(i)
                self._taille -= 1
                return
        raise KeyError(cle)

    def pop(self, cle, defaut=_ABSENT):
        couple = self._trouver(cle)
        if couple is None:
            if defaut is _ABSENT:
                raise KeyError(cle)
            return defaut
        del self[cle]
        return couple[1]

    def incrementer(self, cle, pas=1):
        """Ajoute pas au compteur de cle (0 si absent) et renvoie la nouvelle valeur."""
        couple = self._trouver(cle)
        if couple is not None:
            couple[1] += pas
            return couple[1]
        self[cle] = pas
        return pas

    def cles(self):
        for alveole in self._alveoles:
            for cle, _ in alveole:
                yield cle

    def valeurs(self):
        for alveole in self._alveoles:
            for _, valeur in alveole:
                yield valeur

    def items(self):
        for alveole in self._alveoles:
            for cle, valeur in alveole:
                yield cle, valeur

    __iter__ = cles

    def __len__(self):
        return self._taille

    @property
    def capacite(self):
        return len(self._alveoles)

    def facteur_charge(self):
        return self._taille / len(self._alveoles)

    def _redimensionner(self, nouvelle_capacite):
        anciennes = self._alveoles
        self._alveoles = [[] for _ in range(nouvelle_capacite)]
        for alveole in anciennes:
            for couple in alveole:
                self._alveoles[self._index(couple[0], nouvelle_capacite)].append(couple)

    def __repr__(self):
        return "TableHachage({" + ", ".join(f"{k!r}: {v!r}" for k, v in self.items()) + "})"
