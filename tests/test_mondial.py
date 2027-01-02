"""Tests de l'onglet Mondial : python -m unittest discover tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "collector"))
import mondial as M  # noqa: E402

CAL = json.loads(M.CALENDRIER.read_text(encoding="utf-8"))["matchs"]


def match(f):
    return next(m for m in CAL if f(m))


class TestMondial(unittest.TestCase):
    def test_calendrier(self):
        self.assertEqual(len(CAL), 112)
        fk = match(lambda m: m["e1"].get("nom") == "France" and m["e2"].get("nom") == "Koweït")
        self.assertEqual(fk["g"], "Groupe D")

    def test_match_connu(self):
        fk = match(lambda m: m["e1"].get("nom") == "France" and m["e2"].get("nom") == "Koweït")
        p = {"sp": "Handball", "d": fk["d"], "t": "France / Koweit", "c": "beINSPORTS1.fr", "a": ["LEquipe21.fr"]}
        autre = {"sp": "Handball", "d": fk["d"], "t": "Norvège / Qatar", "c": "beINSPORTS2.fr"}
        r = M.trouver(fk, [autre, p])
        self.assertIsNotNone(r)
        self.assertEqual(r[1:], ("France", "Koweït"))

    def test_place_du_tour_principal(self):
        m = match(lambda m: m["tour"] == "Tour principal" and m["e1"].get("code") == "1D" and m["e2"].get("code") == "2C")
        bon = {"sp": "Handball", "d": m["d"] + 600, "t": "Croatie / France", "c": "beINSPORTS1.fr"}
        faux = {"sp": "Handball", "d": m["d"], "t": "Suède / Portugal", "c": "beINSPORTS2.fr"}
        r = M.trouver(m, [faux, bon])
        self.assertEqual(r[1:], ("France", "Croatie"))  # remis dans l'ordre du calendrier

    def test_memoire(self):
        fk = match(lambda m: m["e1"].get("nom") == "France" and m["e2"].get("nom") == "Koweït")
        with tempfile.TemporaryDirectory() as d:
            M.SORTIE = Path(d) / "mondial.json"
            p = {"sp": "Handball", "d": fk["d"], "t": "France / Koweït", "c": "beINSPORTS1.fr"}
            M.mettre_a_jour([p], [{"id": "beINSPORTS1.fr", "nom": "beIN SPORTS 1"}])
            M.mettre_a_jour([], [])  # le match n'est plus dans le guide : on garde ce qu'on savait
            res = {m["id"]: m for m in json.loads(M.SORTIE.read_text(encoding="utf-8"))["matchs"]}
            self.assertEqual(res[fk["id"]]["guide"]["ch"], ["beIN SPORTS 1"])


if __name__ == "__main__":
    unittest.main()
