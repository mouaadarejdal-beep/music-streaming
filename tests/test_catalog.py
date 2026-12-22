import unittest

from catalog.bst import ABRCatalogue, construire_abr
from catalog.merge_servers import fusionner_classements
from catalog.search import recherche_naive, recherche_titre
from catalog.sorting import tri_fusion
from data.generator import generer_catalogue
from models import Morceau


def m(id, artiste="A", duree=200, titre="t"):
    return Morceau(id=id, titre=titre, artiste=artiste, album="x", duree=duree, genre="Pop")


class TestGenerateur(unittest.TestCase):
    def test_taille_ids_et_reproductibilite(self):
        a = generer_catalogue(500, seed=1)
        b = generer_catalogue(500, seed=1)
        self.assertEqual(len(a), 500)
        self.assertEqual([x.id for x in a], list(range(500)))
        self.assertEqual(a, b)

    def test_initiales_variees(self):
        cat = generer_catalogue(2000, seed=2)
        initiales = {x.artiste[0] for x in cat}
        self.assertGreater(len(initiales), 5)

    def test_durees(self):
        self.assertTrue(all(120 <= x.duree <= 360 for x in generer_catalogue(300, seed=3)))


class TestRecherche(unittest.TestCase):
    def test_naive_et_abr_concordent(self):
        cat = generer_catalogue(3000, seed=4)
        abr = construire_abr(cat)
        for artiste in {x.artiste for x in cat[:50]}:
            self.assertEqual(
                sorted(x.id for x in abr.rechercher_artiste(artiste)),
                sorted(x.id for x in recherche_naive(cat, artiste)),
            )

    def test_absent_et_casse(self):
        abr = construire_abr([m(0, "Bob"), m(1, "alice")])
        self.assertEqual(abr.rechercher_artiste("zed"), [])
        self.assertEqual(len(abr.rechercher_artiste("ALICE")), 1)
        self.assertEqual(ABRCatalogue().rechercher_artiste("x"), [])

    def test_recherche_titre(self):
        cat = [m(0, titre="Nuit Bleue"), m(1, titre="Soleil")]
        self.assertEqual([x.id for x in recherche_titre(cat, "nuit")], [0])


class TestABR(unittest.TestCase):
    def test_intervalle(self):
        noms = ["Delta", "alpha", "Charlie", "bravo", "Echo", "Zulu", "Carl"]
        abr = construire_abr([m(i, n) for i, n in enumerate(noms)])
        self.assertEqual(abr.lister_entre_lettres("B", "D"), ["bravo", "Carl", "Charlie", "Delta"])
        self.assertEqual(abr.lister_entre_lettres("f", "y"), [])
        self.assertEqual(abr.lister_entre_lettres("a", "z"), sorted(noms, key=str.lower))

    def test_hauteur(self):
        abr = ABRCatalogue()
        self.assertEqual(abr.hauteur(), 0)
        abr.inserer(m(0, "M"))
        self.assertEqual(abr.hauteur(), 1)
        for i, n in enumerate(["F", "T", "A"]):
            abr.inserer(m(i + 1, n))
        self.assertEqual(abr.hauteur(), 3)
        self.assertEqual(abr.nb_artistes, 4)

    def test_arbre_degenere_sans_recursion(self):
        # 5000 artistes insérés dans l'ordre : hauteur 5000, aucune RecursionError.
        abr = construire_abr([m(i, f"art{i:05d}") for i in range(5000)])
        self.assertEqual(abr.hauteur(), 5000)
        self.assertEqual(len(abr.rechercher_artiste("art04999")), 1)
        self.assertEqual(len(abr.lister_entre_lettres("a", "a")), 5000)


class TestTri(unittest.TestCase):
    def test_conforme_a_sorted(self):
        cat = generer_catalogue(1000, seed=5)
        for cle in ("titre", "duree", "artiste"):
            attendu = sorted(cat, key=lambda x: (getattr(x, cle).lower() if cle != "duree" else x.duree))
            self.assertEqual(tri_fusion(cat, cle=cle), attendu)

    def test_decroissant_stable(self):
        cat = [m(0, duree=100), m(1, duree=300), m(2, duree=100), m(3, duree=300)]
        self.assertEqual([x.id for x in tri_fusion(cat, "duree", decroissant=True)], [1, 3, 0, 2])

    def test_vide_et_entree_intacte(self):
        self.assertEqual(tri_fusion([]), [])
        cat = [m(1, titre="b"), m(0, titre="a")]
        tri_fusion(cat)
        self.assertEqual([x.id for x in cat], [1, 0])


class TestFusionServeurs(unittest.TestCase):
    def test_fusion_k_classements(self):
        cat = generer_catalogue(100, seed=6)
        serveurs = [tri_fusion(cat[i:i + 20], "duree", True) for i in range(0, 100, 20)]
        glob = fusionner_classements(serveurs, "duree", True)
        self.assertEqual(len(glob), 100)
        self.assertEqual([x.duree for x in glob], sorted((x.duree for x in cat), reverse=True))

    def test_cas_limites(self):
        self.assertEqual(fusionner_classements([]), [])
        un = [m(0, duree=5)]
        self.assertEqual(fusionner_classements([un]), un)


if __name__ == "__main__":
    unittest.main()
