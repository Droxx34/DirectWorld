"""La zone et les meubles dans la scène de Blender. L'objet d'un meuble est au centre de sa case, tourné comme en jeu."""
import io
import json
import math
import os
import zipfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import regles
from .dessin import Dessin, boite, cle
from .langue import autre, tr
from .modeles import Ressources, separer
from .vignettes import dessiner

NOMS = "DirectWorld : la zone", "DirectWorld : déjà en place", "DirectWorld : à poser"
RACINE, MURS, FIXES, NOUVEAUX = 'DirectWorld', *map(tr, NOMS)
AUTRES = {tr(n): autre(n) for n in NOMS}                     # leur nom si la zone a été ouverte quand Blender était dans l'autre langue
JEU = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # (x, y, z) du jeu → (x, -z, y)
RETOUR = JEU.inverted()
PIXEL = 1 / 16


class Etat:
    """Ce qui n'est pas gardé dans le fichier .blend ; relu au besoin."""
    zone = None
    chemin = ''
    dessin = None
    sources = None
    vignettes = {}
    arrives = {}                                               # fichiers de « catalogue » déjà vus
    rouverte = False                                           # fichier .blend rouvert : demander au serveur ce qui est arrivé entre-temps
    relue = False                                              # zone ou modèles relus : les meubles arrivés sont à remettre


def ressources(jeu, pack):
    """Relit les modèles si le jeu ou le pack ont changé ; vrai si c'est le cas."""
    l = tuple((f, os.path.getmtime(f), os.path.getsize(f)) for f in (jeu, pack) if f)
    if Etat.dessin is not None and Etat.sources == l:
        return False
    if Etat.dessin is not None:
        Etat.dessin.oublier()
    Etat.dessin, Etat.sources, Etat.vignettes = Dessin(Ressources([f[0] for f in l])), l, {}
    Etat.arrives, Etat.relue = {}, True
    return True


# ───────────────────────────── repères

def vers_jeu(v):
    return v[0], v[2], -v[1]


def vers_blender(v):
    return Vector((v[0], -v[2], v[1]))


def yaw_de(ob):
    return -math.degrees(ob.rotation_euler[2]) % 360


# ───────────────────────────── modèles

INCONNU = [f[:2] + ('',) + f[3:] for f in boite('', (2, 2, 2), (14, 14, 14))]


def faces_placees(vue):
    """Les faces d'un aperçu (Meubles.Vue), dans le repère du jeu ; une boîte grise si on ne sait pas le dessiner."""
    faces = []
    for v in [vue, *(vue.get('plus') or ())] if vue else ():
        ns, c = separer(v['modele'])
        m = np.array(v['matrice'], dtype=np.float64).reshape(4, 4).T
        faces += [((np.array(f[0]) @ m[:3, :3].T + m[:3, 3]).tolist(),) + tuple(f[1:]) for f in Etat.dessin.res.faces_objet(c, ns, v['contexte'])]
    return faces or [([[v - .5 for v in p] for p in f[0]],) + tuple(f[1:]) for f in INCONNU]


def cle_vue(meuble, face, sol):
    k = regles.surface(face)
    vues = meuble.get('vues') or {}
    return 'mur_bas' if k == 'mur' and sol and 'mur_bas' in vues else k if k in vues else next(iter(vues), k)


def maillage_meuble(meuble, face, sol):
    k = cle_vue(meuble, face, sol)
    nom = cle(f"dw:meuble:{meuble['id']}/{k}")
    return bpy.data.meshes.get(nom) or Etat.dessin.maillage(nom, faces_placees((meuble.get('vues') or {}).get(k)))


def vignette(id_):
    """Pixels de la petite image d'un meuble du catalogue."""
    if id_ not in Etat.vignettes:
        faces = faces_placees(next(iter((Etat.zone.catalogue[id_].get('vues') or {}).values()), None))
        Etat.vignettes[id_] = dessiner(np.array([f[0] for f in faces]), faces, Etat.dessin.tableau)
    return Etat.vignettes[id_]


