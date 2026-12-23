"""Tas binaire, file de priorité et top-k."""


def _identite(x):
    return x


class Tas:
    """Tas binaire dans un tableau. min=True : tas-min ; min=False : tas-max.

    `cle` extrait la valeur comparée de chaque élément.
    inserer / extraire : O(log n) ; sommet : O(1).
    """

    def __init__(self, cle=None, min=True, elements=()):
        self._cle = cle or _identite
        self._min = min
        self._t = list(elements)
        # Construction en O(n) par tamisage de bas en haut.
        for i in range(len(self._t) // 2 - 1, -1, -1):
            self._descendre(i)

    def _avant(self, a, b):
        """Vrai si a doit être plus haut que b dans le tas."""
        ca, cb = self._cle(a), self._cle(b)
        return ca < cb if self._min else ca > cb

    def inserer(self, element):
        self._t.append(element)
        self._monter(len(self._t) - 1)

    def extraire(self):
        if not self._t:
            raise IndexError("extraire sur un tas vide")
        racine = self._t[0]
        dernier = self._t.pop()
        if self._t:
            self._t[0] = dernier
            self._descendre(0)
        return racine

    def remplacer(self, element):
        """Extrait la racine puis insère element, en un seul tamisage. O(log n)."""
        if not self._t:
            raise IndexError("remplacer sur un tas vide")
        racine = self._t[0]
        self._t[0] = element
        self._descendre(0)
        return racine

    def sommet(self):
        if not self._t:
            raise IndexError("sommet d'un tas vide")
        return self._t[0]

    def est_vide(self):
        return not self._t

    def __len__(self):
        return len(self._t)

    def _monter(self, i):
        t = self._t
        while i > 0:
            parent = (i - 1) // 2
            if not self._avant(t[i], t[parent]):
                break
            t[i], t[parent] = t[parent], t[i]
            i = parent

    def _descendre(self, i):
        t = self._t
        n = len(t)
        while True:
            g = 2 * i + 1
            d = g + 1
            meilleur = i
            if g < n and self._avant(t[g], t[meilleur]):
                meilleur = g
            if d < n and self._avant(t[d], t[meilleur]):
                meilleur = d
            if meilleur == i:
                return
            t[i], t[meilleur] = t[meilleur], t[i]
            i = meilleur


class FilePriorite:
    """File de priorité max : la plus grande priorité sort d'abord.

    À priorité égale, l'ordre d'arrivée est respecté (FIFO).
    """

    def __init__(self):
        self._tas = Tas(cle=lambda e: (e[0], -e[1]), min=False)
        self._compteur = 0

    def ajouter(self, element, priorite):
        self._tas.inserer((priorite, self._compteur, element))
        self._compteur += 1

    def extraire(self):
        return self._tas.extraire()[2]

    def sommet(self):
        return self._tas.sommet()[2]

    def est_vide(self):
        return self._tas.est_vide()

    def en_ordre(self):
        """Éléments dans l'ordre où ils sortiraient, sans modifier la file. O(n log n)."""
        return [element for element, _ in self.avec_priorites()]

    def avec_priorites(self):
        """Comme `en_ordre`, mais renvoie des couples (élément, priorité). O(n log n)."""
        copie = Tas(cle=self._tas._cle, min=False, elements=self._tas._t)
        couples = []
        while not copie.est_vide():
            priorite, _, element = copie.extraire()
            couples.append((element, priorite))
        return couples

    def __len__(self):
        return len(self._tas)


def top_k(elements, k, cle=None):
    """Les k plus grands éléments selon cle, du plus grand au plus petit. O(n log k).

    Tas-min de taille k : sa racine est le plus petit des k meilleurs vus.
    """
    if k <= 0:
        return []
    cle = cle or _identite
    tas = Tas(cle=lambda e: (e[0], -e[1]), min=True)
    for rang, e in enumerate(elements):
        entree = (cle(e), rang, e)
        if len(tas) < k:
            tas.inserer(entree)
        elif entree[0] > tas.sommet()[0]:
            tas.remplacer(entree)
    resultat = []
    while tas:
        resultat.append(tas.extraire()[2])
    resultat.reverse()
    return resultat
