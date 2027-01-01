"""Un meuble créé dans Blender, vers le catalogue du serveur : des cubes, comme les modèles de Minecraft, et des formes lisses.

Un mètre = un bloc. Un objet fait de boîtes (ou de plaques), droites ou tournées, garde ses images. Un objet rond part face par
face, en couleurs unies : il faut Minecraft 26.1, sinon il est refusé, avec son nom. Le fichier nouveaux/<id>.json est relu par
/directworld ajouter (Nouveau.java) : tout y est compté meuble tourné à 0, face au sud, depuis le centre de sa case."""
import base64
import itertools
import json
import math
import os
import re
import unicodedata

import bpy
import numpy as np

from . import modeles, tri, vignettes
from .langue import tr

FORMAT = 2
MAX_BLOCS, MAX_CUBES, BEAUCOUP = 6, 512, 150
LISSE, MAX_FACES, LOURD = (26, 1), 4000, 1500       # version du jeu et nombre de faces des formes lisses
DENSITES, MAX_IMAGE = (16, 32, 64), 1024
GENRES = {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'}
CATEGORIES = [c for c in tri.CATEGORIES if c != tri.A_TRIER]
DEMI = np.diag([-1., 1., -1.])                    # l'avant du modèle est au nord ; en jeu, le meuble regarde au sud
JEU = np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]])                                      # Blender → jeu (scene.JEU)


def identifiant(nom):
    """« Borne d'arcade » → borne_d_arcade (le nom des commandes et du fichier)."""
    t = nom.lower().replace('œ', 'oe').replace('æ', 'ae')
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '_', t).strip('_')[:40].strip('_')


def morceaux(context):
    """Les objets choisis qui forment le meuble (ni la zone, ni les meubles du catalogue)."""
    l = [o for o in context.selected_objects if o.type in GENRES and not o.directworld.id and 'dw_couche' not in o]
    return sorted(l, key=lambda o: o.name)


def chef(l, context):
    """L'objet qui garde les réglages du meuble (nom, catégorie…)."""
    actif = context.view_layer.objects.active
    return next((o for o in l if o.directworld_neuf.nom), actif if actif in l else l[0] if l else None)


# ───────────────────────────── matières

def ecran(c):
    c = np.clip(np.asarray(c, dtype=np.float32), 0, 1)
    return np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


class Matieres:
    """Ce qu'on sait lire d'une matière : (couleur [4] à l'écran, image [h, l, 4] haut en premier ou None)."""

    def __init__(self):
        self.lues, self.images, self.soucis = {}, {}, []

    def image(self, im):
        if im not in self.images:
            l, h = im.size
            a = np.empty(l * h * 4, dtype=np.float32)
            im.pixels.foreach_get(a)
            a = a.reshape(h, l, 4)[::-1].copy()
            if im.is_float:
                a[..., :3] = ecran(a[..., :3])
            self.images[im] = a
        return self.images[im]

    def lire(self, mat):
        if mat not in self.lues:
            self.lues[mat] = self._lire(mat)
        return self.lues[mat]

    def _lire(self, mat):
        if mat is None:
            return np.array([.8, .8, .8, 1.], np.float32), None
        n = noeud_couleur(mat)
        if n is None:
            return np.array([*ecran(mat.diffuse_color[:3]), 1], np.float32), None
        c, a = (next((n.inputs[k] for k in noms if k in n.inputs), None) for noms in (('Base Color', 'Color'), ('Alpha',)))
        alpha = 1. if a is None or a.is_linked else float(a.default_value)
        if not c.is_linked:
            return np.array([*ecran(c.default_value[:3]), alpha], np.float32), None
        t = c.links[0].from_node
        if t.type == 'TEX_IMAGE' and t.image and min(t.image.size) > 0 and (
                not t.inputs['Vector'].is_linked or t.inputs['Vector'].links[0].from_node.type == 'UVMAP'):
            im = self.image(t.image)
            if a is None or not a.is_linked:                      # l'image est opaque dans Blender aussi
                im = im.copy()
                im[..., 3] = alpha
            return np.ones(4, np.float32), im
        self.soucis.append(mat.name)
        return np.array([*ecran(mat.diffuse_color[:3]), alpha], np.float32), None


def noeud_couleur(mat):
    """Le premier nœud, en remontant depuis la sortie, qui porte la couleur de la matière."""
    a = mat.node_tree
    s = (a.get_output_node('EEVEE') or a.get_output_node('ALL')) if a else None
    vus, file = set(), [k.from_node for k in s.inputs['Surface'].links] if s else []
    while file:
        n = file.pop(0)
        if n in vus:
            continue
        vus.add(n)
        if n.type in ('BSDF_PRINCIPLED', 'EMISSION') or n.type.startswith('BSDF') and 'Color' in n.inputs:
            return n
        file += [k.from_node for i in n.inputs if i.type == 'SHADER' for k in i.links]
    return None


# ───────────────────────────── cubes

class Cube:
    """Une boîte : centre, demi-tailles et axes (colonnes), en blocs du jeu, l'avant au sud."""

    def __init__(self, centre, demis, axes, triangles):
        self.centre, self.demis, self.axes = centre, demis, axes
        self.triangles = triangles                            # (points [n, 3, 3], uv [n, 3, 2], matières [n])