# ───────────────────────────── collections

def trouver(nom):
    c = bpy.data.collections.get(nom) or bpy.data.collections.get(AUTRES.get(nom, nom))
    if c and c.name != nom:
        c.name = nom
    return c


def collection(nom, parent=None):
    c = trouver(nom)
    if c is None:
        c = bpy.data.collections.new(nom)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def meubles():
    """Les meubles à poser, aussi ceux que l'on a rangés dans une autre collection."""
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.directworld.id]


def vider():
    for nom in (MURS, FIXES, NOUVEAUX):
        c = trouver(nom)
        for o in list(c.objects) if c else ():
            if nom != NOUVEAUX or o.directworld.id:
                bpy.data.objects.remove(o)
    for o in meubles():
        bpy.data.objects.remove(o)
    for l in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for d in list(l):
            if d.name.startswith(('dw:', 'ancien dw:')) and d.users == 0:
                l.remove(d)


def ouvrir_zone(chemin):
    z = regles.Zone(chemin)
    vider()
    racine = collection(RACINE)
    murs, fixes = collection(MURS, racine), collection(FIXES, racine)
    collection(NOUVEAUX, racine)
    murs.hide_select = fixes.hide_select = True
    for y, (corps, dessus) in enumerate(Etat.dessin.zone(z)):
        for me, genre in ((corps, 'corps'), (dessus, 'dessus')):
            if len(me.polygons):
                o = bpy.data.objects.new(f'{genre} {y}', me)
                o['dw_couche'], o['dw_dessus'] = y, genre == 'dessus'
                murs.objects.link(o)
            else:
                bpy.data.meshes.remove(me)
    for m in z.fixes:
        # la matrice reste sur l'objet : les mêmes meubles partagent un maillage
        v = m.get('vue')
        nom = cle(f"dw:fixe:{v['modele']}/{v['contexte']}") if v else 'dw:fixe'
        neutre = dict(v, matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]) if v else None
        if v and v.get('plus'):     # plusieurs objets : comptés depuis le premier
            retour = np.linalg.inv(np.array(v['matrice'], dtype=np.float64).reshape(4, 4).T)
            neutre['plus'] = [dict(p, matrice=(retour @ np.array(p['matrice'], dtype=np.float64).reshape(4, 4).T).T.round(4).ravel().tolist()) for p in v['plus']]
            nom = cle(f"dw:fixe:{json.dumps(neutre['plus'], sort_keys=True)}/{v['modele']}/{v['contexte']}")
        o = bpy.data.objects.new(m['id'], bpy.data.meshes.get(nom) or Etat.dessin.maillage(nom, faces_placees(neutre)))
        monde = Matrix.Translation(m['position'])
        if v:
            monde = monde @ Matrix([v['matrice'][i::4] for i in range(4)])
        o.matrix_world = JEU @ monde @ RETOUR
        o['dw_couche'] = m['case'][1]
        fixes.objects.link(o)
    Etat.zone, Etat.chemin, Etat.arrives, Etat.relue = z, chemin, {}, True
    return z


def zone(scene):
    """La zone ouverte ; relue après la réouverture d'un fichier .blend."""
    f = scene.directworld.fichier
    if not f:
        return None
    if Etat.zone is None or Etat.chemin != f:
        try:
            Etat.zone, Etat.chemin, Etat.arrives, Etat.relue = regles.Zone(f), f, {}, True
            Etat.rouverte = True
        except (OSError, ValueError, KeyError):
            return None
    return Etat.zone


def arrivee(chemin):
    """(Quand, fiche, octets) d'un meuble arrivé au catalogue du serveur (Nouveau.arrivee) ; None s'il est absent ou illisible."""
    try:
        with open(chemin, 'rb') as f:
            b = f.read()
        with zipfile.ZipFile(io.BytesIO(b)) as p:
            d = json.loads(p.read('arrivee.json'))
        m = d['fiche']
        m['categorie'] = d.get('categorie')
        return (d['quand'], m, b) if d['format'] == 1 and m['id'] + '.zip' == os.path.basename(chemin) and m['surfaces'] and m['nom'] else None
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile):
        return None


