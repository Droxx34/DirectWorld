"""« En direct » : Claude décrit un meuble dans un fichier du dossier de travail, et il se construit ici, élément par élément.

Dossier : <dossier de travail>/direct. Claude y écrit un fichier par meuble (buffet.json). Seulement des données, jamais de code :

    {"nom": "Buffet", "categorie": "Salon", "reglages": {"clic": "coffre", "rangees": 3}, "fini": true,
     "matieres": {"bois": {"couleur": "#9a6a3a", "grain": 0.08}},
     "cubes": [{"de": [1, 2, 3], "a": [31, 15, 14], "matiere": "bois"}]}

« matieres » et « cubes » : comme atelier.fabriquer. Changer le fichier refait seulement ce qui a changé. « fini » à false : la suite arrive.
Le module répond dans retour.json (et retour.png : le meuble vu de quatre côtés), et dit dans etat.json qu'il écoute.
envoyer.json, {"nom": "Buffet", "serveur": "Survie"} : Blender envoie ce meuble au serveur choisi ; seulement après le oui de la personne."""
import json
import math
import os
import re
import time

import bpy
from mathutils import Vector

from . import atelier, nouveau, tri
from .langue import tr

RESERVES = ('etat.json', 'retour.json', 'envoyer.json')
POIDS, MATIERES, DESSIN, LOIN, VIEUX = 1_000_000, 512, 128, 160, 600      # octets, nombre, pixels, pixels, secondes
CLES = {'nom', 'categorie', 'reglages', 'fini', 'matieres', 'cubes'}
CLES_CUBE = {'de', 'a', 'matiere', 'faces', 'tour', 'nom', 'arrondi', 'forme', 'pas'}
CHOIX = {'pose': ('sol', 'mur', 'plafond'), 'clic': ('rien', 'asseoir', 'coffre', 'commande')}
GARDES = ('nom', 'categorie', 'pose', 'solide', 'avant', 'clic', 'rangees', 'commande')
COULEUR = re.compile(r'#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?')

VU, C = {}, {'c': None, 'demande': '', 'pause': False, 'vite': False, 'tour': 0., 'etat': 0., 'dit': ()}         # fichiers déjà lus ; le chantier en cours ou le dernier fini


# ───────────────────────────── lire : rien de ce qui passe ici ne peut figer ou abîmer la scène

