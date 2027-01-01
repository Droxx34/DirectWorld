"""Lecture des zones exportées et règles de pose du plugin (DirectWorld.poserUn), pour prévenir avant d'envoyer. Sans Blender.

Repère : cases du jeu, comptées depuis le coin (x, y, z) le plus petit de la zone."""
import gzip
import json
import math

import numpy as np

from .langue import tr

FORMAT, MAX_MEUBLES = 1, 3000
# côté du bloc touché → (vers où pousse le meuble, son lacet) ; au sol et au plafond, le lacet est libre
FACES = {'up': ((0, 1, 0), None), 'down': ((0, -1, 0), None), 'south': ((0, 0, 1), 0.), 'west': ((-1, 0, 0), 90.),
         'north': ((0, 0, -1), 180.), 'east': ((1, 0, 0), 270.)}
SURFACE = {'up': 'sol', 'down': 'plafond'}


def surface(face):
    return SURFACE.get(face, 'mur')


def arrondi(v):
    """Math.round de Java."""
    return math.floor(v + .5)


def tourner(o, yaw):
    """Case d'une barrière une fois le meuble tourné (Meubles.tourner)."""
    angle = 360 - yaw
    a = math.radians(angle)
    x = arrondi(math.cos(a) * o[0] - math.sin(a) * o[2])
    z = arrondi(math.sin(a) * o[0] - math.cos(a) * o[2])
    return x, o[1], -z if math.fmod(angle, 180) > 1 else z


def barrieres(p, meuble):
    """Les cases que le meuble bloque."""
    l = (meuble.get('cases') or {}).get(surface(p['face']), meuble['barrieres'])
    return {(p['x'] + d[0], p['y'] + d[1], p['z'] + d[2]) for d in (tourner(o, p['yaw']) for o in l)}


def ici(p):
    return p['x'], p['y'], p['z']


class Prises:
    """Ce que les meubles déjà comptés occupent (un tapis ne prend que sa propre case)."""

    def __init__(self):
        self.blocs, self.objets = set(), set()

    def ajouter(self, p, meuble):
        self.blocs |= barrieres(p, meuble)
        self.objets.add(ici(p))


def lire_entete(chemin):
    with gzip.open(chemin, 'rt', encoding='utf-8') as f:
        d = json.load(f)
    if d.get('format') != FORMAT:
        raise ValueError(tr("zone faite avec une autre version de DirectWorld : exporte-la à nouveau"))
    return d


class Zone:
    def __init__(self, chemin):
        d = lire_entete(chemin)
        self.nom, self.monde, self.minecraft, self.source, self.pack = d['nom'], d['monde'], d['minecraft'], d['source'], d.get('pack')
        self.quand = d.get('quand', 0)                          # l'heure de l'export, sur le serveur
        b = d['boite']
        self.coin = tuple(b[:3])
        self.taille = tuple(b[i + 3] - b[i] + 1 for i in range(3))
        self.palette = d['palette']
        s = np.asarray(d['blocs'], dtype=np.int64).reshape(-1, 2)
        tx, ty, tz = self.taille
        self.blocs = np.repeat(s[:, 0], s[:, 1]).reshape(ty, tz, tx)      # [y, z, x]
        self.solides, self.libres, self.vides = d['solides'], d['libres'], d['vides']
        self.catalogue = {m['id']: m for m in d['catalogue']}
        # la pose d'avant du même nom sera remplacée : ses cases comptent comme libres
        self.liberees = set()
        for p in d.get('pose', ()):
            p = self.locale(p)
            self.liberees |= {ici(p)} | (barrieres(p, self.catalogue[p['id']]) if p['id'] in self.catalogue else set())
        self.fixes = [m for m in d['meubles'] if m.get('plan') != self.nom]
        for m in self.fixes:
            m['case'], m['position'] = ([m[k][i] - b[i] for i in range(3)] for k in ('case', 'position'))
        self.occupees = {tuple(m['case']) for m in self.fixes}
        # CraftEngine bloque des cases sans y mettre de barrière : le monde ne les montre pas
        self.pleines = {tuple(c[i] - b[i] for i in range(3)) for m in self.fixes for c in m.get('cases', ())}
        self._barrieres = [t.startswith('minecraft:barrier') for t in self.palette]

    def locale(self, p):
        return dict(p, **{a: p[a] - self.coin[i] for i, a in enumerate('xyz')})

    def etat(self, c):
        """Numéro du bloc de cette case, ou None hors de la zone."""
        x, y, z = c
        if not (0 <= x < self.taille[0] and 0 <= y < self.taille[1] and 0 <= z < self.taille[2]):
            return None
        n = int(self.blocs[y, z, x])
        return None if self.palette[n] == '' else n

    def _liberee(self, c, n):
        return self._barrieres[n] and c in self.liberees

    def vide(self, c):
        n = self.etat(c)
        return n is not None and (self.vides[n] or self._liberee(c, n))

    def libre(self, c):
        """Vide, ou un bloc que l'on peut remplacer (herbe, eau, neige fine)."""
        n = self.etat(c)
        return n is not None and (self.libres[n] or self._liberee(c, n))

    def solide(self, c):
        n = self.etat(c)
        return n is not None and self.solides[n] and not self._liberee(c, n)