def boite(p):
    """(centre, demi-tailles, axes) si ces points sont les coins d'une boîte ou d'une plaque, sinon None."""
    n = len(p)
    if n not in (4, 8):
        return None
    c = p.mean(0)
    d = p[1:] - p[0]
    taille = np.abs(p - c).max()
    if taille < 1e-5:
        return None
    for t in itertools.combinations(range(n - 1), 3 if n == 8 else 2):
        e = d[list(t)]
        long = np.linalg.norm(e, axis=1)
        if long.min() < 1e-5:
            continue
        u = e / long[:, None]
        if np.abs(u @ u.T - np.eye(len(u))).max() > 2e-3 or np.abs(p[0] + e.sum(0) / 2 - c).max() > 1e-3 * max(1, taille):
            continue
        # chaque point est à un coin : à ± la demi-taille sur chaque axe
        if np.abs(np.abs((p - c) @ u.T) - long / 2).max() > 1e-3 * max(1, taille):
            continue
        if n == 4:
            u, long = np.vstack([u, np.cross(u[0], u[1])]), np.append(long, 0)
        return c, long / 2, u.T
    return None


def redresser(demis, axes):
    """Les mêmes axes, dans l'ordre et le sens les plus proches des axes du monde : la plus petite rotation à écrire."""
    choix = []
    for ordre in itertools.permutations(range(3)):
        q = axes[:, ordre]
        s = np.sign(np.diag(q))
        s[s == 0] = 1
        q = q * s
        if np.linalg.det(q) < 0:                             # retourner l'axe qui y perd le moins : une boîte est symétrique
            q[:, int(np.argmin(np.diag(q)))] *= -1
        choix.append((np.trace(q), ordre, q))
    _, ordre, q = max(choix, key=lambda a: a[0])
    return demis[list(ordre)], q


def angles(q):
    """(x, y, z) en degrés, appliqués dans cet ordre, comme le jeu."""
    a = [math.degrees(v) for v in (math.atan2(q[2, 1], q[2, 2]), -math.asin(max(-1, min(1, q[2, 0]))), math.atan2(q[1, 0], q[0, 0]))]
    return [0. if abs(v) < .02 else round(v, 3) + 0. for v in a]


def groupes(n, aretes):
    """Les ensembles de sommets reliés entre eux : un numéro par sommet."""
    g = np.arange(n)
    while len(aretes):
        m = np.minimum(g[aretes[:, 0]], g[aretes[:, 1]])
        avant = g.copy()
        np.minimum.at(g, aretes[:, 0], m)
        np.minimum.at(g, aretes[:, 1], m)
        if (g == avant).all():
            break
    return g


class Lisse:
    """Des faces sans épaisseur : carrés étirés (o, o + u, o + u + v, o + v), ou leur moitié (o, o + u, o + v)."""

    def __init__(self, points, uv, triangle, mats):
        self.points, self.uv, self.triangle, self.mats = points, uv, triangle, mats        # [n, 3 (o, u, v), 3], [n, 3, 2], [n], [n]

    def coins(self):
        """Tous les points dessinés : [n, 3, 3]."""
        return np.concatenate([self.points, (self.points[:, 1] + self.points[:, 2] - self.points[:, 0])[~self.triangle][:, None].repeat(3, 1)])


def lisser(co, tv, tl, uv, mats, ilots, poly, debut, total, lv):
    """Les faces d'un objet qui n'est pas en boîtes. Le jeu ne montre qu'un côté : une forme ouverte est doublée, une forme à l'envers retournée."""
    p = co[tv]
    points, coord, tri_, m = [p], [uv[tl]], [np.ones(len(tv), bool)], list(mats)
    ile = [ilots[tv[:, 0]]]
    # un polygone à quatre coins en parallélogramme : un carré au lieu de deux triangles
    q = np.unique(poly[total[poly] == 4])
    if len(q):
        l = debut[q][:, None] + np.arange(4)
        c = co[lv[l]]
        ok = np.abs(c[:, 0] + c[:, 2] - c[:, 1] - c[:, 3]).max(1) < 2e-4
        q, l, c = q[ok], l[ok], c[ok]
        seul = ~np.isin(poly, q)
        premier = {int(k): i for i, k in reversed(list(enumerate(poly)))}
        points, coord, tri_ = [p[seul], c[:, [0, 1, 3]]], [uv[tl[seul]], uv[l[:, [0, 1, 3]]]], [np.ones(seul.sum(), bool), np.zeros(len(q), bool)]
        ile = [ile[0][seul], ilots[lv[l[:, 0]]]]
        m = [a for a, s in zip(mats, seul) if s] + [mats[premier[int(k)]] for k in q]
    points, coord, tri_, ile = (np.concatenate(a) for a in (points, coord, tri_, ile))
    # par morceau : fermé ou ouvert, à l'endroit ou à l'envers
    _, s = np.unique(np.round(co, 4), axis=0, return_inverse=True)
    s = s.reshape(-1)[tv]
    ar = np.sort(np.concatenate([s[:, [0, 1]], s[:, [1, 2]], s[:, [2, 0]]]), 1)
    ar, de = ar[ar[:, 0] != ar[:, 1]], np.tile(ilots[tv[:, 0]], 3)[ar[:, 0] != ar[:, 1]]
    _, n, fois = np.unique(ar, axis=0, return_inverse=True, return_counts=True)
    ouverts = np.unique(de[fois[n.reshape(-1)] == 1])
    r = p - co.mean(0)
    volume = np.einsum('ij,ij->i', r[:, 0], np.cross(r[:, 1], r[:, 2]))
    envers = [k for k in np.unique(ilots[tv[:, 0]]) if k not in ouverts and volume[ilots[tv[:, 0]] == k].sum() < 0]
    f = np.isin(ile, envers)
    points[f], coord[f] = points[f][:, [0, 2, 1]], coord[f][:, [0, 2, 1]]
    d = np.isin(ile, ouverts)
    if d.any():
        points, coord, tri_ = (np.concatenate([a, b]) for a, b in ((points, points[d][:, [0, 2, 1]]), (coord, coord[d][:, [0, 2, 1]]), (tri_, tri_[d])))
        m += [a for a, k in zip(m, d) if k]
    return Lisse(points, coord, tri_, m)