def arrivages(z, dossier):
    """Met dans le catalogue de la zone ouverte les meubles ajoutés au serveur depuis son export ; rend leurs fiches."""
    Etat.relue, out = False, []
    for n in sorted(os.listdir(dossier)) if os.path.isdir(dossier) else ():
        if not n.endswith('.zip'):
            continue
        s = os.stat(os.path.join(dossier, n))
        if Etat.arrives.get(n) == (s.st_mtime_ns, s.st_size):
            continue
        a = arrivee(os.path.join(dossier, n))
        Etat.arrives[n] = s.st_mtime_ns, s.st_size
        if a and a[0] <= z.quand and a[1]['id'] in z.catalogue:
            z.catalogue[a[1]['id']]['categorie'] = a[1].get('categorie')
        if a and a[0] > z.quand:
            z.catalogue[a[1]['id']] = a[1]
            if Etat.dessin:
                Etat.dessin.res.ajouter(a[2])
                refaire(a[1]['id'], z)
            out.append(a[1])
    return out


def refaire(id_, z):
    """L'aspect d'un meuble a changé : ceux déjà placés le prennent, sans bouger."""
    Etat.vignettes.pop(id_, None)
    vieux = []
    for l, noms in ((bpy.data.meshes, [f'dw:meuble:{id_}/{k}' for k in ('sol', 'mur', 'mur_bas', 'plafond')]),
                    (bpy.data.materials, [f'dw:matiere:directworld:item/{id_}']), (bpy.data.images, [f'dw:directworld:item/{id_}'])):
        for n in noms:
            d = l.get(cle(n))
            if d:
                d.name = 'ancien ' + d.name
                vieux.append((l, d))
    Etat.dessin.pixels.pop(f'directworld:item/{id_}', None)
    Etat.dessin.pixels.pop(f'directworld:item/icone/{id_}', None)
    for o in meubles():
        if o.directworld.id == id_:
            ranger(o, z)
    for l, d in vieux:
        if d.users == 0:
            l.remove(d)


def couper(scene):
    h = scene.directworld.coupe
    for nom in (MURS, FIXES):
        c = trouver(nom)
        for o in c.objects if c else ():
            y = o.get('dw_couche', 0)
            o.hide_viewport = y != h - 1 if o.get('dw_dessus') else y >= h
    z = zone(scene)
    for o in meubles():
        o.hide_viewport = bool(z) and place(o, z)['y'] >= h


# ───────────────────────────── meubles à poser

def pas(yaw):
    return regles.arrondi(yaw / 45) % 8 * 45.


def place(ob, z):
    """La place d'un meuble telle que le serveur la lira."""
    m = ob.directworld
    v = vers_jeu(ob.location)
    c = [math.floor(a + 1e-4) for a in v]
    p = dict(id=m.id, x=c[0], y=c[1], z=c[2], yaw=round(yaw_de(ob), 3) % 360, face=m.face, dx=0., dy=0., dz=0.)
    if m.libre:
        p.update({k: a - b - .5 for k, a, b in zip(('dx', 'dy', 'dz'), v, c)})
    return p


