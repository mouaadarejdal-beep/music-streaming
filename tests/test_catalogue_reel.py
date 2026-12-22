import tempfile
import unittest
from pathlib import Path
from unittest import mock

from data import catalogue_reel
from data.catalogue_reel import charger_catalogue, source_pochette
from models import GENRES, Morceau


class TestCatalogueReel(unittest.TestCase):
    def test_catalogue(self):
        cat = charger_catalogue()
        self.assertEqual(len(cat), 500)
        self.assertEqual([m.id for m in cat], list(range(500)))
        self.assertEqual({m.genre for m in cat}, set(GENRES))
        self.assertEqual(len({(m.artiste, m.titre) for m in cat}), 500)
        for m in cat:
            self.assertTrue(m.titre and m.artiste and m.album)
            self.assertGreater(m.duree, 0)
            self.assertTrue(m.pochette.startswith("https://"))

    def test_source_pochette(self):
        url = "https://exemple.test/cover/abc/500x500.jpg"
        m = Morceau(0, "t", "A", "x", 100, "Pop", url)
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(catalogue_reel, "DOSSIER_POCHETTES", Path(d)):
            self.assertEqual(source_pochette(m), url)
            (Path(d) / "abc.jpg").touch()
            self.assertEqual(source_pochette(m), str(Path(d) / "abc.jpg"))
            self.assertEqual(source_pochette(Morceau(0, "t", "A", "x", 100, "Pop")), "")


if __name__ == "__main__":
    unittest.main()
