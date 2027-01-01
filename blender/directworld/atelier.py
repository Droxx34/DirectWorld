"""Pour Claude : construire un meuble en cubes d'un seul appel, prêt pour la carte « Nouveau meuble ».

    from directworld import atelier            (le nom du module installé : voir atelier.__name__)
    atelier.fabriquer("Tabouret", {'bois': {'couleur': '#9a6a3a', 'grain': .08},
                                   'coussin': {'dessin': ["rrrr", "rRRr", "rrrr"], 'couleurs': {'r': '#a02020', 'R': '#c03030'}}},
                      [dict(de=(4, 4, 0), a=(12, 12, 8), matiere='bois'),
                       dict(de=(3, 3, 8), a=(13, 13, 10), matiere='bois', faces={'dessus': 'coussin'}, tour=(0, 0, 45))],
                      clic='asseoir')

Tout est en pixels (16 = un bloc) dans les axes de Blender : x vers la droite, y vers le fond (l'avant est à y = 0), z en haut.
« tour » : degrés autour du centre du cube. Un « dessin » s'étire sur toute la face ; une couleur à grain reste à 16 pixels par bloc.
Formes lisses (Minecraft 26.1 et plus) : « arrondi » donne des bords ronds à un cube, en pixels ; « forme » le remplace par une
« boule » ou un « cylindre » (debout, à coucher avec « tour ») de même taille ; « pas » règle la finesse. Une seule couleur par morceau.
Refaire avec le même nom remplace le meuble."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

from . import nouveau, tri, vignettes
from .langue import autre, tr

COTES = {'avant': (1, -1), 'arriere': (1, 1), 'droite': (0, 1), 'gauche': (0, -1), 'dessus': (2, 1), 'dessous': (2, -1)}


def _hexa(t):
    t = t.lstrip('#')
    return [int(t[i:i + 2], 16) / 255 for i in range(0, len(t), 2)] + [1.] * (len(t) == 6)


def _matiere(nom, d):
    """Une matière en image, sans lissage : ce que l'on voit est ce que Minecraft montrera."""
    if 'dessin' in d:
        l = d['dessin']
        if len({len(a) for a in l}) != 1:
            raise ValueError(tr("« {} » : toutes les lignes du dessin doivent avoir la même longueur", nom))
        coul = {k: _hexa(v) for k, v in d['couleurs'].items()}
        px, larg, haut = [v for a in reversed(l) for c in a for v in coul[c]], len(l[0]), len(l)
    else:
        c, g, alea = _hexa(d['couleur']), d.get('grain', 0), random.Random(nom)
        larg = haut = 16 if g else 1
        px = []
        for _ in range(larg * haut):
            k = 1 + alea.uniform(-g, g)
            px += [min(1, v * k) for v in c[:3]] + [c[3]]
    im = bpy.data.images.new(nom, larg, haut, alpha=True)
    im.pixels.foreach_set(px)
    im.update()
    im.pack()
    m = bpy.data.materials.new(nom)
    if bpy.app.version < (5, 0):
        m.use_nodes = True
    a = m.node_tree
    p = next(n for n in a.nodes if n.type == 'BSDF_PRINCIPLED')
    t = a.nodes.new('ShaderNodeTexImage')
    t.image, t.interpolation = im, 'Closest'
    a.links.new(t.outputs['Color'], p.inputs['Base Color'])
    a.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
    p.inputs['Roughness'].default_value = 1
    return m


def cube(nom, c, matieres, dessins):
    de, a = Vector(c['de']) / 16, Vector(c['a']) / 16
    m, d = (de + a) / 2, (a - de) / 2
    if min(d) < 0:
        raise ValueError(tr("« {} » : « de » doit être le petit coin, « a » le grand", nom))
    if c.get('arrondi') or c.get('forme'):
        return _lisse(nom, c, matieres, m, d)
    noms = list(dict.fromkeys([c['matiere'], *c.get('faces', {}).values()]))
    som, faces, uvs, mats = [], [], [], []
    for cote, (axe, sens) in COTES.items():
        k = c.get('faces', {}).get(cote, c['matiere'])
        # deux axes de la face, vus de l'extérieur : vers la droite, vers le haut
        dr = Vector([(0, sens, 0), (-sens, 0, 0), (1, 0, 0)][axe])
        ht = Vector((0, 0, 1)) if axe < 2 else Vector((0, sens, 0))
        n = Vector([sens if i == axe else 0 for i in range(3)])
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            q = Vector([(n[i] + dr[i] * u + ht[i] * v) * d[i] for i in range(3)])
            som.append(q)
            uvs.append(((u + 1) / 2, (v + 1) / 2) if k in dessins else ((q + m).dot(dr), (q + m).dot(ht)))
        faces.append(tuple(range(len(som) - 4, len(som))))
        mats.append(noms.index(k))
    me = bpy.data.meshes.new(nom)
    me.from_pydata(som, [], faces)
    couche = me.uv_layers.new(name='UVMap')
    couche.data.foreach_set('uv', [v for u in uvs for v in u])
    for k in noms:
        me.materials.append(matieres[k])
    me.polygons.foreach_set('material_index', mats)
    me.update()
    o = bpy.data.objects.new(nom, me)
    o.location, o.rotation_euler = m, Euler([math.radians(v) for v in c.get('tour', (0, 0, 0))])
    return o


