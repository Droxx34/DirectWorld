"""Faces (voir modeles.py) → maillages et matières de Blender. Minecraft (x, y, z) devient Blender (x, -z, y)."""
import hashlib
import os
import tempfile

import bpy
import numpy as np

from .modeles import COTES, coins, separer, uv_defaut

VERS = {'down': (0, -1, 0), 'up': (0, 1, 0), 'north': (0, 0, -1), 'south': (0, 0, 1), 'west': (-1, 0, 0), 'east': (1, 0, 0)}
INVISIBLES = {'air', 'cave_air', 'void_air', 'barrier', 'light', 'structure_void', 'moving_piston'}
TRANSPARENTS = ('glass', 'leaves', 'ice', 'slime_block', 'honey_block', 'spawner', 'grate', 'mangrove_roots')
TEINTES = {True: (.28, .5, .12), 'eau': (.05, .18, .77)}


def lineaire(c):
    return [v / 12.92 if v < .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


def cle(nom):
    """Blender coupe les noms longs : au-delà, une empreinte garde le nom unique."""
    return nom if len(nom.encode()) < 60 else 'dw:' + hashlib.sha1(nom.encode()).hexdigest()


def boite(tex, f, t):
    """Les six faces d'une boîte (pixels) : blocs que le jeu dessine autrement (coffre, lit, panneau…)."""
    out = []
    for c in COTES:
        u = uv_defaut(c, f, t)
        out.append(([[v / 16 for v in p] for p in coins(c, f, t)],
                    [(u[0] / 16, u[1] / 16), (u[2] / 16, u[1] / 16), (u[2] / 16, u[3] / 16), (u[0] / 16, u[3] / 16)], tex, False, None))
    return out


def sans_doubles(faces):
    """Plantes en croix : le même carré dans les deux sens ferait des taches noires, un seul suffit."""
    vues, out = set(), []
    for f in faces:
        cle = (f[2], frozenset(tuple(round(v, 3) for v in p) for p in f[0]))
        if cle not in vues:
            vues.add(cle)
            out.append(f)
    return out


class Etat:
    """Un état de bloc prêt à être répété : points, uv, matières, côté caché de chaque face."""

    def __init__(self, faces, nom, transparent):
        faces = sans_doubles(faces)
        self.nom, self.transparent = nom, transparent
        self.p = np.array([f[0] for f in faces], dtype=np.float32).reshape(-1, 4, 3)
        self.uv = np.array([f[1] for f in faces], dtype=np.float32).reshape(-1, 4, 2)
        self.mats = [(f[2], f[3]) for f in faces]
        self.bords = [f[4] for f in faces]
        cotes = set()
        for i, b in enumerate(self.bords):
            if b:
                e = self.p[i].max(0) - self.p[i].min(0)
                if sorted(e.tolist())[1] > .99:
                    cotes.add(b)
        self.plein = len(cotes) == 6 and not transparent


class Dessin:
    def __init__(self, res):
        self.res = res
        self.dossier = tempfile.mkdtemp(prefix='directworld_')
        self.pixels = {}

    def oublier(self):
        """Le jeu ou le pack a changé : les anciennes images et matières ne servent plus (celles du .blend gardent leur nom)."""
        for l in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
            for d in list(l):
                if d.name.startswith('dw:'):
                    d.name = 'ancien ' + d.name

    def image(self, tex):
        if not tex:
            return None
        im = bpy.data.images.get(cle('dw:' + tex))
        if im:
            return im
        b = self.res.texture(tex)
        if b is None:
            return None
        p = os.path.join(self.dossier, 'image.png')
        with open(p, 'wb') as f:
            f.write(b)
        im = bpy.data.images.load(p)
        im.name = cle('dw:' + tex)
        im.pack()
        return im

    def tableau(self, tex):
        """Les pixels d'une image (haut en premier), pour les vignettes."""
        if tex not in self.pixels:
            im = self.image(tex)
            if im is None or not im.size[0]:
                self.pixels[tex] = None
            else:
                a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
                im.pixels.foreach_get(a)
                w, h = im.size
                a = a.reshape(h, w, 4)[::-1]
                self.pixels[tex] = a[:w] if h > w and h % w == 0 else a
        return self.pixels[tex]

    def matiere(self, tex, teinte=False):
        nom = cle('dw:matiere:' + tex + (f':{teinte}' if teinte else ''))
        m = bpy.data.materials.get(nom)
        if m:
            return m
        m = bpy.data.materials.new(nom)
        m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links
        bsdf = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Roughness'].default_value = .9
        im = self.image(tex)
        if im is None:
            bsdf.inputs['Base Color'].default_value = (.5, .5, .5, 1)
            return m
        t = n.new('ShaderNodeTexImage')
        t.image, t.interpolation = im, 'Closest' if im.size[0] <= 32 else 'Linear'
        n.active = t                                      # la vue « Solide » en mode Texture montre cette image
        sortie = t.outputs['Color']
        w, h = im.size
        if h > w and h % w == 0:      # texture animée : la première image
            uv, mp = n.new('ShaderNodeUVMap'), n.new('ShaderNodeMapping')
            mp.inputs['Scale'].default_value = (1, w / h, 1)
            mp.inputs['Location'].default_value = (0, 1 - w / h, 0)
            l.new(uv.outputs[0], mp.inputs[0])
            l.new(mp.outputs[0], t.inputs[0])
        if teinte:
            mx = n.new('ShaderNodeVectorMath')
            mx.operation = 'MULTIPLY'
            mx.inputs[1].default_value = lineaire(teinte) if isinstance(teinte, tuple) else TEINTES[teinte]
            l.new(sortie, mx.inputs[0])
            sortie = mx.outputs[0]
        l.new(sortie, bsdf.inputs['Base Color'])
        l.new(t.outputs['Alpha'], bsdf.inputs['Alpha'])
        if hasattr(m, 'blend_method') and bpy.app.version < (4, 2):
            m.blend_method = 'HASHED' if teinte == 'eau' else 'CLIP'
        return m

    def maillage(self, nom, faces):
        """faces : (points, uv, texture, teinte, …), points déjà placés."""
        e = Etat(faces, nom, False)
        return self.assembler(nom, [(e.p, e.uv, e.mats)])

    def assembler(self, nom, morceaux):
        """Un maillage : morceaux (points [n, 4, 3] du jeu, uv [n, 4, 2], matière de chaque face)."""
        me = bpy.data.meshes.new(nom)
        morceaux = [m for m in morceaux if len(m[0])]
        if not morceaux:
            return me
        idx, mats = {}, []
        for _, _, l in morceaux:
            mats += [idx.setdefault(c, len(idx)) for c in l]
        # (les coins sont donnés dans le sens des aiguilles d'une montre, vus de l'extérieur : on les retourne)
        p = np.concatenate([m[0] for m in morceaux])[:, ::-1].reshape(-1, 3)
        uv = np.concatenate([m[1] for m in morceaux])[:, ::-1].reshape(-1, 2)
        n = len(p)
        me.vertices.add(n)
        me.vertices.foreach_set('co', np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1).astype(np.float32).ravel())
        me.loops.add(n)
        me.loops.foreach_set('vertex_index', np.arange(n, dtype=np.int32))
        me.polygons.add(n // 4)
        me.polygons.foreach_set('loop_start', np.arange(0, n, 4, dtype=np.int32))
        if bpy.app.version < (4, 1):
            me.polygons.foreach_set('loop_total', np.full(n // 4, 4, dtype=np.int32))
        for c in idx:
            me.materials.append(self.matiere(*c))
        me.polygons.foreach_set('material_index', np.array(mats, dtype=np.int32))
        me.update(calc_edges=True)
        couche = me.uv_layers.new(name='uv')
        uv = np.stack([uv[:, 0], 1 - uv[:, 1]], 1)
        couche.data.foreach_set('uv', uv.astype(np.float32).ravel())
        me.update()
        return me

    # ───────────────────────────── la zone

    def etat_bloc(self, texte):
        """« minecraft:oak_stairs[facing=east,…] » → Etat."""
        nom, _, props = texte.rstrip(']').partition('[')
        court = separer(nom)[1]
        if texte == '' or court in INVISIBLES:
            return Etat([], court, False)
        if court in ('water', 'lava', 'bubble_column'):
            eau = court != 'lava'
            pts = [[0, .875, 0], [1, .875, 0], [1, .875, 1], [0, .875, 1]]
            return Etat([(pts, [(0, 0), (1, 0), (1, 1), (0, 1)], 'minecraft:block/' + ('water_still' if eau else 'lava_still'),
                          'eau' if eau else False, 'up')], court, True)
        props = dict(q.split('=', 1) for q in props.split(',') if '=' in q)
        faces = self.res.faces_bloc(nom, props)
        if not faces:
            _, tex = self.res.modele(f'minecraft:block/{court}')
            t = tex.get('particle')
            t = t.get('sprite') if isinstance(t, dict) else t
            t = ':'.join(separer(t)) if t and not t.startswith('#') else 'minecraft:block/oak_planks'
            if court.endswith('_bed'):
                faces = boite(t, (0, 3, 0), (16, 9, 16))
            elif court.endswith(('_sign', '_banner', '_head', '_skull')):
                faces = boite(t, (4, 4, 4), (12, 12, 12))
            else:
                faces = boite(t, (1, 0, 1), (15, 14, 15))
        return Etat(faces, court, any(m in court for m in TRANSPARENTS))

    def preparer(self, z):
        """Ce que les couches ont besoin de savoir. """
        etats = [self.etat_bloc(t) for t in z.palette]
        vue = z.blocs
        noms = {}
        num_nom = np.array([noms.setdefault(e.nom, len(noms)) for e in etats])
        plein = np.array([e.plein for e in etats])
        ty, tz, tx = vue.shape
        borde = np.full((ty + 2, tz + 2, tx + 2), -1, dtype=np.int64)
        borde[1:-1, 1:-1, 1:-1] = vue
        z.rendu = etats, borde, plein, num_nom

    def zone(self, z):
        """Les maillages d'une zone : par couche, (le corps, les dessus cachés par la couche suivante)."""
        self.preparer(z)
        return [self.couche(z, y) for y in range(z.taille[1])]

    def couche(self, z, y):
        etats, borde, plein, num_nom = z.rendu
        borde = borde[y:y + 3]                             # la couche et ses deux voisines
        vue = borde[1, 1:-1, 1:-1]
        corps, dessus = [], []
        for n in np.unique(vue):
            e = etats[n]
            if not len(e.p):
                continue
            zs, xs = np.nonzero(vue == n)
            pos = np.stack([xs, np.full(len(xs), y), zs], 1).astype(np.float32)
            for b in {None, *e.bords}:
                quelles = [i for i, q in enumerate(e.bords) if q == b]
                if not quelles:
                    continue
                ou, cache = pos, None
                if b:
                    d = VERS[b]
                    v = borde[1 + d[1], zs + 1 + d[2], xs + 1 + d[0]]
                    cache = (v >= 0) & (plein[v] | (e.transparent & (num_nom[v] == num_nom[n])))
                    ou = pos[~cache]
                corps.append(self._repeter(e, quelles, ou))
                if b == 'up' and cache.any():
                    dessus.append(self._repeter(e, quelles, pos[cache]))
        return self.assembler(f'dw:couche:{y}', corps), self.assembler(f'dw:dessus:{y}', dessus)

    @staticmethod
    def _repeter(e, quelles, ou):
        p = (e.p[quelles][None] + ou[:, None, None]).reshape(-1, 4, 3)
        uv = np.tile(e.uv[quelles], (len(ou), 1, 1))
        return p, uv, [e.mats[i] for i in quelles] * len(ou)