def ranger(ob, z):
    """Remet un meuble sur la grille (blocs et huitièmes de tour, ou pixels), debout et à sa taille. Vrai s'il a bougé."""
    m, cat = ob.directworld, z.catalogue.get(ob.directworld.id)
    if cat is None:
        return False
    if m.libre and not cat['libre']:
        m.libre = False
    v = vers_jeu(ob.location)
    fixe = regles.FACES[m.face][1]
    if fixe is not None:
        yaw = fixe                                         # contre un mur, le meuble regarde toujours devant lui
    else:
        yaw = round(yaw_de(ob), 2) if m.libre else pas(yaw_de(ob))
    l = [round(a / PIXEL) * PIXEL if m.libre else math.floor(a + 1e-4) + .5 for a in v]
    bouge, l = False, vers_blender(l)
    if (ob.location - l).length > 1e-5:
        ob.location, bouge = l, True
    r = (0., 0., -math.radians(yaw))
    if any(abs(math.remainder(a - b, math.tau)) > 1e-5 for a, b in zip(ob.rotation_euler, r)):
        ob.rotation_euler, bouge = r, True
    if any(abs(s - 1) > 1e-6 for s in ob.scale):
        ob.scale, bouge = (1, 1, 1), True
    if Etat.dessin:
        p = place(ob, z)
        me = maillage_meuble(cat, m.face, z.solide((p['x'], p['y'] - 1, p['z'])))
        if ob.data != me:
            ob.data, bouge = me, True
    return bouge


def premiere_face(cat):
    s = cat['surfaces']
    return 'up' if s['sol'] else 'south' if s['mur'] else 'down'


def creer(id_, z, lieu, yaw=0., face=None, libre=False):
    """Un nouveau meuble ; lieu : centre de l'objet, dans le repère du jeu."""
    cat = z.catalogue[id_]
    face = face or premiere_face(cat)
    ob = bpy.data.objects.new(cat['nom'], maillage_meuble(cat, face, False))
    m = ob.directworld
    m.id, m.face, m.libre = id_, face, libre and cat['libre']
    ob.location, ob.rotation_euler = vers_blender(lieu), (0, 0, -math.radians(yaw))
    collection(NOUVEAUX, collection(RACINE)).objects.link(ob)
    ranger(ob, z)
    return ob


def reprendre(z, places):
    """Remet dans la scène les meubles d'un plan déjà envoyé ; rend les identifiants inconnus."""
    inconnus = []
    for p in places:
        if p['id'] not in z.catalogue:
            inconnus.append(p['id'])
            continue
        libre = regles.decale(p) or regles.FACES[p['face']][1] is None and abs(p['yaw'] - pas(p['yaw'])) > .01
        creer(p['id'], z, (p['x'] + .5 + p['dx'], p['y'] + .5 + p['dy'], p['z'] + .5 + p['dz']), p['yaw'], p['face'], libre)
    return inconnus


def viser(ob, z, touche, normale):
    """Place le meuble tenu contre la face visée (repère de Blender)."""
    m, s = ob.directworld, z.catalogue[ob.directworld.id]['surfaces']
    h, n = vers_jeu(touche), vers_jeu(normale)
    axe = max(range(3), key=lambda i: abs(n[i]))
    n = tuple((1 if n[i] > 0 else -1) if i == axe else 0 for i in range(3))
    c = tuple(math.floor(h[i] + n[i] * .01) for i in range(3))
    face = next(f for f, (v, _) in regles.FACES.items() if v == n)
    if not s[regles.surface(face)]:                        # un meuble de sol visé sur un mur : debout dans cette case
        face = 'up' if s['sol'] else 'down' if s['plafond'] else m.face
    m.face = face
    l = [a + .5 for a in c]
    if m.libre:
        for i in range(3):
            if i != axe:
                l[i] = h[i]
    ob.location = vers_blender(l)
    ranger(ob, z)


def problemes(z):
    """[(objet, place, pourquoi ou None)] de tous les meubles à poser, dans l'ordre où le serveur les pose (de bas en haut)."""
    l = sorted(((o, place(o, z)) for o in meubles()), key=lambda a: a[1]['y'])
    prises, out = regles.Prises(), []
    for o, p in l:
        cat = z.catalogue.get(p['id'])
        non = tr("Ce meuble n'est plus au catalogue") if cat is None else regles.verifier(p, cat, z, prises)
        if non is None:
            prises.ajouter(p, cat)
        out.append((o, p, non))
    return out