def _lisse(nom, c, matieres, m, d):
    bm, forme = bmesh.new(), c.get('forme')
    if forme == 'boule':
        pas = c.get('pas', 8)
        bmesh.ops.create_uvsphere(bm, u_segments=pas * 2, v_segments=pas, radius=1)
    elif forme == 'cylindre':
        bmesh.ops.create_cone(bm, cap_ends=True, segments=c.get('pas', 16), radius1=1, radius2=1, depth=2)
    elif forme:
        raise ValueError(tr("« {} » : forme inconnue ({}) ; « boule » ou « cylindre »", nom, forme))
    else:
        bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts:
        v.co = [v.co[i] * d[i] for i in range(3)]
    if c.get('arrondi'):
        aretes = [e for e in bm.edges if e.calc_face_angle(0) > .8] if forme else bm.edges[:]
        bmesh.ops.bevel(bm, geom=aretes if forme else aretes + bm.verts[:], offset=min(c['arrondi'] / 16, *(k * .98 for k in d)), segments=c.get('pas', 3) if not forme else 2,
                        profile=.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(matieres[c['matiere']])
    me.uv_layers.new(name='UVMap')
    o = bpy.data.objects.new(nom, me)
    o.location, o.rotation_euler = m, Euler([math.radians(v) for v in c.get('tour', (0, 0, 0))])
    return o


def collection(nom):
    """La collection du meuble, ou None ; son titre change avec la langue de Blender."""
    return bpy.data.collections.get(tr("Meuble : ") + nom) or bpy.data.collections.get(autre("Meuble : ") + nom)


def enlever(nom):
    o = bpy.data.objects.get(nom)
    me = o and o.data
    if o:
        bpy.data.objects.remove(o)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)


def ranger_matieres(titre):
    """Efface les matières du meuble qui ne servent plus."""
    for l in (bpy.data.materials, bpy.data.images):
        for x in [x for x in l if x.name.startswith(titre + ' / ') and x.users == 0]:
            l.remove(x)


def vider(nom):
    """La collection du meuble, vide, prête à le refaire."""
    col = collection(nom)
    if col is None:
        col = bpy.data.collections.new(tr("Meuble : ") + nom)
        bpy.context.scene.collection.children.link(col)
    for n in [o.name for o in col.objects]:
        enlever(n)
    ranger_matieres(col.name)
    return col


def matiere(titre, nom, d):
    return _matiere(f'{titre} / {nom}', d)


def regler(obs, nom, categorie, reglages):
    """Choisit le meuble et règle sa carte."""
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.context.view_layer.update()
    e = obs[0].directworld_neuf
    if not categorie and not e.nom:                         # pas dite : devinée, comme celle des meubles du serveur
        categorie = tri.par_nom({'id': '', 'nom': nom})
        categorie = None if categorie == tri.A_TRIER else categorie
    e.nom = nom
    if categorie:
        e.categorie = f'C{nouveau.CATEGORIES.index(tri.cle(categorie))}'
    for k, v in reglages.items():
        setattr(e, k, v)


def fabriquer(nom, matieres, cubes, categorie=None, lieu=(0, 0, 0), **reglages):
    """Construit le meuble, le choisit et règle sa carte. reglages : pose, solide, clic, rangees, commande (voir panneau.Nouveau)."""
    col = vider(nom)
    ms = {k: matiere(col.name, k, d) for k, d in matieres.items()}
    dessins = {k for k, d in matieres.items() if 'dessin' in d}
    obs = [cube(c.get('nom') or f'{nom} {i + 1}', c, ms, dessins) for i, c in enumerate(cubes)]
    for o in obs:
        o.location += Vector(lieu)
        col.objects.link(o)
    regler(obs, nom, categorie, reglages)
    return obs


def regarder(chemin, obs=None, version=None, cote=420):
    """Une image PNG du meuble vu de quatre côtés (avant droit, arrière droit, arrière gauche, avant gauche) et ce que dit le contrôle.

    obs : ce que rend « fabriquer », sinon les objets choisis. À refaire après chaque correction : c'est ainsi que Minecraft le montrera."""
    obs = obs or list(bpy.context.selected_objects)
    bpy.context.view_layer.update()
    e = nouveau.chef(obs, bpy.context).directworld_neuf
    m = nouveau.Mesure(bpy.context, obs, e.avant)
    taille = e.taille() if 'taille' in e else nouveau.taille_auto(m)
    avis = nouveau.verifier(m, e.nom, taille, version)
    if any(g == 'non' for _, g in avis):
        return avis
    _, mod = nouveau.construire(bpy.context, obs, e, taille, version)
    f = mod.faces()
    pts = np.array([a[0] for a in f])
    vues = []
    for q in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]
        vues.append(vignettes.dessiner(pts @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T, f, mod.tableau, cote)[::-1])
    im = np.vstack([np.hstack(vues[:2]), np.hstack(vues[2:])])
    a = im[..., 3:]
    with open(chemin, 'wb') as w:
        w.write(tri.png(im[..., :3] * a + np.array([.16, .17, .19], dtype=np.float32) * (1 - a)))
    noms = [o.name for o in obs]
    if len(m.cubes) == len(noms):
        avis += [(tr("« {} » et « {} », axe {}", noms[i], noms[j], a), 'clignote') for i, j, a in nouveau.clignotent(m.cubes)]
    return avis