def lire_objet(ob, dg, rot):
    """Les cubes d'un objet, modificateurs compris ; une Lisse s'il n'est pas fait que de boîtes."""
    e = ob.evaluated_get(dg)
    me = e.to_mesh()
    if me is None:
        return []
    try:
        me.calc_loop_triangles()
        nv, nt = len(me.vertices), len(me.loop_triangles)
        if not nt:
            return []
        lire = lambda l, champ, n, genre=np.float64: (lambda a: (l.foreach_get(champ, a), a)[1])(np.empty(n, genre))        # noqa: E731
        co = lire(me.vertices, 'co', nv * 3, np.float32).reshape(-1, 3).astype(np.float64)
        m = np.array(ob.matrix_world, dtype=np.float64)
        co = (co @ m[:3, :3].T + m[:3, 3]) @ rot.T
        tv = lire(me.loop_triangles, 'vertices', nt * 3, np.int32).reshape(-1, 3)
        tl = lire(me.loop_triangles, 'loops', nt * 3, np.int32).reshape(-1, 3)
        mats = lire(me.loop_triangles, 'material_index', nt, np.int32)
        couche = next((u for u in me.uv_layers if u.active_render), None)
        uv = lire(couche.data, 'uv', len(me.loops) * 2, np.float32).reshape(-1, 2) if couche else np.zeros((len(me.loops), 2))
        ar = lire(me.edges, 'vertices', len(me.edges) * 2, np.int32).reshape(-1, 2)
        slots = [s.material for s in ob.material_slots] or [None]
        mats = [slots[min(int(i), len(slots) - 1)] for i in mats]
        _, soude = np.unique(np.round(co, 4), axis=0, return_inverse=True)
        essais = []
        for g in (groupes(nv, ar), groupes(nv, soude.reshape(-1)[ar])[soude.reshape(-1)]):       # tel quel, puis bords recollés
            cubes = []
            for k in np.unique(g[tv[:, 0]]):
                t = np.nonzero(g[tv[:, 0]] == k)[0]
                s = np.unique(tv[t])
                pts = co[s][np.unique(np.round(co[s], 4), axis=0, return_index=True)[1]]
                b = boite(pts)
                if b is None:
                    break
                cubes.append(Cube(b[0], *redresser(*b[1:]), (co[tv[t]], uv[tl[t]], [mats[i] for i in t])))
            else:
                essais.append(cubes)
        if essais:
            return min(essais, key=len)
        poly = lire(me.loop_triangles, 'polygon_index', nt, np.int32)
        return lisser(co, tv, tl, uv, mats, groupes(nv, soude.reshape(-1)[ar])[soude.reshape(-1)], poly,
                      lire(me.polygons, 'loop_start', len(me.polygons), np.int32), lire(me.polygons, 'loop_total', len(me.polygons), np.int32),
                      lire(me.loops, 'vertex_index', len(me.loops), np.int32))
    finally:
        e.to_mesh_clear()


# ───────────────────────────── mesure (panneau)

def tour(avant):
    """Rotation autour de la hauteur qui amène l'avant choisi vers -Y (avant : quarts de tour, 0 = -Y, 1 = +X…)."""
    c, s = round(math.cos(avant * math.pi / 2)), round(math.sin(avant * math.pi / 2))
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]], dtype=np.float64)


class Mesure:
    """Les cubes et les faces lisses de la sélection ; lo et hi : leur boîte, en blocs du jeu, l'avant au sud (None : rien)."""

    def __init__(self, context, l, avant):
        dg = context.evaluated_depsgraph_get()
        self.avant, self.cubes, self.ronds, self.lisses = avant, [], [], []
        for o in l:
            c = lire_objet(o, dg, JEU @ tour(avant))
            if isinstance(c, Lisse):
                self.ronds.append(o.name)
                self.lisses.append(c)
            else:
                self.cubes += c
        self.nb_faces = sum(len(c.triangle) for c in self.lisses)
        p = [c.triangles[0].reshape(-1, 3) for c in self.cubes] + [c.coins().reshape(-1, 3) for c in self.lisses]
        self.lo, self.hi = (np.concatenate(p).min(0), np.concatenate(p).max(0)) if p else (None, None)


def taille_auto(m):
    """Largeur, profondeur, hauteur en blocs ; deux pixels qui dépassent (une poignée) ne prennent pas un bloc de plus."""
    d = m.hi - m.lo
    return [max(1, min(MAX_BLOCS, math.ceil(float(d[i]) - .126))) for i in (0, 2, 1)]