def appui(p):
    """La case du bloc qui porte le meuble."""
    n = FACES[p['face']][0]
    return p['x'] - n[0], p['y'] - n[1], p['z'] - n[2]


def decale(p):
    return abs(p['dx']) + abs(p['dy']) + abs(p['dz']) > 1e-4


def verifier(p, meuble, zone, prises=None):
    """Pourquoi le serveur sauterait ce meuble, ou None. « prises » : les autres meubles de Blender."""
    s = surface(p['face'])
    if not meuble['surfaces'][s]:
        return {'sol': tr("Ne se pose pas au sol"), 'plafond': tr("Ne se pose pas au plafond")}.get(s, tr("Ne se pose pas au mur"))
    c, blocs = ici(p), barrieres(p, meuble)
    for b in blocs | {c}:
        if zone.etat(b) is None:
            return tr("Sort de la zone exportée")
        if prises and b in prises.blocs:
            return tr("La place est prise")
    if not zone.libre(c) or not all(zone.vide(b) for b in blocs):
        return tr("La place est prise")
    if c in zone.occupees or (blocs | {c}) & zone.pleines or prises and c in prises.objets:
        return tr("La place est prise")
    if not decale(p):
        a = appui(p)
        quoi = {'sol': tr("sol dessous"), 'plafond': tr("plafond au-dessus")}.get(s, tr("mur derrière"))
        if zone.etat(a) is None:
            return tr("Pas de {} dans la zone exportée", quoi)
        if not zone.solide(a) and a not in zone.pleines and not (prises and a in prises.blocs):
            return tr("Pas de {}", quoi)
    return None


def ecrire_plan(zone, places):
    """Le texte du plan, en coordonnées du monde (lu par Plan.lire)."""
    l = []
    for p in places:
        q = {'id': p['id'], 'x': p['x'] + zone.coin[0], 'y': p['y'] + zone.coin[1], 'z': p['z'] + zone.coin[2],
             'yaw': round(p['yaw'] % 360, 3), 'face': p['face']}
        if decale(p):
            q.update({k: round(p[k], 4) for k in ('dx', 'dy', 'dz')})
        l.append(q)
    return json.dumps({'format': FORMAT, 'monde': zone.monde, 'meubles': l}, ensure_ascii=False)


def lire_plan(texte, zone):
    d = json.loads(texte)
    if d.get('format') != FORMAT or d.get('monde') != zone.monde:
        raise ValueError(tr("ce plan est pour un autre monde ou une autre version"))
    return [zone.locale({'face': 'up', 'dx': 0., 'dy': 0., 'dz': 0., **p}) for p in d['meubles']]
