import random
import json
import unittest

from models import Morceau
from player.hash_table import TableHachage, hacher
from player.heap import FilePriorite, Tas, top_k
from player.lecteur import Lecteur
from player.playlist import Playlist
from player.queue import FileAttente
from player.stack import Pile


def m(id, duree=200):
    return Morceau(id=id, titre=f"t{id}", artiste="A", album="x", duree=duree, genre="Pop")


class TestFile(unittest.TestCase):
    def test_fifo(self):
        f = FileAttente([1, 2])
        f.enfiler(3)
        self.assertEqual(len(f), 3)
        self.assertEqual(f.premier(), 1)
        self.assertEqual([f.defiler() for _ in range(3)], [1, 2, 3])
        self.assertTrue(f.est_vide())

    def test_vide_puis_reutilisee(self):
        f = FileAttente()
        with self.assertRaises(IndexError):
            f.defiler()
        with self.assertRaises(IndexError):
            f.premier()
        f.enfiler("a")
        f.defiler()
        f.enfiler("b")  # la queue doit avoir été réinitialisée
        self.assertEqual(list(f), ["b"])


class TestPile(unittest.TestCase):
    def test_lifo(self):
        p = Pile([1, 2, 3])
        self.assertEqual(p.sommet(), 3)
        self.assertEqual(list(p), [3, 2, 1])
        self.assertEqual([p.depiler() for _ in range(3)], [3, 2, 1])
        self.assertTrue(p.est_vide())
        with self.assertRaises(IndexError):
            p.depiler()
        with self.assertRaises(IndexError):
            p.sommet()


class TestPlaylist(unittest.TestCase):
    def ids(self, pl):
        return [x.id for x in pl]

    def test_ajouts_et_insertion(self):
        pl = Playlist("p", [m(1), m(2)])
        pl.ajouter_debut(m(0))
        pl.inserer(3, m(3))
        pl.inserer(1, m(9))
        self.assertEqual(self.ids(pl), [0, 9, 1, 2, 3])
        self.assertEqual([x.id for x in reversed(pl)], [3, 2, 1, 9, 0])
        self.assertEqual(pl[3].id, 2)
        with self.assertRaises(IndexError):
            pl.inserer(10, m(4))

    def test_supprimer_extremites_et_milieu(self):
        pl = Playlist("p", [m(i) for i in range(4)])
        pl.supprimer(0)
        pl.supprimer(3)
        pl.supprimer(1)
        self.assertEqual(self.ids(pl), [2])
        self.assertEqual([x.id for x in reversed(pl)], [2])
        pl.supprimer(2)
        self.assertEqual(len(pl), 0)
        with self.assertRaises(KeyError):
            pl.supprimer(2)

    def test_deplacer_inverser(self):
        pl = Playlist("p", [m(i) for i in range(5)])
        pl.deplacer(0, 4)
        self.assertEqual(self.ids(pl), [1, 2, 3, 4, 0])
        pl.deplacer(4, 0)
        self.assertEqual(self.ids(pl), [4, 1, 2, 3, 0])
        pl.inverser()
        self.assertEqual(self.ids(pl), [0, 3, 2, 1, 4])
        self.assertEqual([x.id for x in reversed(pl)], [4, 1, 2, 3, 0])

    def test_duree_contient(self):
        pl = Playlist("p", [m(1, 100), m(2, 50)])
        self.assertEqual(pl.duree_totale(), 150)
        self.assertTrue(pl.contient(2))
        self.assertFalse(pl.contient(3))


class TestTas(unittest.TestCase):
    def test_tri_par_tas(self):
        rng = random.Random(0)
        valeurs = [rng.randint(0, 1000) for _ in range(500)]
        tas_min = Tas(elements=valeurs)
        self.assertEqual([tas_min.extraire() for _ in range(500)], sorted(valeurs))
        tas_max = Tas(min=False)
        for v in valeurs:
            tas_max.inserer(v)
        self.assertEqual(tas_max.sommet(), max(valeurs))
        self.assertEqual([tas_max.extraire() for _ in range(500)], sorted(valeurs, reverse=True))
        with self.assertRaises(IndexError):
            tas_max.extraire()

    def test_file_priorite_stable(self):
        fp = FilePriorite()
        for nom, prio in [("a", 1), ("b", 5), ("c", 1), ("d", 5)]:
            fp.ajouter(nom, prio)
        self.assertEqual(fp.en_ordre(), ["b", "d", "a", "c"])
        self.assertEqual(len(fp), 4)
        self.assertEqual([fp.extraire() for _ in range(4)], ["b", "d", "a", "c"])

    def test_top_k(self):
        rng = random.Random(1)
        valeurs = [rng.randint(0, 50) for _ in range(1000)]
        self.assertEqual(top_k(valeurs, 10), sorted(valeurs, reverse=True)[:10])
        self.assertEqual(top_k([3, 1], 5), [3, 1])
        self.assertEqual(top_k([3, 1], 0), [])
        # Égalités : l'ordre d'arrivée est conservé.
        paires = [("a", 2), ("b", 3), ("c", 2), ("d", 2)]
        self.assertEqual(top_k(paires, 3, cle=lambda p: p[1]), [("b", 3), ("a", 2), ("c", 2)])


