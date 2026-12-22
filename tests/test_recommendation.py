import itertools
import random
import unittest

from data.generator import (
    generer_catalogue,
    generer_historique,
    generer_utilisateurs,
    genre_principal_par_artiste,
)
from models import Ecoute, Morceau
from recommendation.dynamic import playlist_optimale
from recommendation.graph import INFINI, Graphe
from recommendation.greedy import playlist_gloutonne
from recommendation.recommend import MoteurRecommandation


def m(id, duree, artiste="A"):
    return Morceau(id=id, titre=f"t{id}", artiste=artiste, album="x", duree=duree, genre="Pop")


def force_brute(candidats, duree_max, score):
    meilleur = 0
    for r in range(len(candidats) + 1):
        for combo in itertools.combinations(candidats, r):
            if sum(x.duree for x in combo) <= duree_max:
                meilleur = max(meilleur, sum(score(x) for x in combo))
    return meilleur


class TestDonnees(unittest.TestCase):
    def test_utilisateurs_et_historique(self):
        cat = generer_catalogue(2000, seed=1)
        users = generer_utilisateurs(30, cat, seed=2)
        hist = generer_historique(users, cat, ecoutes_par_utilisateur=40, seed=3)
        self.assertEqual(len(hist), 30 * 40)
        for u in users:
            self.assertTrue(1 <= len(u.genres_preferes) <= 2)
            self.assertTrue(3 <= len(u.artistes_favoris) <= 8)
            heures = [e.horodatage for e in hist if e.utilisateur_id == u.id]
            self.assertEqual(heures, sorted(heures))
        self.assertTrue(all(0 <= e.morceau_id < 2000 for e in hist))
        self.assertEqual(hist, generer_historique(users, cat, 40, seed=3))


class TestPlaylists(unittest.TestCase):
    def setUp(self):
        rng = random.Random(7)
        self.cands = [m(i, rng.randint(120, 360)) for i in range(12)]
        self.scores = {x.id: rng.randint(1, 100) for x in self.cands}
        self.score = lambda x: self.scores[x.id]

    def test_dp_optimale_avec_score(self):
        choix, duree, total = playlist_optimale(self.cands, 900, self.score)
        self.assertLessEqual(duree, 900)
        self.assertEqual(total, force_brute(self.cands, 900, self.score))
        self.assertEqual(total, sum(self.score(x) for x in choix))

    def test_dp_remplissage(self):
        choix, duree, _ = playlist_optimale(self.cands, 1000)
        self.assertEqual(duree, force_brute(self.cands, 1000, lambda x: x.duree))

    def test_glouton_jamais_meilleur(self):
        for limite in (500, 900, 1500):
            _, dg, sg = playlist_gloutonne(self.cands, limite, self.score)
            _, dd, sd = playlist_optimale(self.cands, limite, self.score)
            self.assertLessEqual(dg, limite)
            self.assertLessEqual(sg, sd)
            _, dg, _ = playlist_gloutonne(self.cands, limite)
            _, dd, _ = playlist_optimale(self.cands, limite)
            self.assertLessEqual(dg, dd)

    def test_glouton_peut_echouer(self):
        # Le glouton prend 400 en premier et ne peut plus rien ajouter ; l'optimum est 300 + 300.
        cands = [m(0, 400), m(1, 300), m(2, 300)]
        self.assertEqual(playlist_gloutonne(cands, 600)[1], 400)
        self.assertEqual(playlist_optimale(cands, 600)[1], 600)

    def test_pas_reste_valide(self):
        choix, duree, _ = playlist_optimale(self.cands, 1000, pas=10)
        self.assertLessEqual(duree, 1000)

    def test_cas_limites(self):
        self.assertEqual(playlist_optimale([], 3600), ([], 0, 0))
        self.assertEqual(playlist_optimale([m(0, 500)], 100), ([], 0, 0))
        self.assertEqual(playlist_gloutonne([m(0, 500)], 100), ([], 0, 0))


