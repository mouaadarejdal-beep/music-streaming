class NoeudABR:
    def __init__(self, morceau):
        self.artiste = morceau["artiste"]
        self.morceaux = [morceau]
        self.gauche = None
        self.droite = None


class ABRCatalogue:
    def __init__(self):
        self.racine = None

    def inserer(self, morceau):
        """Insère un morceau dans l'ABR trié par nom d'artiste."""
        self.racine = self._inserer_rec(self.racine, morceau)

    def _inserer_rec(self, noeud, morceau):
        if noeud is None:
            return NoeudABR(morceau)

        artiste_nouveau = morceau["artiste"]
        if artiste_nouveau.lower() < noeud.artiste.lower():
            noeud.gauche = self._inserer_rec(noeud.gauche, morceau)
        elif artiste_nouveau.lower() > noeud.artiste.lower():
            noeud.droite = self._inserer_rec(noeud.droite, morceau)
        else:
            noeud.morceaux.append(morceau)

        return noeud

    def rechercher_artiste(self, artiste_recherche):
        """Retourne la liste des morceaux d'un artiste, ou [] s'il est absent."""
        courant = self.racine
        cible = artiste_recherche.lower()

        while courant is not None:
            actuel = courant.artiste.lower()
            if cible == actuel:
                return courant.morceaux
            if cible < actuel:
                courant = courant.gauche
            else:
                courant = courant.droite

        return []

    def lister_entre_lettres(self, lettre_debut, lettre_fin):
        """Retourne les artistes dont le nom commence entre lettre_debut et lettre_fin (inclus)."""
        debut = lettre_debut.lower()
        fin = lettre_fin.lower()
        resultats = []
        self._parcours_intervalle(self.racine, debut, fin, resultats)
        return resultats

    def _parcours_intervalle(self, noeud, debut, fin, resultats):
        if noeud is None:
            return

        initiale = noeud.artiste[0].lower()

        if initiale >= debut:
            self._parcours_intervalle(noeud.gauche, debut, fin, resultats)

        if debut <= initiale <= fin:
            resultats.append(noeud.artiste)

        if initiale <= fin:
            self._parcours_intervalle(noeud.droite, debut, fin, resultats)
    def hauteur(self):
        """Retourne la hauteur de l'arbre (0 si vide, 1 pour une seule racine)."""
        return self._hauteur_rec(self.racine)

    def _hauteur_rec(self, noeud):
        if noeud is None:
            return 0
        return 1 + max(self._hauteur_rec(noeud.gauche), self._hauteur_rec(noeud.droite))
if __name__ == "__main__":
    from catalogue import generer_catalogue

    morceaux = generer_catalogue(200)
    abr = ABRCatalogue()

    for m in morceaux:
        abr.inserer(m)

    trouves = abr.rechercher_artiste("Artiste 42")
    entre_a_c = abr.lister_entre_lettres("A", "C")

    print(f"Morceaux trouvés pour 'Artiste 42' : {len(trouves)}")
    print(f"Artistes de A à C ({len(entre_a_c)}) : {entre_a_c[:8]}")
    import time

    taille_test = 1_000
    base = generer_catalogue(taille_test)

    abr_aleatoire = ABRCatalogue()
    for m in base:
        abr_aleatoire.inserer(m)

    tries = sorted(base, key=lambda m: m["artiste"].lower())
    abr_trie = ABRCatalogue()
    for m in tries:
        abr_trie.inserer(m)

    t0 = time.perf_counter()
    abr_aleatoire.rechercher_artiste("Artiste 499")
    t_alea_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    abr_trie.rechercher_artiste("Artiste 499")
    t_trie_ms = (time.perf_counter() - t0) * 1000

    print(f"Aléatoire -> hauteur: {abr_aleatoire.hauteur()} | recherche: {t_alea_ms:.4f} ms")
    print(f"Déjà trié -> hauteur: {abr_trie.hauteur()} | recherche: {t_trie_ms:.4f} ms")