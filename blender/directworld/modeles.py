"""Lecture des modèles de Minecraft, sans Blender : les blocs, et les objets des packs (« oraxen:<id> », « nexo:<id> »…).

Une face = (points, uv, texture, teinte, bord) : quatre points en blocs (0..1), quatre uv (v vers le bas, 0..1), la
texture « espace:chemin », la teinte (vrai : feuillage, herbe ; ou une couleur) et le côté caché par un voisin plein (« cullface »)."""
import io
import json
import math
import os
import zipfile

FORMAT = 75                   # format de pack supposé si le jeu ne le dit pas (1.21.11)
COTES = ('down', 'up', 'north', 'south', 'west', 'east')
SUIVANT_Y = {'north': 'east', 'east': 'south', 'south': 'west', 'west': 'north', 'up': 'up', 'down': 'down'}
SUIVANT_X = {'north': 'down', 'down': 'south', 'south': 'up', 'up': 'north', 'east': 'east', 'west': 'west'}


def separer(ref):
    return ref.split(':', 1) if ':' in ref else ('minecraft', ref)


def calques(z, version):
    """Les dossiers « overlays » du pack valables pour notre version du jeu, du moins fort au plus fort."""
    try:
        l = json.loads(z.read('pack.mcmeta').decode('utf-8-sig'))['overlays']['entries']
    except (KeyError, ValueError, TypeError):
        return []
    out = []
    for e in l:
        f = e.get('formats')
        if isinstance(f, dict):
            f = [f.get('min_inclusive', 0), f.get('max_inclusive', 9999)]
        elif isinstance(f, int):
            f = [f, f]
        a, b = [v[0] if isinstance(v, list) else v for v in (e.get('min_format', (f or [0])[0]), e.get('max_format', (f or [9999])[-1]))]
        if a <= version <= b:
            out.append(e['directory'].strip('/') + '/')
    return out