class TestGraphe(unittest.TestCase):
    def setUp(self):
        g = Graphe()
        for u, v, p in [("a", "b", 4), ("a", "c", 1), ("c", "b", 2), ("b", "d", 5), ("c", "d", 8), ("x", "y", 1)]:
            g.ajouter_arete(u, v, p)
        self.g = g

    def test_structure(self):
        self.assertEqual(self.g.nb_sommets(), 6)
        self.assertEqual(self.g.nb_aretes(), 6)
        self.assertEqual(self.g.poids("b", "a"), 4)
        self.g.ajouter_arete("a", "b", 1, cumuler=True)
        self.assertEqual(self.g.poids("a", "b"), 5)
        self.g.ajouter_arete("a", "a", 3)
        self.assertIsNone(self.g.poids("a", "a"))

    def test_dijkstra(self):
        self.assertEqual(self.g.plus_court_chemin("a", "d"), (8, ["a", "c", "b", "d"]))
        self.assertEqual(self.g.plus_court_chemin("a", "a"), (0, ["a"]))
        self.assertEqual(self.g.plus_court_chemin("a", "x"), (INFINI, []))
        self.assertEqual(self.g.plus_court_chemin("a", "inconnu"), (INFINI, []))

    def test_bfs_et_composantes(self):
        self.assertEqual(set(self.g.parcours_largeur("a")), {"a", "b", "c", "d"})
        self.assertEqual(self.g.parcours_largeur("a")[0], "a")
        comps = self.g.composantes()
        self.assertEqual([sorted(c) for c in comps], [["a", "b", "c", "d"], ["x", "y"]])
        # Avec un seuil de 4, seules les arêtes a-b (4), b-d (5) et c-d (8) restent.
        self.assertEqual(sorted(map(sorted, self.g.composantes(seuil=4))), [["a", "b", "c", "d"], ["x"], ["y"]])


    def test_propagation_etiquettes(self):
        # Deux cliques fortes reliées par une arête faible : deux communautés.
        g = Graphe()
        for groupe in (["a", "b", "c", "d"], ["w", "x", "y", "z"]):
            for u, v in itertools.combinations(groupe, 2):
                g.ajouter_arete(u, v, 5)
        g.ajouter_arete("d", "w", 1)
        g.ajouter_sommet("isole")
        comms = sorted(map(sorted, g.propagation_etiquettes()))
        self.assertEqual(comms, [["a", "b", "c", "d"], ["isole"], ["w", "x", "y", "z"]])


class TestMoteur(unittest.TestCase):
    def test_petit_scenario(self):
        cat = [m(0, 200, "A"), m(1, 200, "B"), m(2, 200, "C"), m(3, 200, "B"), m(4, 200, "D")]
        hist = [
            Ecoute(1, 0, 1), Ecoute(1, 1, 2),  # u1 : A, B
            Ecoute(2, 0, 1), Ecoute(2, 1, 2), Ecoute(2, 1, 3),  # u2 : A, B
            Ecoute(3, 1, 1), Ecoute(3, 2, 2),  # u3 : B, C
            Ecoute(4, 0, 1),  # u4 : A seulement
        ]
        mot = MoteurRecommandation(cat, hist)
        self.assertEqual(mot.graphe.poids("A", "B"), 2)
        self.assertEqual(mot.top_morceaux(1)[0], (cat[1], 4))
        self.assertEqual(mot.artistes_similaires("B", 2), [("A", 2), ("C", 1)])
        # u4 n'écoute que A ; son voisin est B, dont il n'a entendu aucun morceau.
        self.assertEqual([x.id for x in mot.recommander_morceaux(4, k=2)], [1, 3])
        dist, chemin = mot.chemin_entre_artistes("A", "C")
        self.assertEqual(chemin, ["A", "B", "C"])
        self.assertAlmostEqual(dist, 1 / 2 + 1)
        self.assertEqual(sorted(map(sorted, mot.composantes(seuil=2))), [["A", "B"], ["C"]])
        # Utilisateur inconnu : repli sur le top global.
        self.assertEqual(mot.recommander_morceaux(99, k=1), [cat[1]])

    def test_generation_complete(self):
        cat = generer_catalogue(3000, seed=10)
        users = generer_utilisateurs(80, cat, seed=11)
        hist = generer_historique(users, cat, 60, seed=12)
        mot = MoteurRecommandation(cat, hist)
        for u in users[:10]:
            recos = mot.recommander_morceaux(u.id, k=10)
            self.assertEqual(len(recos), 10)
            self.assertEqual(len({x.id for x in recos}), 10)
            self.assertFalse({x.id for x in recos} & mot.deja_ecoutes[u.id])

    def test_communautes_suivent_les_genres(self):
        cat = generer_catalogue(10_000, seed=20)
        users = generer_utilisateurs(300, cat, seed=21)
        mot = MoteurRecommandation(cat, generer_historique(users, cat, 50, seed=22))
        genre_de = genre_principal_par_artiste(cat)
        for comm in mot.communautes()[:6]:
            genres = [genre_de[a] for a in comm]
            dominant = max(set(genres), key=genres.count)
            self.assertGreater(genres.count(dominant) / len(genres), 0.7)


if __name__ == "__main__":
    unittest.main()
