"""Onglet « Mondial » : calendrier du Mondial de handball masculin 2027.

Part du calendrier officiel (collector/mondial_hand_2027.json) et le complète
avec le guide TV : dès qu'un match apparaît dans le programme (8 jours à
l'avance), le robot note l'affiche réelle (utile pour le tour principal et la
phase finale, connus au fil des résultats) et les chaînes qui le diffusent.
Ce qui a été trouvé est gardé d'un passage à l'autre dans data/mondial.json.
"""
import json
import re
import time
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CALENDRIER = RACINE / "collector" / "mondial_hand_2027.json"
SORTIE = RACINE / "data" / "mondial.json"
FENETRE = 45 * 60  # écart toléré entre l'heure officielle et l'heure du guide
MOTS_MONDIAL = ("mondial", "championnat du monde", "coupe du monde", "world championship")
ALIAS = {"usa": "etatsunis", "etatsunisdamerique": "etatsunis", "feroe": "ilesferoe", "iledeferoe": "ilesferoe",
         "macedoine": "macedoinedunord", "turkiye": "turquie", "caboverde": "capvert", "bahrein": "bahrein"}


def cle(nom):
    txt = unicodedata.normalize("NFD", nom or "")
    txt = "".join(c for c in txt if unicodedata.category(c) != "Mn").lower()
    txt = re.sub(r"[^a-z]", "", txt)
    return ALIAS.get(txt, txt)


def equipe_ok(spec, nom_guide):
    """Le nom lu dans le guide correspond-il à cette place du calendrier ?
    Renvoie le nom à afficher (avec accents du calendrier si possible) ou None."""
    k = cle(nom_guide)
    if not k:
        return None
    if "cand" in spec:
        if not spec["cand"]:  # « à définir » : tout pays convient
            return nom_guide
        for c in spec["cand"]:
            if cle(c) == k or (len(k) > 4 and (cle(c) in k or k in cle(c))):
                return c
        return None
    c = spec["nom"]
    return c if cle(c) == k or (len(k) > 4 and (cle(c) in k or k in cle(c))) else None


def trouver(match, progs):
    """Programme du guide qui correspond au match, avec les noms des équipes dans l'ordre du match."""
    for p in progs:
        if p.get("sp") != "Handball" or " / " not in p.get("t", ""):
            continue
        if match.get("hinc"):
            if time.strftime("%Y%m%d", time.gmtime(p["d"] + 3600)) != time.strftime("%Y%m%d", time.gmtime(match["d"] + 3600)):
                continue
        elif abs(p["d"] - match["d"]) > FENETRE:
            continue
        a, b = [x.strip() for x in p["t"].split(" / ", 1)]
        vague = not match["e1"].get("cand", True) or not match["e2"].get("cand", True)
        if vague:
            texte = (p.get("t", "") + " " + p.get("st", "") + " " + p.get("ds", "")).lower()
            if not any(m in texte for m in MOTS_MONDIAL):
                continue
        for x, y in ((a, b), (b, a)):
            n1, n2 = equipe_ok(match["e1"], x), equipe_ok(match["e2"], y)
            if n1 and n2 and cle(n1) != cle(n2):
                return p, n1, n2
    return None


def mettre_a_jour(progs, chaines, maintenant=None):
    maintenant = maintenant or int(time.time())
    cal = json.loads(CALENDRIER.read_text(encoding="utf-8"))
    ancien = {}
    if SORTIE.exists():
        try:
            ancien = {m["id"]: m.get("guide") for m in json.loads(SORTIE.read_text(encoding="utf-8"))["matchs"] if m.get("guide")}
        except (ValueError, KeyError):
            ancien = {}
    noms = {c["id"]: c["nom"] for c in chaines}
    trouves = 0
    for m in cal["matchs"]:
        r = trouver(m, progs)
        if r:
            p, n1, n2 = r
            ids = [p["c"]] + p.get("a", [])
            m["guide"] = {"e1": n1, "e2": n2, "d": p["d"], "ch": [noms.get(c, c) for c in ids], "ids": ids}
            trouves += 1
        elif m["id"] in ancien:
            m["guide"] = ancien[m["id"]]  # trouvé lors d'un passage précédent
    cal["maj"] = maintenant
    cal["trouves"] = sum(1 for m in cal["matchs"] if m.get("guide"))
    SORTIE.write_text(json.dumps(cal, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return trouves