class Ressources:
    """Des packs superposés (zip, jar ou dossier contenant « assets ») : le dernier gagne."""

    def __init__(self, sources):
        self.ou = {}
        self.zips = []
        self.caches = {}
        self.format = FORMAT
        for s in sources:
            if isinstance(s, str) and os.path.isdir(s):
                for r, _, fs in os.walk(os.path.join(s, 'assets')):
                    for f in fs:
                        p = os.path.join(r, f)
                        self.ou[os.path.relpath(p, s).replace(os.sep, '/')] = (None, p)
            else:
                z = zipfile.ZipFile(s)
                self.zips.append(z)
                noms = [n for n in z.namelist() if not n.endswith('/')]
                if 'version.json' in noms:                     # le jeu : il dit le format de sa version
                    v = json.loads(z.read('version.json')).get('pack_version', {})
                    self.format = v.get('resource', v.get('resource_major', FORMAT)) if isinstance(v, dict) else FORMAT
                for d in [''] + calques(z, self.format):                    # la base, puis les calques prévus pour notre version
                    for n in noms:
                        if n.startswith(d + 'assets/'):
                            self.ou[n[len(d):]] = (z, n)

    def ajouter(self, octets):
        """Un petit pack de plus, par-dessus les autres (gardé en mémoire : son fichier reste libre)."""
        z = zipfile.ZipFile(io.BytesIO(octets))
        for n in z.namelist():
            if n.startswith('assets/') and not n.endswith('/'):
                self.ou[n] = (z, n)
                self.caches.pop(n, None)

    def lire(self, chemin):
        o = self.ou.get(chemin)
        if o is None:
            return None
        if o[0] is not None:
            return o[0].read(o[1])
        with open(o[1], 'rb') as f:
            return f.read()

    def json(self, chemin):
        if chemin not in self.caches:
            b = self.lire(chemin)
            try:
                self.caches[chemin] = None if b is None else json.loads(b.decode('utf-8-sig'))
            except ValueError:
                self.caches[chemin] = None
        return self.caches[chemin]

    def texture(self, ref):
        ns, c = separer(ref)
        return self.lire(f'assets/{ns}/textures/{c}.png')

    # ───────────────────────────── modèles à cubes

    def modele(self, ref):
        """(éléments, textures) du modèle, parents compris."""
        elements, textures, vus = None, {}, 0
        while ref and vus < 16:
            ns, c = separer(ref)
            m = self.json(f'assets/{ns}/models/{c}.json')
            if m is None:
                break
            for k, v in (m.get('textures') or {}).items():
                textures.setdefault(k, v)
            if elements is None and m.get('elements'):
                elements = m['elements']
            ref, vus = m.get('parent'), vus + 1
        return elements or [], textures

    def faces_modele(self, ref, rx=0, ry=0, uvlock=False):
        elements, textures = self.modele(ref)
        out = []
        for e in elements:
            f, t = e['from'], e['to']
            for cote, d in (e.get('faces') or {}).items():
                tex = d.get('texture', '')
                for _ in range(10):
                    if isinstance(tex, dict):          # 1.21.9+ : {"sprite": …}
                        tex = tex.get('sprite', '')
                    if tex.startswith('#'):
                        tex = textures.get(tex[1:], '')
                    elif tex in textures:
                        tex = textures[tex]
                    else:
                        break
                if not tex or not isinstance(tex, str):
                    continue
                pts = [tourner_element(p, e.get('rotation')) for p in coins(cote, f, t)]
                pts = [[v / 16 for v in p] for p in pts]
                u0, v0, u1, v1 = [v / 16 for v in d.get('uv') or uv_defaut(cote, f, t)]
                uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                n = int(d.get('rotation', 0)) // 90 % 4
                uv = [uv[(i - n) % 4] for i in range(4)]
                bord = d.get('cullface')
                bord = {'top': 'up', 'bottom': 'down'}.get(bord, bord)
                c2 = cote
                for _ in range(rx // 90 % 4):
                    pts = [[p[0], p[2], 1 - p[1]] for p in pts]
                    bord, c2 = SUIVANT_X.get(bord), SUIVANT_X[c2]
                for _ in range(ry // 90 % 4):
                    pts = [[1 - p[2], p[1], p[0]] for p in pts]
                    bord, c2 = SUIVANT_Y.get(bord), SUIVANT_Y[c2]
                if uvlock and (rx or ry):
                    uv = [uv_monde(c2, p) for p in pts]
                out.append((pts, uv, ':'.join(separer(tex)), 'tintindex' in d and d['tintindex'] >= 0, bord))
        return out

    # ───────────────────────────── blocs

    def faces_bloc(self, nom, props):
        ns, c = separer(nom)
        d = self.json(f'assets/{ns}/blockstates/{c}.json')
        if d is None:
            return []
        choix = []
        if 'variants' in d:
            for cond, v in d['variants'].items():
                if all(props.get(*k.split('=')[:1]) == k.split('=')[1] for k in cond.split(',') if '=' in k):
                    choix = [v]
                    break
        for p in d.get('multipart', []):
            if remplit(p.get('when'), props):
                choix.append(p['apply'])
        out = []
        for v in choix:
            v = v[0] if isinstance(v, list) else v
            out += self.faces_modele(v['model'], v.get('x', 0), v.get('y', 0), v.get('uvlock', False))
        return out

    # ───────────────────────────── objets (meubles)

    def faces_objet(self, id_, ns, contexte):
        """Les faces d'un objet, mises dans leur position d'affichage (« fixed », « head »…), autour de 0."""
        d = self.json(f'assets/{ns}/items/{id_}.json')
        return [] if d is None else self._definition(d.get('model'), contexte)

    def _definition(self, o, contexte):
        if not isinstance(o, dict):
            return []
        t = o.get('type', '').replace('minecraft:', '')
        place = o.get('transformation')                       # 26.1 : seize nombres, par lignes
        place = place if isinstance(place, list) and len(place) == 16 else None
        if t == 'model':
            m = self.position(o['model'], contexte)
            faces = self.faces_modele(o['model']) or self.faces_plates(o['model'])
            c = couleur((o.get('tints') or [None])[0])
            return [([appliquer(m, etirer(place, p)) for p in f[0]], f[1], f[2], c if f[3] and c else False, None) for f in faces]
        if t == 'composite':
            return [([etirer(place, p, .5) for p in f[0]], *f[1:]) for x in o.get('models', []) for f in self._definition(x, contexte)]
        if t == 'condition':
            return self._definition(o.get('on_false'), contexte)
        if t in ('select', 'range_dispatch'):
            for c in o.get('cases') or () if o.get('property', '').endswith('display_context') else ():
                if contexte in (c['when'] if isinstance(c['when'], list) else [c['when']]):
                    return self._definition(c.get('model'), contexte)
            if o.get('fallback'):
                return self._definition(o['fallback'], contexte)
            cas = o.get('cases') or o.get('entries') or []
            return self._definition(cas[0].get('model'), contexte) if cas else []
        return []

    def position(self, ref, contexte):
        """(déplacement en blocs, angles, échelle) de « display » ; le modèle le plus proche qui en parle gagne."""
        vus = 0
        while ref and vus < 16:
            ns, c = separer(ref)
            m = self.json(f'assets/{ns}/models/{c}.json')
            if m is None:
                break
            d = (m.get('display') or {}).get(contexte)
            if d is not None:
                borne = lambda v, k: max(-k, min(k, v))                                      # noqa: E731 (comme le jeu)
                return ([borne(v, 80) / 16 for v in d.get('translation', (0, 0, 0))], d.get('rotation', (0, 0, 0)),
                        [borne(v, 4) for v in d.get('scale', (1, 1, 1))])
            ref, vus = m.get('parent'), vus + 1
        return (0, 0, 0), (0, 0, 0), (1, 1, 1)

    def faces_plates(self, ref):
        """Un objet en image (sans cubes) : une plaque d'un pixel, devant et derrière."""
        out, (_, textures) = [], self.modele(ref)
        for i in range(5):
            t = textures.get(f'layer{i}')
            t = t.get('sprite') if isinstance(t, dict) else t
            if not t:
                break
            for cote, z in (('north', 7.5), ('south', 8.5)):
                u = [(0, 0), (1, 0), (1, 1), (0, 1)] if cote == 'south' else [(1, 0), (0, 0), (0, 1), (1, 1)]
                out.append(([[v / 16 for v in p] for p in coins(cote, (0, 0, z), (16, 16, z))], u, ':'.join(separer(t)), False, None))
        return out


def etirer(place, p, milieu=0.):
    if place is None:
        return p
    q = [v + milieu for v in p] + [1]
    return [sum(place[i * 4 + k] * q[k] for k in range(4)) - milieu for i in range(3)]


def couleur(teinte):
    """La couleur d'une teinte « constant », de 0 à 1 ; None pour les autres."""
    if not isinstance(teinte, dict) or not teinte.get('type', '').endswith('constant'):
        return None
    v = teinte.get('value', -1)
    return tuple((v >> d & 255) / 255 for d in (16, 8, 0)) if isinstance(v, int) else tuple(float(a) for a in v[:3])


def appliquer(m, p):
    """Un point d'un modèle (0..1) dans sa position d'affichage : échelle, angles z, y, x, déplacement."""
    t, r, s = m
    q = [(p[i] - .5) * s[i] for i in range(3)]
    for axe, a in (('z', r[2]), ('y', r[1]), ('x', r[0])):
        if a:
            q = tourner_axe(q, axe, a)
    return [q[i] + t[i] for i in range(3)]


def coins(cote, f, t):
    """Les quatre coins d'une face vue de l'extérieur : haut gauche, haut droite, bas droite, bas gauche."""
    (x0, y0, z0), (x1, y1, z1) = f, t
    return {'north': [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)],
            'south': [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
            'east': [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
            'west': [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)],
            'up': [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            'down': [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]}[cote]


def uv_defaut(cote, f, t):
    (x0, y0, z0), (x1, y1, z1) = f, t
    return {'down': [x0, 16 - z1, x1, 16 - z0], 'up': [x0, z0, x1, z1], 'north': [16 - x1, 16 - y1, 16 - x0, 16 - y0],
            'south': [x0, 16 - y1, x1, 16 - y0], 'west': [z0, 16 - y1, z1, 16 - y0],
            'east': [16 - z1, 16 - y1, 16 - z0, 16 - y0]}[cote]


def uv_monde(cote, p):
    x, y, z = p
    return {'down': (x, 1 - z), 'up': (x, z), 'north': (1 - x, 1 - y), 'south': (x, 1 - y), 'west': (z, 1 - y),
            'east': (1 - z, 1 - y)}[cote]


def tourner_axe(p, axe, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    x, y, z = p
    if axe == 'x':
        return [x, c * y - s * z, s * y + c * z]
    if axe == 'y':
        return [c * x + s * z, y, -s * x + c * z]
    return [c * x - s * y, s * x + c * y, z]


def tourner_element(p, r):
    """Rotation d'un élément : un axe et un angle, ou x, y, z (1.21.11)."""
    if not r:
        return list(p)
    o = r.get('origin', [8, 8, 8])
    q = [p[i] - o[i] for i in range(3)]
    if 'axis' in r:
        if r.get('rescale'):
            k = 1 / max(.01, math.cos(math.radians(abs(r['angle']))))
            q = [v if 'xyz'[i] == r['axis'] else v * k for i, v in enumerate(q)]
        q = tourner_axe(q, r['axis'], r.get('angle', 0))
    else:
        for axe in 'xyz':
            q = tourner_axe(q, axe, r.get(axe, 0))
    return [q[i] + o[i] for i in range(3)]


def remplit(quand, props):
    if not quand:
        return True
    if 'OR' in quand:
        return any(remplit(q, props) for q in quand['OR'])
    if 'AND' in quand:
        return all(remplit(q, props) for q in quand['AND'])
    return all(props.get(k) in str(v).lower().split('|') for k, v in quand.items())