def cases(taille, pose):
    """Les blocs occupés, comptés depuis celui où l'on pose : vers le fond (ou devant le mur), et vers le haut (ou sous le plafond)."""
    l, p, h = taille
    return [(x, y if pose != 'plafond' else -y, z if pose == 'mur' else -z)
            for y in range(h) for z in range(p) for x in range(-((l - 1) // 2), l // 2 + 1)]


def decalage(m, taille, pose):
    """De la scène (repère du jeu) à la case : posé au sol, pendu au plafond, ou le dos au mur et à mi-hauteur."""
    c = np.array(cases(taille, pose))
    lo, hi = c.min(0) - .5, c.max(0) + .5
    d = (lo + hi) / 2 - (m.lo + m.hi) / 2
    if pose == 'mur':
        d[2] = lo[2] - m.lo[2]
    else:
        d[1] = hi[1] - m.hi[1] if pose == 'plafond' else lo[1] - m.lo[1]
    return d


def clignotent(cubes):
    """Deux faces au même endroit et du même côté : le jeu hésite entre les deux. Rend [(numéro, numéro, axe)], cubes parallèles seulement."""
    n = len(cubes)
    if n < 2:
        return []
    ax, ce, de = (np.array([getattr(c, k) for c in cubes]) for k in ('axes', 'centre', 'demis'))
    out, px = [], 1 / 16
    bas = min(c.triangles[0][:, :, 1].min() for c in cubes)
    for i in range(n - 1):
        j = i + 1 + np.nonzero(np.abs(ax[i + 1:] - ax[i]).max((1, 2)) < 1e-3)[0]
        if not len(j):
            continue
        ci, cj = ce[i] @ ax[i], ce[j] @ ax[i]
        lo, hi = np.maximum(ci - de[i], cj - de[j]), np.minimum(ci + de[i], cj + de[j])
        for a in range(3):
            b, c = (k for k in range(3) if k != a)
            large = ((hi - lo)[:, [b, c]] > .5 * px).all(1)
            for s in (-1, 1):
                plan = ci[a] + s * de[i][a]
                for k in np.nonzero(large & (np.abs(cj[:, a] + s * de[j][:, a] - plan) < .03 * px))[0]:
                    p = (lo[k] + hi[k]) / 2
                    p[a] = plan + s * .05 * px
                    monde = ax[i] @ p
                    if monde[1] < bas or (np.abs(np.einsum('nij,ni->nj', ax, monde - ce)) < de).all(1).any():
                        continue                              # sous le meuble, ou caché dans un autre cube
                    out.append((i, int(j[k]), 'xyz'[a]))
    return out


def lisse_connu(version):
    return tuple(int(a) for a in re.findall(r'\d+', version or '')[:2]) >= LISSE


def possible(m, version=None):
    """Vrai si ce meuble peut devenir un modèle (l'image du panneau)."""
    return m.lo is not None and (not m.ronds or lisse_connu(version)) and len(m.cubes) <= MAX_CUBES and m.nb_faces <= MAX_FACES and (
        max(m.hi - m.lo) <= MAX_BLOCS + 1e-3)


def verifier(m, nom, taille, version=None):
    """[(texte, genre)] ; genre : 'ok', 'attention' (part quand même) ou 'non'."""
    r = []
    if not identifiant(nom):
        r.append((tr("Donne-lui un nom"), 'non'))
    if m.ronds and not lisse_connu(version):
        r.append((tr("« {} »", m.ronds[0]) + (tr(" et {} autres ne sont pas des cubes", len(m.ronds) - 1) if len(m.ronds) > 1 else tr(" n'est pas un cube"))
                  + tr(" : il faut Minecraft 26.1") + (tr(" (serveur en {})", version) if version else tr(", ouvre d'abord une zone du serveur")), 'non'))
    n = len(m.cubes)
    if m.lo is None:
        return r + [(tr("Rien à envoyer"), 'non')]
    if n > MAX_CUBES:
        r.append((tr("{} cubes : {} au plus", n, MAX_CUBES), 'non'))
    elif n > BEAUCOUP:
        r.append((tr("{} cubes : un peu lourd, à poser en petit nombre", n), 'attention'))
    elif n:
        r.append((tr("{} cubes" if n > 1 else "{} cube", n), 'ok'))
    if m.nb_faces > MAX_FACES:
        r.append((tr("{} faces lisses : {} au plus", m.nb_faces, MAX_FACES), 'non'))
    elif m.nb_faces > LOURD:
        r.append((tr("{} faces lisses : un peu lourd, à poser en petit nombre", m.nb_faces), 'attention'))
    elif m.nb_faces:
        r.append((tr("{} faces lisses", m.nb_faces), 'ok'))
    d = (m.hi - m.lo)[[0, 2, 1]]
    if max(d) > MAX_BLOCS + 1e-3:
        r.append((tr("Trop grand : {} blocs au plus de chaque côté", MAX_BLOCS), 'non'))
    else:
        trop = [tr("{} px en {}", round((v - t) * 16), q) for v, t, q in zip(d, taille, (tr("largeur"), tr("profondeur"), tr("hauteur"))) if (v - t) * 16 >= .5]
        r.append((tr("Dépasse de ses blocs : {}", ', '.join(trop)), 'attention') if trop else (tr("Tient dans ses blocs"), 'ok'))
    f = clignotent(m.cubes)
    if f:
        r.append((tr("{} endroits où deux faces se touchent à plat : ça clignotera, décale de 0,2 pixel" if len(f) > 1 else
                     "{} endroit où deux faces se touchent à plat : ça clignotera, décale de 0,2 pixel", len(f)), 'attention'))
    v = tuple(int(a) for a in re.findall(r'\d+', version or '')[:3])
    if v and v < (1, 21, 11):
        a = [angles(c.axes) for c in m.cubes]
        if any(sum(b != 0 for b in q) > 1 for q in a):
            r.append((tr("Un cube penché dans deux sens : il faut Minecraft 1.21.11 (serveur en {})", version), 'non'))
        elif v < (1, 21, 6) and any(abs(b / 22.5 - round(b / 22.5)) > .002 for q in a for b in q):
            r.append((tr("Avec Minecraft {}, un cube se tourne de 22,5° en 22,5°", version), 'non'))
    return r


# ───────────────────────────── image : une seule pour tout le meuble

def pixels_entiers(l, coins, axe):
    """(colonnes, lignes) si la face montre des pixels entiers d'une seule image, droits : ils sont gardés tels quels. Sinon None."""
    pts, uv, im = l[0]
    if any(i is not im for _, _, i in l) or im is None:
        return None
    a = [i for i in range(3) if i != axe]
    m = np.column_stack([pts[1][a] - pts[0][a], pts[2][a] - pts[0][a]])
    if abs(np.linalg.det(m)) < 1e-12:
        return None
    k = np.array(im.shape[1::-1])
    plan = np.column_stack([uv[1] - uv[0], uv[2] - uv[0]]) @ np.linalg.inv(m)
    ou = lambda p: (uv[0] + plan @ (p[a] - pts[0][a])) * k                                                  # noqa: E731
    if any(np.abs(ou(p) - u * k).max() > .05 for q, w, _ in l for p, u in zip(q, w)):
        return None                                                # deux morceaux d'image sur la même face
    hg, hd, bg = map(ou, coins)
    d, b = hd - hg, bg - hg
    if np.abs(hg - np.round(hg)).max() > .03 or abs(d[0] * d[1]) + abs(b[0] * b[1]) > .05:
        return None
    n = [float(np.abs(v).max()) for v in (d, b)]
    trop = [np.linalg.norm(np.array(c) - coins[0]) * DENSITES[-1] * 1.05 for c in coins[1:]]
    if any(abs(v - round(v)) > .03 or v < .97 or v > max(t, 1.05) for v, t in zip(n, trop)):
        return None
    return round(n[0]), round(n[1])


def dessiner_cote(cube, cote, matieres, dens):
    """Les pixels d'un côté, vu de l'extérieur, haut en premier ; None s'il n'a pas de face."""
    axe = 'xyz'.index({'east': 'x', 'west': 'x', 'up': 'y', 'down': 'y'}.get(cote, 'z'))
    # le modèle est tourné d'un demi-tour (DEMI) : « north » du modèle est le sud d'ici
    sens = {'east': -1, 'west': 1, 'up': 1, 'down': -1, 'north': 1, 'south': -1}[cote]
    pts, uv, mats = cube.triangles
    loc = (pts - cube.centre) @ cube.axes                                                # dans les axes de la boîte
    la = np.nonzero(np.abs(loc[:, :, axe] - sens * cube.demis[axe]).max(1) < 2e-3)[0]
    if not len(la):
        return None
    lus = [matieres.lire(mats[i]) for i in la]
    coins = np.array(modeles.coins(cote, tuple(-cube.demis), tuple(cube.demis)), dtype=np.float64) @ DEMI
    hg, hd, _, bg = coins
    larg, haut = np.linalg.norm(hd - hg), np.linalg.norm(bg - hg)
    if min(larg, haut) < 1e-5:
        return None
    if all(im is None for _, im in lus) and all((c == lus[0][0]).all() for c, _ in lus):
        return lus[0][0].reshape(1, 1, 4)
    nl, nh = pixels_entiers([(loc[i], uv[i], im) for i, (_, im) in zip(la, lus)], (hg, hd, bg), axe) or (
        max(1, round(larg * dens)), max(1, round(haut * dens)))
    u, v = np.meshgrid((np.arange(nl) + .5) / nl, (np.arange(nh) + .5) / nh)
    p = hg + u[..., None] * (hd - hg) + v[..., None] * (bg - hg)
    autres = [i for i in range(3) if i != axe]
    p = p[..., autres]
    out, mieux = np.zeros((nh, nl, 4), np.float32), np.full((nh, nl), -np.inf)
    for i, (coul, im) in zip(la, lus):
        a, b, c = loc[i][:, autres]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-12:
            continue
        d = p - a
        k1 = (d[..., 0] * (c[1] - a[1]) - d[..., 1] * (c[0] - a[0])) / det
        k2 = (d[..., 1] * (b[0] - a[0]) - d[..., 0] * (b[1] - a[1])) / det
        dedans = np.minimum(np.minimum(k1, k2), 1 - k1 - k2)
        ok = dedans > np.maximum(mieux, -.02)
        mieux[ok] = dedans[ok]
        if im is None:
            out[ok] = coul
            continue
        q = uv[i][0] + k1[ok][:, None] * (uv[i][1] - uv[i][0]) + k2[ok][:, None] * (uv[i][2] - uv[i][0])
        h, l = im.shape[:2]
        out[ok] = im[np.floor((1 - q[:, 1]) * h + 1e-4).astype(int) % h, np.floor(q[:, 0] * l + 1e-4).astype(int) % l]
    return out


def densite(cubes, matieres):
    """Pixels par bloc à garder : ceux des images, arrondis à 16, 32 ou 64 ; les miettes ne comptent pas."""
    d, aires = [], []
    for c in cubes:
        pts, uv, mats = c.triangles
        for i, mat in enumerate(mats):
            im = matieres.lire(mat)[1]
            aire = np.linalg.norm(np.cross(pts[i, 1] - pts[i, 0], pts[i, 2] - pts[i, 0]))
            if im is not None and aire > 1e-9:
                a, b = uv[i, 1] - uv[i, 0], uv[i, 2] - uv[i, 0]
                d.append(math.sqrt(abs(a[0] * b[1] - a[1] * b[0]) * im.shape[0] * im.shape[1] / aire))
                aires.append(aire)
    if not d:
        return DENSITES[0]
    o = np.argsort(d)
    v = np.array(d)[o][np.searchsorted(np.cumsum(np.array(aires)[o]), sum(aires) / 2)]
    return next((k for k in DENSITES if v <= k * 1.2), DENSITES[-1])


def ranger_images(l):
    """Range des images dans un carré : (carré [n, n, 4], [(x, y)]), ou None si elles n'y tiennent pas."""
    ordre = sorted(range(len(l)), key=lambda i: (-l[i].shape[0], -l[i].shape[1]))
    n = 16
    while n <= MAX_IMAGE:
        ou, x, y, haut = {}, 0, 0, 0
        for i in ordre:
            h, w = l[i].shape[:2]
            if x + w > n:
                x, y, haut = 0, y + haut, 0
            if w > n or y + h > n:
                break
            ou[i] = (x, y)
            x, haut = x + w, max(haut, h)
        else:
            a = np.zeros((n, n, 4), np.float32)
            for i, (x, y) in ou.items():
                a[y:y + l[i].shape[0], x:x + l[i].shape[1]] = l[i]
            return a, [ou[i] for i in range(len(l))]
        n *= 2
    return None


def _formes():
    y, x = np.mgrid[0:64, 0:64]
    t = np.ones((64, 64, 4), np.float32)
    t[..., 3] = x <= y
    return {'carre': np.ones((1, 1, 4), np.float32), 'triangle': t}


FORMES = _formes()                                  # les mêmes que Nouveau.java
SONDES = [(a / 4, b / 4) for a in range(5) for b in range(5)]


class Modele:
    """Le modèle de Minecraft : elements, son image, ses faces lisses, et où il va (deplacement, echelle)."""

    def __init__(self, m, taille, pose):
        self.matieres = Matieres()
        dec = decalage(m, taille, pose)
        self.elements = None
        for self.echelle in (1, 2):                            # un modèle ne dépasse pas 3 blocs : agrandi deux fois au besoin
            self.deplacement = np.round(((m.lo + m.hi) / 2 + dec) * 16) / 16
            l = [self.element(c, dec) for c in m.cubes]
            if all(-16 <= v <= 32 for e in l for v in e['from'] + e['to']):
                self.elements = l
                break
        if self.elements is None:
            raise ValueError(tr("Un cube tourné est trop long pour Minecraft"))
        self.unies, self.image, self.densite = [], None, DENSITES[0]
        self.lisse = [f for c in m.lisses for f in self.lisser(c, dec)]
        if not m.cubes:
            if not self.lisse:
                raise ValueError(tr("Toutes les matières sont transparentes"))
            return
        voulue = densite(m.cubes, self.matieres)
        for self.densite in [d for d in reversed(DENSITES) if d <= voulue]:
            if self.habiller(m.cubes):
                return
        raise ValueError(tr("Trop d'images différentes : simplifie les textures"))

    def lisser(self, c, dec):
        """[(genre, couleur [3], o, u, v)] autour du centre du modèle ; une image devient, face par face, sa couleur moyenne."""
        out, pts = [], (c.points + dec - self.deplacement) @ DEMI
        for p, uv, tri_, mat in zip(pts, c.uv, c.triangle, c.mats):
            (coul, im), perdu = self.matieres.lire(mat), False
            if im is not None:
                h, l = im.shape[:2]
                q = np.array([uv[0] + a * (uv[1] - uv[0]) + b * (uv[2] - uv[0]) for a, b in SONDES if not tri_ or a + b <= 1])
                px = im[np.floor((1 - q[:, 1]) * h).astype(int) % h, np.floor(q[:, 0] * l).astype(int) % l]
                a = px[:, 3:]
                perdu = np.ptp(px, 0).max() > .2                  # un vrai dessin, pas un simple grain
                coul = np.append((px[:, :3] * a).sum(0) / max(float(a.sum()), 1e-6), a.mean())
            if coul[3] < .1:
                continue
            if mat is not None and mat.name not in self.unies and (perdu or coul[3] < .95):
                self.unies.append(mat.name)
            u, v = p[1] - p[0], p[2] - p[0]
            if np.linalg.norm(np.cross(u, v)) > 1e-7:
                out.append(('triangle' if tri_ else 'carre', np.round(np.clip(coul[:3], 0, 1) * 255) / 255, p[0], u, v))
        return out

    def faces_lisses(self):
        """Pour le serveur : [genre, couleur, 12 nombres], le carré de 1 bloc (face au sud) étiré à sa place."""
        out = []
        for g, c, o, u, v in self.lisse:
            n = np.cross(u, v)
            q = np.column_stack([u, v, n / np.linalg.norm(n), o + .5])
            r, w, b = (int(round(float(k) * 255)) for k in c)
            out.append([int(g == 'triangle'), r << 16 | w << 8 | b] + [round(float(k), 5) + 0. for k in q.reshape(-1)])
        return out

    def tableau(self, forme):
        """Les pixels d'une face rendue par « faces »."""
        return FORMES.get(forme, self.image)

    def element(self, c, dec):
        centre = 8 + 16 / self.echelle * (DEMI @ (c.centre + dec - self.deplacement))
        d = 16 / self.echelle * c.demis
        propre = lambda v: [round(float(a), 4) + 0. for a in v]                                                # noqa: E731
        e = {'from': propre(centre - d), 'to': propre(centre + d)}
        a = angles(DEMI @ c.axes @ DEMI)
        if any(a):
            r = {'origin': propre(centre)}
            if sum(v != 0 for v in a) == 1:
                i = next(i for i, v in enumerate(a) if v)
                r.update(axis='xyz'[i], angle=a[i])
            else:
                r.update(x=a[0], y=a[1], z=a[2])
            e['rotation'] = r
        return e

    def habiller(self, cubes):
        images, cles, faces = [], {}, []
        for i, c in enumerate(cubes):
            for cote in modeles.COTES:
                a = dessiner_cote(c, cote, self.matieres, self.densite)
                if a is None or a[..., 3].max() < .004:
                    continue
                if (a == a[0, 0]).all():
                    a = a[:1, :1]
                a = np.round(np.clip(a, 0, 1) * 255) / 255
                k = (a.shape, a.tobytes())
                if k not in cles:
                    cles[k] = len(images)
                    images.append(a.astype(np.float32))
                faces.append((i, cote, cles[k]))
        if not faces:
            raise ValueError(tr("Toutes les matières sont transparentes"))
        r = ranger_images(images)
        if r is None:
            return False
        self.image, ou = r
        k = 16 / len(self.image)
        for e in self.elements:
            e['faces'] = {}
        for i, cote, n in faces:
            (x, y), (h, l) = ou[n], images[n].shape[:2]
            b = .25 if h == l == 1 else .01                    # un rien en dedans : jamais la couleur du voisin
            self.elements[i]['faces'][cote] = {'uv': [round(v * k, 5) for v in (x + b, y + b, x + l - b, y + h - b)], 'texture': '#0'}
        return True

    def faces(self):
        """Pour la petite image : comme modeles.faces_modele, placé en jeu."""
        carre = [(0, 0), (1, 0), (1, 1), (0, 1)]
        return self.faces_cubes() + [(np.array([o + v, o + u + v, o + u, o]) @ DEMI + self.deplacement, carre, g, tuple(float(k) for k in c))
                                     for g, c, o, u, v in self.lisse]

    def faces_cubes(self):
        out = []
        for e in self.elements:
            for cote, d in e['faces'].items():
                p = np.array([modeles.tourner_element(q, e.get('rotation')) for q in modeles.coins(cote, e['from'], e['to'])])
                u0, v0, u1, v1 = [v / 16 for v in d['uv']]
                out.append((((p - 8) / 16 * self.echelle) @ DEMI + self.deplacement, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], None, False))
        return out

    def vignette(self, cote=vignettes.COTE):
        f = self.faces()
        return vignettes.dessiner(np.array([a[0] for a in f]), f, self.tableau, cote)

    def json(self):
        """Dans la main, au sol et dans l'inventaire : ramené à la taille d'un bloc (un meuble lisse y montre son icône)."""
        p = np.array([a[0] for a in self.faces_cubes()])
        lo, hi = p.min((0, 1)), p.max((0, 1))
        k = round(min(1., 1 / float(max(hi - lo))) * self.echelle, 3)
        c = DEMI @ ((lo + hi) / 2 - self.deplacement) * 16 / self.echelle

        def vue(angle, taille, y=0.):
            # le jeu tourne puis déplace : on ramène le milieu du meuble au centre
            q = [float(v) * taille for v in c]
            for axe, a in zip('zyx', reversed(angle)):
                q = modeles.tourner_axe(q, axe, a)
            t = [round(max(-80, min(80, -v)), 3) + 0. for v in q]
            return {'rotation': angle, 'translation': [t[0], t[1] + y, t[2]], 'scale': [round(taille, 3)] * 3}

        return {'elements': self.elements, 'display': {
            'gui': vue([30, 225, 0], .62 * k), 'ground': vue([0, 0, 0], .4 * k, 3), 'fixed': vue([0, 0, 0], k),
            'thirdperson_righthand': vue([75, 225, 0], .375 * k, 2.5), 'thirdperson_lefthand': vue([75, 225, 0], .375 * k, 2.5),
            'firstperson_righthand': vue([0, 225, 0], .4 * k), 'firstperson_lefthand': vue([0, 225, 0], .4 * k)}}


# ───────────────────────────── le fichier

def sieges(m, taille, pose):
    """Une place par bloc de large, sur ce qu'il y a de plus haut au milieu du meuble (l'assise, pas le dossier)."""
    dec, out = decalage(m, taille, pose), []
    z = float((m.lo[2] + m.hi[2]) / 2 + dec[2])
    for x in sorted({c[0] for c in cases(taille, pose)}):
        haut = []
        for c in m.cubes:
            # la droite verticale (x, z) contre la boîte
            o, s = c.axes.T @ (np.array([x, 0, z]) - c.centre - dec), c.axes.T @ np.array([0., 1, 0])
            t0, t1 = -np.inf, np.inf
            for a, b, d in zip(o, s, c.demis):
                if abs(b) < 1e-9:
                    if abs(a) > d:
                        t0 = np.inf
                else:
                    t0, t1 = max(t0, min((-d - a) / b, (d - a) / b)), min(t1, max((-d - a) / b, (d - a) / b))
            if t0 <= t1:
                haut.append(t1)
        for c in m.lisses:
            o, a, b = (c.points[:, i] + dec for i in range(3))
            u, v, d = a - o, b - o, np.array([x, 0, z]) - o
            det = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]
            k = np.abs(det) > 1e-9
            s = (d[k, 0] * v[k, 2] - d[k, 2] * v[k, 0]) / det[k]
            t = (u[k, 0] * d[k, 2] - u[k, 2] * d[k, 0]) / det[k]
            dans = (s >= -1e-5) & (t >= -1e-5) & np.where(c.triangle[k], s + t <= 1 + 1e-5, (s <= 1 + 1e-5) & (t <= 1 + 1e-5))
            haut += list((o[k, 1] + s * u[k, 1] + t * v[k, 1])[dans])
        if haut:
            out.append([float(x), round(float(max(haut)), 4), round(z, 4)])
    if not out:
        raise ValueError(tr("Rien sous le milieu du meuble pour s'asseoir"))
    return out


def construire(context, l, reglage, taille, version=None):
    """(Le meuble prêt à envoyer, son Modele)."""
    m = Mesure(context, l, reglage.avant)
    non = [t for t, g in verifier(m, reglage.nom, taille, version) if g == 'non']
    if non:
        raise ValueError(non[0])
    mod = Modele(m, taille, reglage.pose)
    commande, c = reglage.commande.strip(), CATEGORIES[int(reglage.categorie[1:])]
    if reglage.clic == 'commande' and not commande:
        raise ValueError(tr("Écris la commande à lancer au clic"))
    return dict(format=FORMAT, id=identifiant(reglage.nom), nom=reglage.nom.strip(), pose=reglage.pose, cases=cases(taille, reglage.pose),
                solide=bool(reglage.solide), clic=reglage.clic, sieges=sieges(m, taille, reglage.pose) if reglage.clic == 'asseoir' else [],
                categorie=[c, tri.EN_ANGLAIS[c]], rangees=reglage.rangees, commande=commande if reglage.clic == 'commande' else '',
                deplacement=[float(v) for v in mod.deplacement], echelle=mod.echelle,
                **(dict(modele=mod.json(), image=png64(mod.image)) if mod.elements else {}),
                **(dict(lisse=mod.faces_lisses(), icone=png64(mod.vignette(128)[::-1])) if mod.lisse else {})), mod


def png64(im):
    return base64.b64encode(tri.png(im)).decode()


def ecrire(fiche, dossier):
    f = os.path.join(dossier, 'nouveaux', fiche['id'] + '.json')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8', newline='') as w:
        json.dump(fiche, w, ensure_ascii=False, separators=(',', ':'))
    return f


# ───────────────────────────── cadre et flèche de la vue 3D

def traits(m, taille, pose):
    """(arêtes du cadre, flèche de l'avant), en points de la scène."""
    dec, c = decalage(m, taille, pose), np.array(cases(taille, pose))
    lo, hi = c.min(0) - .5 - dec, c.max(0) + .5 - dec
    xs, ys, zs = (np.linspace(lo[i], hi[i], round(hi[i] - lo[i]) + 1) for i in range(3))
    cadre = []
    for y in ys:                                          # un tour par étage, puis les montants
        t = [(lo[0], y, lo[2]), (hi[0], y, lo[2]), (hi[0], y, hi[2]), (lo[0], y, hi[2])]
        for i in range(4):
            cadre += [t[i], t[(i + 1) % 4]]
    for x in xs[1:-1]:
        cadre += [(x, lo[1], lo[2]), (x, lo[1], hi[2])]
    for z in zs[1:-1]:
        cadre += [(lo[0], lo[1], z), (hi[0], lo[1], z)]
    for x, z in ((lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])):
        cadre += [(x, lo[1], z), (x, hi[1], z)]
    x, y, z = (lo[0] + hi[0]) / 2, lo[1] + .01, hi[2]
    p = (x, y, z + .6)
    fleche = [(x, y, z + .1), p, p, (x - .15, y, z + .45), p, (x + .15, y, z + .45)]
    r = (JEU @ tour(m.avant)).T                             # retour dans la scène
    return [tuple(r @ np.array(k)) for k in cadre], [tuple(r @ np.array(k)) for k in fleche]