class TestTableHachage(unittest.TestCase):
    def test_operations_de_base(self):
        t = TableHachage()
        t["a"] = 1
        t["b"] = 2
        t["a"] = 3
        self.assertEqual(len(t), 2)
        self.assertEqual(t["a"], 3)
        self.assertIn("b", t)
        self.assertNotIn("z", t)
        self.assertEqual(t.get("z", 0), 0)
        del t["a"]
        self.assertNotIn("a", t)
        with self.assertRaises(KeyError):
            t["a"]
        with self.assertRaises(KeyError):
            del t["a"]
        self.assertEqual(t.pop("b"), 2)
        self.assertEqual(t.pop("b", None), None)

    def test_redimensionnement_et_reference(self):
        t = TableHachage(capacite=2)
        ref = {}
        rng = random.Random(2)
        for _ in range(5000):
            k = rng.choice([rng.randint(0, 2000), f"k{rng.randint(0, 2000)}", (1, rng.randint(0, 50))])
            v = rng.random()
            t[k] = v
            ref[k] = v
        self.assertEqual(len(t), len(ref))
        self.assertLessEqual(t.facteur_charge(), TableHachage.FACTEUR_MAX)
        self.assertEqual(dict(t.items()), ref)
        self.assertEqual(sorted(map(str, t.cles())), sorted(map(str, ref)))

    def test_collisions(self):
        t = TableHachage(capacite=1)
        t.FACTEUR_MAX = 100  # force toutes les clés dans une seule alvéole
        for i in range(50):
            t[i] = i * i
        self.assertEqual(t.capacite, 1)
        self.assertEqual([t[i] for i in range(50)], [i * i for i in range(50)])

    def test_incrementer_et_hachage(self):
        t = TableHachage()
        self.assertEqual(t.incrementer("x"), 1)
        self.assertEqual(t.incrementer("x", 4), 5)
        self.assertEqual(hacher("abc"), hacher("abc"))
        self.assertNotEqual(hacher("ab"), hacher("ba"))
        with self.assertRaises(TypeError):
            hacher([1])


class TestSauvegardeLecteur(unittest.TestCase):
    def test_aller_retour(self):
        par_id = {i: m(i) for i in range(12)}
        lec = Lecteur()
        lec.creer_playlist("P", [par_id[3], par_id[1]])
        for i in range(5):
            lec.ajouter_a_la_file(par_id[i])
        for _ in range(4):
            lec.suivant()
        lec.precedent()
        lec.precedent()
        lec.jouer_ensuite(par_id[8], 1)
        lec.jouer_ensuite(par_id[9], 5)
        lec.jouer_ensuite(par_id[10], 1)
        etat = json.loads(json.dumps(lec.exporter()))
        copie = Lecteur.restaurer(etat, par_id)
        self.assertEqual(copie.exporter(), lec.exporter())
        self.assertEqual([x.id for x in copie.playlists["P"]], [3, 1])
        self.assertEqual(copie.top(3), lec.top(3))
        suite = [lec.suivant() for _ in range(7)]
        self.assertEqual([copie.suivant() for _ in range(7)], suite)
        self.assertEqual([x.id for x in suite[:6]], [2, 3, 9, 8, 10, 4])
        self.assertEqual(copie.precedent(), lec.precedent())

    def test_ids_inconnus_ignores(self):
        etat = Lecteur().exporter()
        etat.update(en_cours=99, file=[99, 1], playlists=[["P", [99, 1]]])
        copie = Lecteur.restaurer(etat, {1: m(1)})
        self.assertIsNone(copie.en_cours)
        self.assertEqual([x.id for x in copie.file], [1])
        self.assertEqual(len(copie.playlists["P"]), 1)


class TestLecteur(unittest.TestCase):
    def test_file_priorite_precedent(self):
        lec = Lecteur()
        for i in range(3):
            lec.ajouter_a_la_file(m(i))
        lec.jouer_ensuite(m(9))
        self.assertEqual(lec.suivant().id, 9)
        self.assertEqual(lec.suivant().id, 0)
        self.assertEqual(lec.suivant().id, 1)
        # Deux retours en arrière puis on repart dans l'ordre.
        self.assertEqual(lec.precedent().id, 0)
        self.assertEqual(lec.precedent().id, 9)
        self.assertIsNone(lec.precedent())
        self.assertEqual([lec.suivant().id for _ in range(3)], [0, 1, 2])
        self.assertIsNone(lec.suivant())

    def test_top_et_playlist(self):
        lec = Lecteur()
        pl = lec.creer_playlist("fav", [m(1), m(2), m(1), m(3), m(1), m(2)])
        self.assertIs(lec.playlists["fav"], pl)
        lec.charger_playlist(pl)
        while lec.suivant():
            pass
        self.assertEqual([(x.id, n) for x, n in lec.top(2)], [(1, 3), (2, 2)])


if __name__ == "__main__":
    unittest.main()
