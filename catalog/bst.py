"""Arbre binaire de recherche du catalogue, indexé par nom d'artiste."""


class NoeudABR:
    __slots__ = ("artiste", "cle", "morceaux", "gauche", "droite")

    def __init__(self, morceau):
        self.artiste = morceau.artiste
        self.cle = morceau.artiste.lower()
        self.morceaux = [morceau]
        self.gauche = None
        self.droite = None


class ABRCatalogue:
    def __init__(self):
        self.racine = None
        self.nb_artistes = 0

    def inserer(self, morceau):
        """Insère un morceau. O(h), itératif pour supporter les arbres dégénérés."""
        cle = morceau.artiste.lower()
        if self.racine is None:
            self.racine = NoeudABR(morceau)
            self.nb_artistes = 1
            return

        courant = self.racine
        while True:
            if cle == courant.cle:
                courant.morceaux.append(morceau)
                return
            if cle < courant.cle:
                if courant.gauche is None:
                    courant.gauche = NoeudABR(morceau)
                    self.nb_artistes += 1
                    return
                courant = courant.gauche
            else:
                if courant.droite is None:
                    courant.droite = NoeudABR(morceau)
                    self.nb_artistes += 1
                    return
                courant = courant.droite

    def rechercher_artiste(self, artiste_recherche):
        """Retourne la liste des morceaux d'un artiste, ou [] s'il est absent. O(h)."""
        cible = artiste_recherche.lower()
        courant = self.racine
        while courant is not None:
            if cible == courant.cle:
                return courant.morceaux
            courant = courant.gauche if cible < courant.cle else courant.droite
        return []

    def lister_entre_lettres(self, lettre_debut, lettre_fin):
        """Artistes dont l'initiale est entre les deux lettres (incluses), triés. O(h + k)."""
        debut = lettre_debut.lower()
        fin = lettre_fin.lower()
        resultats = []
        pile = []
        courant = self.racine
        # Parcours infixe itératif, élagué par l'initiale.
        while pile or courant is not None:
            while courant is not None:
                pile.append(courant)
                courant = courant.gauche if courant.cle[0] >= debut else None
            noeud = pile.pop()
            initiale = noeud.cle[0]
            if debut <= initiale <= fin:
                resultats.append(noeud.artiste)
            courant = noeud.droite if initiale <= fin else None
        return resultats

    def hauteur(self):
        """Hauteur de l'arbre (0 si vide, 1 pour une racine seule). O(n), itératif."""
        if self.racine is None:
            return 0
        hauteur = 0
        niveau = [self.racine]
        while niveau:
            hauteur += 1
            suivant = []
            for noeud in niveau:
                if noeud.gauche is not None:
                    suivant.append(noeud.gauche)
                if noeud.droite is not None:
                    suivant.append(noeud.droite)
            niveau = suivant
        return hauteur


def construire_abr(catalogue):
    """Construit un ABR à partir d'une liste de morceaux."""
    abr = ABRCatalogue()
    for morceau in catalogue:
        abr.inserer(morceau)
    return abr