def _nombre(v, mini, maxi, quoi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not mini <= v <= maxi:
        raise ValueError(tr("{} : il faut un nombre entre {} et {}", quoi, mini, maxi))


def _trois(v, limite, quoi):
    if not isinstance(v, list) or len(v) != 3:
        raise ValueError(tr("{} : il faut trois nombres", quoi))
    for n in v:
        _nombre(n, -limite, limite, quoi)


def _inconnu(d, connus, quoi):
    if not isinstance(d, dict):
        raise ValueError(tr("{} : il faut un objet JSON", quoi))
    if set(d) - set(connus):
        raise ValueError(tr("{} : « {} » n'existe pas", quoi, str(sorted(set(d) - set(connus))[0])[:40]))


def lire(texte):
    """Le meuble décrit, vérifié ; ValueError dit quoi corriger."""
    d = json.loads(texte)
    _inconnu(d, CLES, 'JSON')
    nom, ms, cubes, r = d.get('nom'), d.get('matieres'), d.get('cubes'), d.get('reglages', {})
    if not isinstance(nom, str) or not nom.strip() or len(nom) > 40 or not nouveau.identifiant(nom):
        raise ValueError(tr("« nom » : de 1 à 40 lettres"))
    if d.get('categorie') is not None and tri.cle(d['categorie']) not in nouveau.CATEGORIES:
        raise ValueError(tr("« categorie » : au choix {}", ', '.join(tri.affiche(c) for c in nouveau.CATEGORIES)))
    _inconnu(r, ('pose', 'solide', 'clic', 'rangees', 'commande'), 'reglages')
    for k, v in r.items():
        if k in CHOIX and v not in CHOIX[k]:
            raise ValueError(tr("« {} » : au choix {}", k, ', '.join(CHOIX[k])))
        if k == 'solide' and not isinstance(v, bool) or k == 'rangees' and v not in range(1, 7) or k == 'commande' and not (isinstance(v, str) and len(v) <= 200):
            raise ValueError(tr("« {} » : réglage incorrect", k))
    if not isinstance(ms, dict) or not 0 < len(ms) <= MATIERES:
        raise ValueError(tr("« matieres » : de 1 à {}", MATIERES))
    for k, m in ms.items():
        _inconnu(m, ('couleur', 'grain') if 'dessin' not in m else ('dessin', 'couleurs'), k)
        couleurs = [m.get('couleur')]
        if 'dessin' in m:
            l, c = m['dessin'], m.get('couleurs')
            if not isinstance(l, list) or not 0 < len(l) <= DESSIN or not all(isinstance(a, str) and 0 < len(a) <= DESSIN and len(a) == len(l[0]) for a in l):
                raise ValueError(tr("« {} » : un dessin est une liste de lignes de même longueur, {} au plus", k, DESSIN))
            if not isinstance(c, dict) or set(''.join(l)) - set(c):
                raise ValueError(tr("« {} » : il manque des couleurs au dessin", k))
            couleurs = list(c.values())
        elif 'grain' in m:
            _nombre(m['grain'], 0, 1, 'grain')
        if not all(isinstance(c, str) and COULEUR.fullmatch(c) for c in couleurs):
            raise ValueError(tr("« {} » : une couleur s'écrit #rrggbb", k))
    if not isinstance(cubes, list) or not 0 < len(cubes) <= nouveau.MAX_CUBES:
        raise ValueError(tr("« cubes » : de 1 à {}", nouveau.MAX_CUBES))
    for i, c in enumerate(cubes):
        q = f'cubes[{i}]'
        _inconnu(c, CLES_CUBE, q)
        _trois(c.get('de'), LOIN, q + '.de')
        _trois(c.get('a'), LOIN, q + '.a')
        _trois(c.get('tour', [0, 0, 0]), 360, q + '.tour')
        if any(b < a for a, b in zip(c['de'], c['a'])):
            raise ValueError(tr("« {} » : « de » doit être le petit coin, « a » le grand", q))
        _inconnu(c.get('faces', {}), atelier.COTES, q + '.faces')
        for m in (c.get('matiere'), *c.get('faces', {}).values()):
            if not isinstance(m, str) or m not in ms:
                raise ValueError(tr("{} : la matière « {} » n'existe pas", q, str(m)[:40]))
        if c.get('forme') not in (None, 'boule', 'cylindre'):
            raise ValueError(tr("« {} » : forme inconnue ({}) ; « boule » ou « cylindre »", q, str(c['forme'])[:40]))
        if 'pas' in c and c['pas'] not in range(1, 33):
            raise ValueError(tr("{} : « pas » va de 1 à 32", q))
        if 'arrondi' in c:
            _nombre(c['arrondi'], 0, LOIN, q + '.arrondi')
        if 'nom' in c and not (isinstance(c['nom'], str) and 0 < len(c['nom']) <= 40):
            raise ValueError(tr("« {} » : réglage incorrect", q + '.nom'))
    return d


# ───────────────────────────── construire

def place_libre():
    """À droite et un peu devant ce qui se voit déjà, en blocs entiers : rien n'est caché ni mélangé à la zone ouverte."""
    pts = [o.matrix_world @ Vector(p) for o in bpy.context.visible_objects if o.type == 'MESH' for p in o.bound_box]
    return (math.ceil(max(p.x for p in pts)) + 1, math.floor(min(p.y for p in pts)) - 1, 0) if pts else (0, 0, 0)


class Chantier:
    """Un meuble en train de se construire. Chaque objet porte son rang et sa description : tout se relit dans la scène, même après
    Ctrl + Z, un déplacement ou un redémarrage de Blender."""

    def __init__(self, d, fichier):
        self.nom, self.fichier = d['nom'].strip(), fichier
        col = atelier.collection(self.nom)
        self.neuf = col is None or not col.objects
        lieu = tuple(col['dw_lieu']) if col and 'dw_lieu' in col else place_libre() if self.neuf else (0, 0, 0)
        if self.neuf or not any('dw_cube' in o for o in col.objects):        # fait autrement (atelier.fabriquer) : tout refaire
            col = atelier.vider(self.nom)
        self.titre, col['dw_lieu'] = col.name, lieu
        self.changer(d)

    def collection(self):
        return bpy.data.collections.get(self.titre)

    def rangs(self):
        return {o['dw_rang']: o for o in self.collection().objects if 'dw_rang' in o}

    def _lieu(self):
        """Là où est le meuble. Si la personne l'a déplacé en entier, la suite se construit au nouvel endroit."""
        col, ecarts = self.collection(), []
        lieu = Vector(col['dw_lieu'])
        for o in self.rangs().values():
            c = json.loads(o['dw_cube'])[0]
            ecarts.append(o.location - (Vector(c['de']) + Vector(c['a'])) / 32 - lieu)
        if ecarts and ecarts[0].length > 1e-3 and all((e - ecarts[0]).length < 1e-3 for e in ecarts):
            lieu = lieu + ecarts[0]
            col['dw_lieu'] = tuple(lieu)
        return lieu

    def changer(self, d):
        """Une nouvelle version : seuls les éléments qui changent sont refaits."""
        self.lieu, la = self._lieu(), self.rangs()
        self.d, self.debut, self.fini, self.attend = d, time.monotonic(), False, not d.get('fini', True)
        self.cles = [json.dumps([c, {m: d['matieres'][m] for m in (c['matiere'], *c.get('faces', {}).values())}], sort_keys=True) for c in d['cubes']]
        for r, o in la.items():
            if r >= len(self.cles):
                atelier.enlever(o.name)
        self.file = [i for i, c in enumerate(self.cles) if i not in la or la[i]['dw_cube'] != c]
        self.total = len(self.file)

    @property
    def rythme(self):
        """Assez lent pour être vu, jamais plus de dix secondes en tout."""
        return max(.05, min(.45, 10 / max(1, self.total)))

    def _matiere(self, nom):
        voulue = json.dumps(self.d['matieres'][nom], sort_keys=True)
        debut = f'{self.titre} / {nom}'[:40]
        for m in bpy.data.materials:
            if m.name.startswith(debut) and m.get('dw_matiere') == [nom, voulue]:
                return m
        m = atelier.matiere(self.titre, nom, self.d['matieres'][nom])
        m['dw_matiere'] = [nom, voulue]
        return m

    def suivant(self):
        i = self.file.pop(0)
        c, ancien = self.d['cubes'][i], self.rangs().get(i)
        o = atelier.cube(c.get('nom') or f'{self.nom} {i + 1}', c, {k: self._matiere(k) for k in (c['matiere'], *c.get('faces', {}).values())},
                         {k for k, m in self.d['matieres'].items() if 'dessin' in m})
        o.location += self.lieu
        o['dw_rang'], o['dw_cube'] = i, self.cles[i]
        if ancien:                                              # la carte « Nouveau meuble » garde les réglages de la personne
            a, b = ancien.directworld_neuf, o.directworld_neuf
            if a.nom:
                for k in GARDES:
                    setattr(b, k, getattr(a, k))
                if 'taille' in a:
                    b['taille'] = list(a['taille'])
            nom = ancien.name
            atelier.enlever(nom)
            o.name = nom
        self.collection().objects.link(o)

    def objets(self):
        """Tous les objets du meuble, avec ce que la personne y a ajouté."""
        return sorted(self.collection().objects, key=lambda o: o.get('dw_rang', 9999))

    def finir(self):
        """Choisit le meuble et règle sa carte ; rend ses objets."""
        self.fini, obs = True, self.objets()
        atelier.regler(obs, self.nom, self.d.get('categorie'), self.d.get('reglages', {}))
        atelier.ranger_matieres(self.titre)
        return obs

    def vivant(self):
        """Faux si Ctrl + Z a retiré ce qui était construit."""
        return self.collection() is not None and len(self.rangs()) >= (1 if self.fini else len(self.cles) - len(self.file))


def montrer(c):
    """Tourne le regard vers un meuble tout neuf, sans changer l'angle, avec ses couleurs."""
    cubes = c.d['cubes']
    lo, hi = (Vector([f(q[k][i] for q in cubes) / 16 for i in range(3)]) for f, k in ((min, 'de'), (max, 'a')))
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D' and a.spaces.active.region_3d.view_perspective != 'CAMERA':
                r = a.spaces.active.region_3d
                if a.spaces.active.shading.type == 'SOLID':
                    a.spaces.active.shading.color_type = 'TEXTURE'          # sinon tout est gris
                r.view_location, r.view_distance = (lo + hi) / 2 + c.lieu, max(3., (hi - lo).length * 2.2)


def annulable(nom):
    """Une seule étape pour Ctrl + Z."""
    w = next(iter(bpy.context.window_manager.windows), None)
    if w:
        with bpy.context.temp_override(window=w):
            bpy.ops.ed.undo_push(message=tr("Meuble : ") + nom)


# ───────────────────────────── le dossier

def ecrire(dossier, nom, d):
    """Écrit à côté puis remplace : Claude ne lit jamais un fichier à moitié écrit."""
    f = os.path.join(dossier, nom)
    with open(f + '.tmp', 'w', encoding='utf-8') as w:
        json.dump(d, w, ensure_ascii=False, indent=1)
    try:
        os.replace(f + '.tmp', f)
    except OSError:                                             # sous Windows, refusé pendant que quelqu'un le lit : au prochain passage
        pass


def repondre(dossier, etat, **plus):
    C['dit'] = etat, plus.get('id')
    ecrire(dossier, 'retour.json', dict(etat=etat, heure=time.strftime('%H:%M:%S'), **plus))


def ecouter(dossier, actif, **plus):
    """etat.json, toutes les dix secondes : Claude sait si Blender est ouvert et s'il écoute."""
    if not actif or time.monotonic() - C['etat'] > 10:
        C['etat'] = time.monotonic() if actif else 0.
        os.makedirs(dossier, exist_ok=True)
        ecrire(dossier, 'etat.json', dict(actif=actif, heure=time.strftime('%Y-%m-%d %H:%M:%S'), **plus))


def arrives(dossier):
    """Les meubles écrits ou changés depuis le dernier passage, le plus ancien d'abord : (fichier, texte)."""
    l = []
    for f in os.scandir(dossier):
        if f.is_file() and f.name.endswith('.json') and f.name not in RESERVES:
            s = f.stat()
            if VU.get(f.name) != (s.st_mtime_ns, s.st_size) and .3 < time.time() - s.st_mtime < VIEUX:
                l.append((s.st_mtime_ns, s.st_size, f.name, f.path))
    for t, poids, nom, chemin in sorted(l):
        VU[nom] = (t, poids)
        if poids > POIDS:
            yield nom, None
            continue
        with open(chemin, encoding='utf-8-sig') as r:
            yield nom, r.read()


def a_envoyer(dossier):
    """(Nom du meuble à envoyer, nom du serveur ou None), une seule fois ; (None, None) s'il n'y a rien."""
    f = os.path.join(dossier, 'envoyer.json')
    if not os.path.isfile(f) or not time.time() - os.path.getmtime(f) > .3:
        return None, None
    vieux = time.time() - os.path.getmtime(f) > 60
    try:
        with open(f, encoding='utf-8-sig') as r:
            d = json.loads(r.read(1000))
    finally:
        os.remove(f)
    if vieux or not isinstance(d, dict) or not isinstance(d.get('nom'), str):
        return None, None
    return d['nom'].strip(), d['serveur'].strip() if isinstance(d.get('serveur'), str) else None


def oublier():
    """Ctrl + Z pendant la construction, ou autre fichier .blend ouvert."""
    C.update(c=None, demande='', pause=False, vite=False)
