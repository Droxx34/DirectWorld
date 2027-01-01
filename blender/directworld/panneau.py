"""Le panneau « DirectWorld », les boutons et le placement à la souris."""
import json
import math
import os
import re
import threading
import time

import bpy
import bpy.utils.previews
import gpu
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader
from mathutils import Euler, Vector

from . import atelier, direct, jeux, langue, nouveau, regles, scene, sources, tri
from .langue import tr

PAR_PAGE = 8
PAQUET = __package__
IMAGES = None                 # petites images, données à l'interface
VISIBLES = []                 # meubles dont l'image est demandée
TRAVAIL = {'fil': None}       # une seule opération avec le serveur à la fois
SALE = {'oui': True, 'relire': True}
REFUS = {'identite': None, 'plugins': None, 'nom': ''}                 # le serveur pour lequel « Relier » a refusé : il propose alors de l'accepter
CLASSEURS = {}                # {fichier: tri.Rangement}, un par serveur
ATTENDUS = {}                 # meubles envoyés, pas encore au catalogue de leur serveur : {(id, serveur): {avant, debut, tour}}
ARRIVEE = {'fil': None, 'cle': ('', '')}             # celui que l'on cherche en ce moment
DEMANDE = {'ids': [], 'texte': '', 'vu': 0., 'de': ''}                # ce que Claude est en train de ranger, et pour quel serveur
ANNONCE = {'texte': '', 'vu': 0.}
PREMIER = 'directworld'       # le premier serveur garde l'accès rclone et le dossier de travail d'avant la 0.11.0


# ───────────────────────────── réglages

class Acces(bpy.types.PropertyGroup):
    """Un serveur de la liste. « cle » ne change jamais : c'est le nom de son accès rclone, de son dossier, et le lien des zones ouvertes."""
    cle: StringProperty()
    nom: StringProperty(name=tr("Nom"))
    distant: StringProperty(name=tr("Dossier « plugins » du serveur"), description=tr("Un dossier de ce PC (serveur local, lecteur réseau), "
                            "ou « nom:chemin/plugins » d'un accès rclone déjà réglé"))
    empreinte: StringProperty()                               # SHA256 de la clé du serveur, comme l'écrivent les hébergeurs
    plugin: StringProperty()                                  # Oraxen, CraftEngine… : vu dans la dernière zone ouverte
    jeu: StringProperty(name=tr("Jeu Minecraft"), subtype='FILE_PATH', description=tr("Le fichier .jar de la version du serveur ; vide : trouvé tout seul"))
    pack: StringProperty(name=tr("Pack de textures"), subtype='FILE_PATH', description=tr("Le pack du serveur (.zip) ; vide : pris sur le serveur"))


class Reglages(bpy.types.AddonPreferences):
    bl_idname = PAQUET
    langue: EnumProperty(name="Langue / Language", description=tr("La langue du panneau ; change au prochain démarrage de Blender"),
                         items=[('auto', "Auto", ''), ('fr', "Français", ''), ('en', "English", '')],
                         get=lambda s: langue.CHOIX.index(langue.choix()), set=lambda s, v: langue.choisir(langue.CHOIX[v]))
    serveurs: CollectionProperty(type=Acces)
    choisi: StringProperty()                                  # la « cle » du serveur choisi
    direct: BoolProperty()                                    # le choix reste d'un démarrage à l'autre ; éteint la première fois
    confirmer: BoolProperty(name=tr("Demander avant chaque envoi"), description=tr("Quand Claude veut envoyer un meuble, Blender te le demande d'abord"),
                            update=lambda s, c: garder_reglages())
    rclone: StringProperty(name="rclone", default='rclone', description=tr("Le programme rclone, si le serveur est à distance"))
    local: StringProperty(name=tr("Dossier de travail"), default=os.path.join(os.path.expanduser('~'), 'DirectWorld'), subtype='DIR_PATH')
    # Un seul serveur avant la 0.11.0, et des scripts écrivent encore ici : repris aussitôt par le serveur choisi
    distant: StringProperty(options={'HIDDEN'}, update=lambda s, c: reprendre())
    empreinte: StringProperty(options={'HIDDEN'})
    jeu: StringProperty(options={'HIDDEN'}, update=lambda s, c: reprendre())
    pack: StringProperty(options={'HIDDEN'}, update=lambda s, c: reprendre())

    def draw(self, context):
        l, a = self.layout, acces()
        l.prop(self, 'langue')
        for n in ('rclone', 'local'):
            l.prop(self, n)
        b = l.box()
        r = b.row(align=True)
        r.menu('DIRECTWORLD_MT_serveurs', text=a.nom if a else tr("Aucun serveur"), icon='NETWORK_DRIVE')
        r.operator('directworld.relier', text="", icon='ADD').cle = ''
        if a:
            b.prop(a, 'distant')
            if a.empreinte:
                b.label(text=tr("Identité du serveur : {}", a.empreinte), icon='LOCKED')
            b.label(text=tr("Vide : trouvé tout seul"))
            for n in ('jeu', 'pack'):
                b.prop(a, n)


def reglages():
    return bpy.context.preferences.addons[PAQUET].preferences


# ───────────────────────────── les serveurs

def acces(cle=None):
    """Le serveur de cette clé, sinon le serveur choisi ; None s'il n'est pas dans la liste."""
    r = reglages()
    return next((a for a in r.serveurs if a.cle == (cle or r.choisi)), None)


def nom_de(cle):
    a = acces(cle) if cle else None
    return a.nom if a else ''


def cle_zone(s=None):
    """Le serveur de la zone ouverte, '' sans zone. Un fichier .blend d'avant la 0.11.0 ne le dit pas : il n'y avait que le premier."""
    e = (s or bpy.context.scene).directworld
    return (e.serveur or PREMIER) if e.fichier else ''


def cle_ici():
    """Ce que montre le panneau : le serveur de la zone ouverte, sinon le serveur choisi."""
    return cle_zone() or reglages().choisi


def zone_du_choisi():
    """La zone ouverte, si elle vient du serveur choisi : elle seule dit sa version de Minecraft."""
    return scene.zone(bpy.context.scene) if cle_zone() == reglages().choisi else None


def reprendre():
    """Les réglages d'avant la 0.11.0 deviennent ceux du serveur choisi, ou du premier de la liste."""
    r = reglages()
    if r.distant:
        a = acces() or ajouter_acces(nouvelle_cle(''), tr("Mon serveur"))
        a.distant, r.distant = r.distant, ''
    if acces():
        for n in ('empreinte', 'jeu', 'pack'):
            if getattr(r, n):
                setattr(acces(), n, getattr(r, n))
                setattr(r, n, '')


def ajouter_acces(cle, nom):
    r = reglages()
    a = r.serveurs.add()
    a.cle, a.nom, r.choisi = cle, nom, cle
    return a


def nouvelle_cle(nom):
    """Lisible par rclone et sur le disque. Jamais de « _ » : « directworld_essai » est le nom provisoire de sources.relier."""
    r = reglages()
    if not r.serveurs:
        return PREMIER
    base = cle = f"{PREMIER}-{nouveau.identifiant(nom).replace('_', '-') or 'serveur'}"
    n = 2
    while any(a.cle == cle for a in r.serveurs):
        cle, n = f'{base}-{n}', n + 1
    return cle


def nom_libre(nom, sauf=''):
    """Le nom nettoyé ; une erreur s'il est vide ou déjà pris : il sert à ne pas se tromper d'endroit."""
    nom = ' '.join(nom.split())
    if not nom:
        raise ValueError(tr("Donne un nom à ce serveur"))
    if any(a.nom.casefold() == nom.casefold() and a.cle != sauf for a in reglages().serveurs):
        raise ValueError(tr("Tu as déjà un serveur « {} »", nom))
    return nom


def commun(*bouts):
    """Dans le dossier de travail, pour tous les serveurs."""
    return os.path.join(bpy.path.abspath(reglages().local), *bouts)


def ici(*bouts, de=None):
    """Dans le dossier de travail de ce serveur ; sans « de », celui que montre le panneau."""
    de = de or cle_ici() or PREMIER
    return commun(*(() if de == PREMIER else ('serveurs', de[len(PREMIER) + 1:])), *bouts)


def serveur(de=None):
    """Pour lui parler ; sans « de », le serveur choisi."""
    a = acces(de)
    de = de or reglages().choisi
    return sources.Serveur(reglages().rclone, bpy.path.abspath(a.distant) if a else '', ici(de=de))


def classeur(de=None):
    f = ici('categories.json', de=de)
    if f not in CLASSEURS:
        CLASSEURS[f] = tri.Rangement(f)
    return CLASSEURS[f]


def annoncer():
    """serveurs.json : Claude y lit les noms, les accès et les dossiers. Jamais de mot de passe."""
    r = reglages()
    t = json.dumps({'serveurs': [{'nom': a.nom, 'acces': a.distant, 'dossier': ici(de=a.cle), 'choisi': a.cle == r.choisi} for a in r.serveurs]}, ensure_ascii=False, indent=1)
    if t == ANNONCE['texte'] or not r.serveurs and not os.path.exists(commun('serveurs.json')):
        return
    ANNONCE['texte'] = t
    try:
        os.makedirs(commun(), exist_ok=True)
        with open(commun('serveurs.json'), 'w', encoding='utf-8') as w:
            w.write(t)
    except OSError:                                             # un simple confort pour Claude
        pass


def combien(n):
    return tr("{} meubles" if n > 1 else "{} meuble", n)


def garder_reglages():
    """Enregistre les préférences. Jamais si Blender est lancé avec --factory-startup : les réglages d'usine remplaceraient ceux de la personne."""
    if not bpy.app.factory_startup:
        bpy.ops.wm.save_userpref()


def dire(texte, souci=False):
    e = bpy.context.scene.directworld
    e.message, e.souci = texte, souci
    redessiner()


def redessiner():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


def en_fond(titre, travail, suite, rate=lambda non: None):
    """Lance « travail » sans bloquer Blender, puis « suite(résultat) » ; une erreur s'affiche dans le panneau, et va à « rate »."""
    if TRAVAIL['fil']:
        return
    r = {}

    def fil():
        try:
            r['ok'] = travail()
        except Exception as ex:          # montrée telle quelle : c'est un message de rclone ou du disque
            r['non'] = str(ex) or type(ex).__name__

    t = TRAVAIL['fil'] = threading.Thread(target=fil, daemon=True)
    dire(titre)

    def attendre():
        if t.is_alive():
            return .2
        TRAVAIL['fil'] = None
        try:
            if 'non' in r:
                raise ValueError(r['non'])
            suite(r['ok'])
        except (OSError, ValueError, KeyError) as ex:
            dire(str(ex), True)
            rate(str(ex))
        return None

    t.start()
    bpy.app.timers.register(attendre, first_interval=.1)


# ───────────────────────────── état de la scène

NOMS = []                     # zones connues


def trouver_zones(self, context, texte):
    return [n for n in NOMS if texte.lower() in n]


def choix(e, z):
    t, r = e.recherche.lower(), classeur()
    return [m for m in z.catalogue.values() if e.categorie in ('', r.categorie(m)) and (not t or t in m['nom'].lower() or t in m['id'])]


def a_trier(z):
    r = classeur()
    return [m for m in z.catalogue.values() if r.categorie(m) == tri.A_TRIER]


def lire_categorie(self):
    z = scene.zone(self.id_data)
    m = z.catalogue.get(self.choisi) if z else None
    return tri.CATEGORIES.index(classeur().categorie(m) if m else tri.A_TRIER)


def ecrire_categorie(self, v):
    z = scene.zone(self.id_data)
    if not z or self.choisi not in z.catalogue:
        return
    avant = [m['id'] for m in choix(self, z)]
    try:
        classeur().corriger(self.choisi, tri.CATEGORIES[v])
    except OSError as ex:
        dire(str(ex), True)
        return
    if self.categorie == tri.A_TRIER and v != tri.CATEGORIES.index(tri.A_TRIER) and self.choisi in avant:
        suite = avant[avant.index(self.choisi) + 1:] + avant[:avant.index(self.choisi)]
        if suite:
            self.choisi = suite[0]                              # tri à la main : au suivant


class Scene(bpy.types.PropertyGroup):
    nom: StringProperty(name=tr("Zone"), description=tr("Le nom donné à /directworld exporter"), search=trouver_zones, search_options={'SUGGESTION'})
    ouverte: StringProperty()
    fichier: StringProperty()
    serveur: StringProperty()                                   # la « cle » du serveur d'où vient la zone ouverte
    nom_serveur: StringProperty()                               # son nom, s'il n'est plus dans la liste
    coupe: IntProperty(name=tr("Couper à"), description=tr("Cache tout ce qui est au-dessus de cette hauteur"), default=1, min=1, soft_max=40,
                       update=lambda s, c: scene.couper(c.scene))
    recherche: StringProperty(name="", description=tr("Rechercher un meuble"), options={'TEXTEDIT_UPDATE'}, update=lambda s, c: setattr(s, 'page', 0))
    categorie: StringProperty()                                 # vide : tout
    rangement: EnumProperty(name=tr("Catégorie"), description=tr("Change la catégorie du meuble choisi ; ton choix gagne toujours"),
                            items=[(f'C{i}', tri.affiche(c), '') for i, c in enumerate(tri.CATEGORIES)], get=lire_categorie, set=ecrire_categorie)
    page: IntProperty()
    choisi: StringProperty()
    pixels: BoolProperty(name=tr("Au pixel près"), description=tr("Les nouveaux meubles se placent au pixel, à n'importe quel angle"))
    message: StringProperty()
    souci: BoolProperty()


def tourne(self, context):
    SALE['oui'] = True


class Meuble(bpy.types.PropertyGroup):
    id: StringProperty()
    face: StringProperty(default='up')
    libre: BoolProperty(name=tr("Au pixel près"), description=tr("Décalage au pixel et angle libre, comme on le voit ici"), update=tourne)


# ───────────────────────────── meuble créé dans Blender

NEUF = {'cle': None, 'mesure': None, 'sale': True, 'image': False, 'trace': None, 'souci': '', 'densite': 16, 'matieres': [], 'unies': [],
        'vue': 0.}                                              # la dernière mesure de la sélection ; vue : quand la carte a été dessinée


def remesurer(self=None, context=None):
    NEUF['sale'] = True


def lire_taille(i):
    def f(self):
        m = NEUF['mesure']
        return self['taille'][i] if 'taille' in self else nouveau.taille_auto(m)[i] if m and m.lo is not None else 1
    return f


def ecrire_taille(i):
    def f(self, v):
        t = self.taille()
        t[i] = v
        self['taille'] = t
        remesurer()
    return f


class Nouveau(bpy.types.PropertyGroup):
    """Les réglages d'un meuble créé ici ; gardés sur l'un de ses objets."""
    nom: StringProperty(name=tr("Nom en jeu"), description=tr("Le nom affiché en jeu ; il donne aussi celui des commandes"), maxlen=40)
    categorie: EnumProperty(name=tr("Catégorie"), items=[(f'C{i}', tri.affiche(c), '') for i, c in enumerate(nouveau.CATEGORIES)])
    pose: EnumProperty(name=tr("Se pose"), update=remesurer, items=(
        ('sol', tr("Au sol"), ''), ('mur', tr("Au mur"), tr("Le dos du meuble touche le mur")), ('plafond', tr("Au plafond"), tr("Le haut du meuble touche le plafond"))))
    larg: IntProperty(name=tr("Larg."), description=tr("largeur").capitalize(), min=1, max=nouveau.MAX_BLOCS, get=lire_taille(0), set=ecrire_taille(0))
    prof: IntProperty(name=tr("Prof."), description=tr("profondeur").capitalize(), min=1, max=nouveau.MAX_BLOCS, get=lire_taille(1), set=ecrire_taille(1))
    haut: IntProperty(name=tr("Haut."), description=tr("hauteur").capitalize(), min=1, max=nouveau.MAX_BLOCS, get=lire_taille(2), set=ecrire_taille(2))
    solide: BoolProperty(name=tr("On ne passe pas au travers"), default=True)
    avant: IntProperty(name=tr("Avant"), min=0, max=3, update=remesurer)
    clic: EnumProperty(name=tr("Au clic"), items=(
        ('rien', tr("Rien"), ''), ('asseoir', tr("S'asseoir"), tr("Une place par bloc de large")), ('coffre', tr("Ouvrir un coffre"), tr("Un coffre partagé par tous")),
        ('commande', tr("Lancer une commande"), tr("Le joueur qui clique la lance, avec ses droits à lui"))))
    rangees: IntProperty(name=tr("Lignes du coffre"), min=1, max=6, default=3)
    commande: StringProperty(name=tr("Commande"), description=tr("Par exemple « spawn » ; <player> : le nom du joueur"), maxlen=200)

    def taille(self):
        return [self.larg, self.prof, self.haut]


def version_serveur():
    z = zone_du_choisi()
    return z.minecraft if z else None


def suivre_neuf(context):
    """Mesure la sélection quand elle change, puis refait la petite image ; rien si la carte n'est pas à l'écran."""
    if time.monotonic() - NEUF['vue'] > 2 or context.mode != 'OBJECT' or Placer.actif:
        return
    l = nouveau.morceaux(context)
    c = nouveau.chef(l, context)
    cle = tuple(o.name for o in l)
    if cle != NEUF['cle'] or NEUF['sale']:
        NEUF.update(cle=cle, sale=False, mesure=nouveau.Mesure(context, l, c.directworld_neuf.avant) if l else None, image=bool(l))
        redessiner()
    elif NEUF['image']:
        m, e = NEUF['mesure'], c.directworld_neuf
        NEUF.update(image=False, souci='', matieres=[], unies=[])
        IMAGES.pop('*neuf', None)
        if nouveau.possible(m, version_serveur()):
            try:
                mod = nouveau.Modele(m, e.taille(), e.pose)
                NEUF.update(densite=mod.densite if mod.elements else 0, matieres=mod.matieres.soucis, unies=mod.unies)
                poser_image('*neuf', mod.vignette())
            except ValueError as ex:
                NEUF['souci'] = str(ex)
        redessiner()


def verifs(e, z):
    """Les lignes de vérification de la carte."""
    m = NEUF['mesure']
    l = nouveau.verifier(m, e.nom, e.taille(), z.minecraft if z else None)
    if NEUF['souci']:
        l.append((NEUF['souci'], 'non'))
    elif nouveau.possible(m, z.minecraft if z else None):
        if NEUF['densite']:
            l.append((tr("Images : {} pixels par bloc", NEUF['densite']), 'ok'))
        l += [(tr("Matière « {} » : couleur unie sur une forme lisse", n), 'attention') for n in NEUF['unies'][:3]]
        l += [(tr("Matière « {} » trop compliquée : sa couleur unie est gardée", n), 'attention') for n in NEUF['matieres'][:3]]
    if e.clic == 'commande' and not e.commande.strip():
        l.append((tr("Écris la commande à lancer"), 'non'))
    return l


def tracer():
    """Vue 3D : cadre orange des blocs occupés, flèche bleue de l'avant."""
    c, m = bpy.context, NEUF['mesure']
    if m is None or m.lo is None or time.monotonic() - NEUF['vue'] > 2:
        return
    l = nouveau.morceaux(c)
    if tuple(o.name for o in l) != NEUF['cle']:
        return
    e = nouveau.chef(l, c).directworld_neuf
    sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    gpu.state.depth_test_set('LESS_EQUAL')
    gpu.state.blend_set('ALPHA')
    for pts, coul, large in zip(nouveau.traits(m, e.taille(), e.pose), ((1, .55, .16, 1), (.4, .72, 1, 1)), (2., 4.)):
        b = batch_for_shader(sh, 'LINES', {'pos': pts})
        sh.bind()
        sh.uniform_float('viewportSize', gpu.state.viewport_get()[2:])
        sh.uniform_float('lineWidth', large * c.preferences.system.ui_scale)
        sh.uniform_float('color', coul)
        b.draw(sh)
    gpu.state.depth_test_set('NONE')
    gpu.state.blend_set('NONE')


# ───────────────────────────── remise sur la grille, petites images

@bpy.app.handlers.persistent
def change(s, dep):
    if not SALE['oui'] and any(isinstance(u.id, bpy.types.Object) and u.is_updated_transform for u in dep.updates):
        SALE['oui'] = True
    if not NEUF['sale'] and any(isinstance(u.id, (bpy.types.Object, bpy.types.Material, bpy.types.Image)) for u in dep.updates):
        NEUF['sale'] = True


@bpy.app.handlers.persistent
def revenu(*_):
    """« Annuler » et « Rétablir » de Blender : tout revérifier."""
    SALE['oui'] = NEUF['sale'] = True
    c = direct.C['c']
    if c and not c.vivant():
        direct.oublier()
        if not c.fini:
            dire(tr("« {} » : construction arrêtée par Ctrl + Z", c.nom), True)
        if reglages().direct:
            direct.repondre(commun('direct'), 'annule', nom=c.nom)


@bpy.app.handlers.persistent
def charge(*_):
    direct.oublier()
    scene.Etat.zone = None
    TRAVAIL['fil'] = None
    SALE['oui'] = SALE['relire'] = NEUF['sale'] = True
    if not bpy.app.timers.is_registered(battement):
        bpy.app.timers.register(battement, persistent=True)


AVANT = {}


def deplacement_en_cours():
    return any(o.bl_idname.startswith('TRANSFORM_OT') for w in bpy.context.window_manager.windows for o in getattr(w, 'modal_operators', ()))


def battement():
    """Dix fois par seconde au plus : range les meubles lâchés, dessine une petite image à la fois, attend la réponse de Claude."""
    s = bpy.context.scene
    if s is None or not hasattr(s, 'directworld'):
        return .5
    try:
        reprendre()
        if time.monotonic() - ANNONCE['vu'] > 2:
            ANNONCE['vu'] = time.monotonic()
            annoncer()
        z = scene.zone(s) if s.directworld.fichier else None
        if z and scene.Etat.dessin is None and SALE['relire']:
            SALE['relire'] = False                              # fichier .blend rouvert : relire les modèles, une fois
            jeu, pack = trouver_jeu(z.minecraft, cle_zone(s)), trouver_pack(z.pack, cle_zone(s))
            if jeu:
                scene.ressources(jeu, pack)
        if not deplacement_en_cours() and not Placer.actif and bpy.context.view_layer:
            if z and scene.Etat.relue:
                accueillir(z)
            suivre_arrivees(z)
        if SALE['oui'] and not Placer.actif and not deplacement_en_cours():
            l = scene.meubles() if z else []
            la = {o.name: tuple(o.location) + tuple(o.rotation_euler) for o in l}
            calme = la == AVANT.get('l')                        # rien n'a bougé depuis le dernier passage : la souris a lâché
            AVANT['l'] = la
            if calme or not z:
                SALE['oui'] = False
                for o in l:
                    scene.ranger(o, z)
                redessiner()
        if reglages().direct and bpy.context.view_layer:
            attente = suivre_direct(z)
            if attente:
                return attente
        if not deplacement_en_cours() and bpy.context.view_layer:
            suivre_neuf(bpy.context)
        if DEMANDE['ids'] and time.monotonic() - DEMANDE['vu'] > 1:
            DEMANDE['vu'] = time.monotonic()
            lire_reponse()
        for id_ in VISIBLES:
            if id_ not in IMAGES and scene.Etat.dessin and z and id_ in z.catalogue:
                montrer(id_)
                redessiner()
                return .01
    except ReferenceError:
        pass
    return .1


def accueillir(z):
    """Les meubles arrivés au serveur entrent dans le catalogue de la zone ouverte."""
    l = scene.arrivages(z, ici('catalogue', de=cle_zone()))
    for m in l:
        if m['id'] in IMAGES:
            del IMAGES[m['id']]
    if l:
        SALE['oui'] = True
        redessiner()
    return l


def suivre_arrivees(z):
    """Après un envoi : regarde, de moins en moins souvent, si la personne a cliqué « Le recevoir ». Sans rien bloquer."""
    t, (id_, de) = time.monotonic(), ARRIVEE['cle']
    if ARRIVEE['fil']:
        if ARRIVEE['fil'].is_alive():
            return
        ARRIVEE.update(fil=None, cle=('', ''))
        la = z if z and cle_zone() == de else None               # la zone ouverte vient de ce serveur-là
        if not id_:
            l = accueillir(la) if la else ()
            if l:
                dire(tr("Au catalogue : {}", ', '.join(m['nom'] for m in l[:5]) + ('…' if len(l) > 5 else '')))
            return
        a, v = scene.arrivee(ici('catalogue', id_ + '.zip', de=de)), ATTENDUS.get((id_, de))
        if a and v and a[0] != v['avant']:
            del ATTENDUS[id_, de]
            if la:
                accueillir(la)
            c = tri.affiche(classeur(de).categorie(a[1]))
            dire(tr("« {} » est au catalogue, dans « {} »", a[1]['nom'], c) if la
                 else tr("« {} » est au catalogue de « {} » : ouvre une de ses zones pour le placer", a[1]['nom'], nom_de(de)))
            if direct.C['dit'] == ('envoye', id_):
                direct.repondre(commun('direct'), 'au_catalogue', nom=a[1]['nom'], id=id_, categorie=c, zone=bool(la), serveur=nom_de(de))
        return
    if scene.Etat.rouverte and not TRAVAIL['fil']:
        scene.Etat.rouverte = False
        de = cle_zone()
        if acces(de) and not serveur(de).souci():
            chercher('', de, serveur(de).arrivages, ici('catalogue', de=de))
            return
    for (k, de), v in list(ATTENDUS.items()):
        if t - v['debut'] > 1800 or not acces(de):
            del ATTENDUS[k, de]                                # « Actualiser » ou « Ouvrir » le prendra
        elif t >= v['tour'] and not TRAVAIL['fil']:
            v['tour'] = t + min(60, max(4, (t - v['debut']) / 4))
            chercher(k, de, serveur(de).arrivage, k, ici('catalogue', de=de))
            return


def chercher(id_, de, travail, *a):
    def fil():
        try:
            travail(*a)
        except Exception:                                      # pas encore là, ou serveur injoignable un instant
            pass

    ARRIVEE.update(fil=threading.Thread(target=fil, daemon=True), cle=(id_, de))
    ARRIVEE['fil'].start()


def suivre_direct(z):
    """Le direct avec Claude : lit ce qui arrive, pose un élément à la fois. Rend le temps d'attente pendant une construction."""
    d, c = commun('direct'), direct.C['c']
    try:
        if time.monotonic() - direct.C['tour'] > 1:
            direct.C['tour'] = time.monotonic()
            direct.ecouter(d, True, minecraft=version_serveur(), serveur=not serveur().souci(), nom_serveur=nom_de(reglages().choisi),
                           serveurs=[a.nom for a in reglages().serveurs])
            envoi, pour = direct.a_envoyer(d)
            if envoi:
                non = autre_serveur(pour)
                if non:
                    dire(non, True)
                    direct.repondre(d, 'erreur', nom=envoi, raison=non)
                elif reglages().confirmer and c and c.fini and c.nom == envoi and c.vivant():
                    direct.C['demande'] = envoi
                    direct.repondre(d, 'attend', nom=envoi, serveur=nom_de(reglages().choisi))
                    redessiner()
                else:
                    envoyer_direct(envoi)
            for nom, texte in direct.arrives(d):
                try:
                    if texte is None:
                        raise ValueError(tr("fichier trop gros"))
                    m = direct.lire(texte)
                except (ValueError, TypeError, AttributeError, RecursionError) as ex:
                    direct.repondre(d, 'refuse', fichier=nom, raison=str(ex)[:300])
                    dire(tr("Meuble de Claude refusé : {}", str(ex)[:160]), True)
                    continue
                if c and not c.fini and c.nom != m['nom'].strip():
                    finir_direct(c, d)                          # un autre meuble arrive : on ne laisse pas celui-ci à moitié
                if c and c.nom == m['nom'].strip() and c.vivant():
                    c.changer(m)
                    c.fichier = nom
                else:
                    c = direct.C['c'] = direct.Chantier(m, nom)
                    if c.neuf:
                        direct.montrer(c)
                direct.C.update(pause=False, vite=False, demande='')           # une retouche : l'accord se redemande
                dire("")
        if c is None or c.fini or direct.C['pause'] or bpy.context.mode != 'OBJECT' or Placer.actif or deplacement_en_cours():
            return None
        if c.file:
            c.suivant()
            while direct.C['vite'] and c.file:
                c.suivant()
            redessiner()
        elif not c.attend or time.monotonic() - c.debut > 180:  # la suite n'arrive pas : on garde ce qui est là
            finir_direct(c, d)
        return c.rythme
    except (OSError, ValueError, RuntimeError) as ex:
        dire(str(ex), True)
        return None


def finir_direct(c, dossier):
    while c.file:
        c.suivant()
    obs = c.finir()
    direct.annulable(c.nom)
    image = os.path.join(dossier, 'retour.png')
    avis = atelier.regarder(image, obs, version_serveur())
    ok = all(g != 'non' for _, g in avis)
    direct.repondre(dossier, 'construit', nom=c.nom, id=nouveau.identifiant(c.nom), fichier=c.fichier, elements=len(obs), refaits=c.total,
                    controle=[t for t, g in avis if g != 'ok'], envoyable=ok, **({'image': image} if ok else {}))
    redessiner()


def autre_serveur(pour):
    """Pourquoi le meuble de Claude ne part pas : la personne a dit oui pour un serveur, et un autre est choisi."""
    la = nom_de(reglages().choisi)
    if pour is None:
        return tr("Claude n'a pas dit sur quel serveur l'envoyer : {}", ', '.join(a.nom for a in reglages().serveurs)) if len(reglages().serveurs) > 1 else ''
    return '' if pour.casefold() == la.casefold() else tr("Claude veut l'envoyer sur « {} », mais « {} » est choisi en haut du panneau", pour, la)


def envoyer_direct(nom):
    c, d, direct.C['demande'] = direct.C['c'], commun('direct'), ''
    non = tr("« {} » n'est pas le meuble construit en direct", nom) if not c or not c.fini or c.nom != nom or not c.vivant() \
        else tr("Un envoi est déjà en cours") if TRAVAIL['fil'] else ''
    if not non:
        try:
            envoyer_neuf(bpy.context, c.objets(), lambda m, la: direct.repondre(d, 'envoye', nom=nom, id=m['id'], serveur=la),
                         lambda t: direct.repondre(d, 'erreur', nom=nom, raison=t))
        except (ValueError, OSError) as ex:
            non = str(ex)
    if non:
        dire(non, True)
        direct.repondre(d, 'erreur', nom=nom, raison=non)


def montrer(id_):
    poser_image(id_, scene.vignette(id_))


def poser_image(id_, a):
    p = IMAGES.new(id_)
    p.image_size = (a.shape[1], a.shape[0])
    p.image_pixels_float = a.ravel()


def choisi_a_la_main(champ, de):
    a = acces(de)
    f = bpy.path.abspath(getattr(a, champ)) if a else ''
    return f if f and os.path.isfile(f) else None


def trouver_jeu(version, de=None):
    return choisi_a_la_main('jeu', de) or jeux.jar_du_jeu(version)


def trouver_pack(du_serveur, de=None):
    """Le pack choisi dans les préférences, sinon celui déjà pris sur le serveur, sinon None."""
    f = ici('pack', os.path.basename(du_serveur), de=de) if du_serveur else ''
    return choisi_a_la_main('pack', de) or (f if os.path.isfile(f) else None)


# ───────────────────────────── zone

class Actualiser(bpy.types.Operator):
    """Cherche les zones exportées sur le serveur"""
    bl_idname, bl_label = 'directworld.actualiser', tr("Actualiser")

    def execute(self, context):
        s, de = serveur(), reglages().choisi
        if s.souci():
            dire(s.souci(), True)
            return {'CANCELLED'}

        def fini(r):
            empreinte, l = r
            if acces(de):
                acces(de).empreinte = empreinte
            NOMS[:] = l
            e = bpy.context.scene.directworld
            if len(l) == 1 and not e.nom:
                e.nom = l[0]
            z = zone_du_choisi()
            neufs = accueillir(z) if z else ()
            if neufs:
                dire(tr("Au catalogue : {}", ', '.join(m['nom'] for m in neufs)))
                return
            dire((tr("1 zone trouvée : ") + l[0] if len(l) == 1 else tr("{} zones : choisis-en une dans la case", len(l)))
                 if l else tr("Aucune zone : en jeu, /directworld exporter <nom>"))

        la = ici('catalogue', de=de)

        def travail():
            try:
                e = s.empreinte()
                l = sorted(n[:-8] for n in s.liste('zones') if n.endswith('.json.gz'))
                s.arrivages(la)
                return e, l
            except sources.AutreServeur:
                REFUS['identite'] = de
                raise

        en_fond(tr("Lecture du serveur…"), travail, fini)
        return {'FINISHED'}


class Relier(bpy.types.Operator):
    """Donne à Blender l'accès aux fichiers d'un serveur : un dossier de ce PC, ou un hébergeur (SFTP ou FTP) avec rclone"""
    bl_idname, bl_label = 'directworld.relier', tr("Ajouter un serveur")
    bl_options = {'INTERNAL'}                                  # rien dans le journal de Blender : il y a un mot de passe
    cle: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})       # vide : un nouveau serveur
    nom: StringProperty(name=tr("Nom"), description=tr("Le nom que tu lui donnes ici ; il est écrit sur les boutons d'envoi"), options={'SKIP_SAVE'})
    lieu: EnumProperty(name=tr("Où il est"), items=[('LOIN', tr("À distance"), tr("Chez un hébergeur")), ('PC', tr("Sur ce PC"), tr("Un dossier de ce PC, ou un lecteur réseau"))])
    dossier: StringProperty(name=tr("Dossier"), description=tr("Le dossier du serveur, ou son dossier « plugins » : colle son chemin"))
    genre: EnumProperty(name=tr("Type"), items=[('SFTP', "SFTP", tr("Le plus courant")), ('FTP', "FTP", tr("Sans protection : le mot de passe passe en clair")), ('FTPS', "FTPS", tr("FTP protégé"))])
    hote: StringProperty(name=tr("Adresse"), description=tr("Telle que l'hébergeur l'écrit ; « adresse:port » marche aussi"))
    port: IntProperty(name=tr("Port"), default=22, min=1, max=65535)
    utilisateur: StringProperty(name=tr("Utilisateur"))
    mot_de_passe: StringProperty(name=tr("Mot de passe"), subtype='PASSWORD', options={'SKIP_SAVE'})
    remplacer: BoolProperty(name=tr("Le relier quand même"), options={'SKIP_SAVE'},
                            description=tr("Le chemin du dossier « plugins » sera à écrire à la main, dans les préférences du module"))
    nouvelle: BoolProperty(name=tr("Accepter la nouvelle identité du serveur"), options={'SKIP_SAVE'},
                           description=tr("Seulement si ton hébergeur a réinstallé ou déplacé ton serveur"))

    @classmethod
    def poll(cls, context):
        return not TRAVAIL['fil']

    def invoke(self, context, event):
        a = acces(self.cle) if self.cle else None
        if a:
            self.nom, self.lieu = a.nom, 'LOIN' if not a.distant or sources.a_distance(a.distant) else 'PC'
            self.dossier = a.distant if self.lieu == 'PC' else ''
        else:                                                   # après un échec, le nom déjà écrit revient
            self.nom = REFUS['nom'] or ('' if reglages().serveurs else tr("Mon serveur"))
        return context.window_manager.invoke_props_dialog(self, width=420, title=tr("Relier « {} » à nouveau", a.nom) if a else tr("Ajouter un serveur"))

    def draw(self, context):
        c = self.layout.column()
        c.use_property_split, c.use_property_decorate = True, False
        c.prop(self, 'nom')
        c.row().prop(self, 'lieu', expand=True)
        if self.lieu == 'PC':
            c.prop(self, 'dossier')
            return
        c.label(text=tr("Ces lignes sont chez ton hébergeur, page SFTP ou FTP"))
        c.row().prop(self, 'genre', expand=True)
        for n in ('hote', 'port', 'utilisateur', 'mot_de_passe'):
            c.prop(self, n)
        if self.cle and REFUS['identite'] == self.cle and self.genre == 'SFTP':
            c.prop(self, 'nouvelle')
        if REFUS['plugins'] == self.cle:
            c.prop(self, 'remplacer')

    def execute(self, context):
        mot, self.mot_de_passe = self.mot_de_passe, ''
        if self.cle and not acces(self.cle):
            return {'CANCELLED'}
        try:
            nom = nom_libre(self.nom or (nom_de(self.cle) if self.cle else '' if reglages().serveurs else tr("Mon serveur")), self.cle)
            dossier = sources.dossier_plugins(self.dossier) if self.lieu == 'PC' else ''
        except (ValueError, OSError) as ex:
            dire(str(ex), True)
            return {'CANCELLED'}
        demande, cle = self.cle, self.cle or nouvelle_cle(nom)

        def fini(d):
            a = acces(cle) if demande else ajouter_acces(cle, nom)
            if demande and not sources.a_distance(d[0]):
                serveur(cle).oublier(cle)                       # il est sur ce PC, maintenant : son ancien accès ne sert plus
            a.nom, a.distant, a.empreinte, REFUS['nom'] = nom, d[0], d[1], ''
            choisir_acces(cle)
            garder_reglages()
            if len(d) > 2:
                dire(d[2], True)
            else:
                bpy.ops.directworld.actualiser()

        if self.lieu == 'PC':
            fini((dossier, ''))
            return {'FINISHED'}
        r, a = reglages().rclone, (self.genre, self.hote, self.port, self.utilisateur, mot)
        nouvelle, garder = self.nouvelle and REFUS['identite'] == cle, not (self.remplacer and REFUS['plugins'] == demande)

        def travail():
            try:
                d = sources.relier(r, cle, *a, nouvelle, garder)
            except sources.AutreServeur:
                REFUS['identite'] = cle
                raise
            except sources.SansPlugins as ex:
                if garder:
                    REFUS['plugins'] = demande
                    raise
                d = cle + ':', '', str(ex)
            REFUS.update(identite=None, plugins=None)
            return d

        en_fond(tr("Connexion au serveur…"), travail, fini, lambda _: REFUS.update(nom='' if demande else nom))
        return {'FINISHED'}


def choisir_acces(cle):
    reglages().choisi = cle
    NOMS.clear()
    e = bpy.context.scene.directworld
    e.nom = e.ouverte if cle_zone() == cle else ''
    NEUF['sale'] = True                                         # la version de Minecraft n'est plus la même


class ChoisirServeur(bpy.types.Operator):
    """Travailler avec ce serveur. La zone ouverte reste liée au sien"""
    bl_idname, bl_label, bl_options = 'directworld.choisir_serveur', tr("Serveur"), {'INTERNAL'}
    cle: StringProperty()

    @classmethod
    def poll(cls, context):
        return not TRAVAIL['fil']

    def execute(self, context):
        if not acces(self.cle):
            return {'CANCELLED'}
        choisir_acces(self.cle)
        garder_reglages()
        bpy.ops.directworld.actualiser()
        return {'FINISHED'}


class RenommerServeur(bpy.types.Operator):
    """Change le nom du serveur choisi, seulement ici"""
    bl_idname, bl_label, bl_options = 'directworld.renommer_serveur', tr("Renommer"), {'INTERNAL'}
    nom: StringProperty(name=tr("Nom"))

    @classmethod
    def poll(cls, context):
        return acces() is not None

    def invoke(self, context, event):
        self.nom = acces().nom
        return context.window_manager.invoke_props_dialog(self, width=300)

    def execute(self, context):
        try:
            acces().nom = nom_libre(self.nom, acces().cle)
        except ValueError as ex:
            dire(str(ex), True)
            return {'CANCELLED'}
        garder_reglages()
        redessiner()
        return {'FINISHED'}


class RetirerServeur(bpy.types.Operator):
    """Enlève le serveur choisi de la liste, et son accès de ce PC. Rien ne change sur le serveur"""
    bl_idname, bl_label, bl_options = 'directworld.retirer_serveur', tr("Retirer de la liste"), {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return acces() is not None and not TRAVAIL['fil']

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event, title=tr("Retirer « {} » de la liste ?", acces().nom),
                                                     message=tr("Son accès est effacé de ce PC. Rien n'est supprimé sur le serveur."))

    def execute(self, context):
        r, a = reglages(), acces()
        cle, nom, s = a.cle, a.nom, serveur()
        try:
            s.oublier(cle)
        except OSError as ex:
            dire(str(ex), True)
            return {'CANCELLED'}
        r.serveurs.remove(next(i for i, b in enumerate(r.serveurs) if b.cle == cle))
        choisir_acces(r.serveurs[0].cle if r.serveurs else '')
        garder_reglages()
        dire(tr("« {} » n'est plus dans ta liste", nom))
        return {'FINISHED'}


class Ouvrir(bpy.types.Operator):
    """Prend la zone sur le serveur et la montre"""
    bl_idname, bl_label = 'directworld.ouvrir', tr("Ouvrir")

    @classmethod
    def poll(cls, context):
        return bool(context.scene.directworld.nom) and not TRAVAIL['fil']

    def invoke(self, context, event):
        if scene.meubles():
            return context.window_manager.invoke_confirm(self, event, title=tr("Ouvrir la zone ?"),
                                                         message=tr("Ce qui n'est pas encore envoyé au serveur sera perdu."))
        return self.execute(context)

    def execute(self, context):
        s, de, nom = serveur(), reglages().choisi, context.scene.directworld.nom.strip().lower()
        if s.souci() or not re.fullmatch(r'[\w-]+', nom):
            dire(s.souci() or tr("Nom de zone incorrect"), True)
            return {'CANCELLED'}
        a_nous = acces().pack

        def travail():
            if nom + '.json.gz' not in s.liste('zones'):
                raise ValueError(tr("« {} » n'est pas sur le serveur : en jeu, /directworld exporter {}", nom, nom))
            zone, plan = ici_('zones', nom + '.json.gz'), ici_('plans', nom + '.json')
            s.prendre(f'DirectWorld/zones/{nom}.json.gz', zone)
            if nom + '.json' in s.liste('plans'):
                s.prendre(f'DirectWorld/plans/{nom}.json', plan)
            else:
                plan = None
            s.arrivages(ici_('catalogue'))
            pack, souci = regles.lire_entete(zone).get('pack'), ''
            if pack and not a_nous:
                try:
                    s.prendre(pack, ici_('pack', os.path.basename(pack)))
                except OSError:
                    souci = tr(" · pack de textures introuvable sur le serveur : indique-le dans les préférences")
            return zone, plan, souci

        base = ici(de=de)
        ici_ = lambda *b: os.path.join(base, *b)                # noqa: E731  (hors du fil principal, pas de bpy)
        en_fond(tr("Ouverture de « {} »…", nom), travail, lambda r: montrer_zone(bpy.context, nom, *r, de=de))
        return {'FINISHED'}


def montrer_zone(context, nom, chemin, plan, souci='', de=None):
    e, d, de = context.scene.directworld, regles.lire_entete(chemin), de or reglages().choisi
    jeu = trouver_jeu(d['minecraft'], de)
    if jeu is None:
        la = ', '.join(jeux.versions()[:4])
        raise ValueError(tr("Le jeu Minecraft {} est introuvable sur ce PC", d['minecraft']) + (tr(" (trouvé : {})", la) if la else "")
                         + tr(" : lance cette version une fois, ou indique son fichier .jar dans les préférences"))
    if e.fichier and cle_zone(context.scene) != de:
        scene.Etat.sources = None                               # deux serveurs peuvent avoir un meuble du même nom : tout relire
    if scene.ressources(jeu, trouver_pack(d.get('pack'), de)):
        IMAGES.clear()
    z = scene.ouvrir_zone(chemin)
    e.nom = e.ouverte = nom
    e.fichier, e.serveur, e.nom_serveur = chemin, de, nom_de(de)
    if acces(de):
        acces(de).plugin = z.source or ''
    accueillir(z)
    texte = tr("Zone ouverte")
    if plan:
        with open(plan, encoding='utf-8') as f:
            perdus = scene.reprendre(z, regles.lire_plan(f.read(), z))
        texte += tr(" · {} de ton dernier envoi", combien(len(scene.meubles())))
        if perdus:
            texte += tr(", {} plus au catalogue", len(perdus))
    e.categorie, e.recherche = '', ''
    e.page, e.coupe = 0, z.taille[1]
    e.choisi = next(iter(z.catalogue), '')
    vue(context, z)
    dire(texte + souci, bool(souci))
    SALE['oui'] = True
    try:
        bpy.ops.ed.undo_push(message=tr("Ouvrir la zone"))          # « Annuler » ne revient pas avant l'ouverture
    except RuntimeError:
        pass                                                     # sans fenêtre


def vue(context, z):
    """Vue nette et texturée, centrée sur la zone ; aimant sur les blocs."""
    t = context.scene.tool_settings
    t.use_snap, t.use_snap_rotate = True, True
    t.snap_elements_base = {'INCREMENT'}
    if hasattr(t, 'snap_angle_increment_3d'):
        t.snap_angle_increment_3d = math.radians(45)
    for w in context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                v = a.spaces.active
                v.shading.type, v.shading.color_type, v.shading.light = 'SOLID', 'TEXTURE', 'STUDIO'
                v.shading.show_backface_culling = False
                v.clip_end = 5000
                r3 = v.region_3d
                r3.view_location = scene.vers_blender([c / 2 for c in z.taille])
                r3.view_rotation = Euler((math.radians(42), 0, math.radians(28))).to_quaternion()
                r3.view_distance = max(z.taille) * 1.6 + 4
                if r3.view_perspective == 'CAMERA':
                    r3.view_perspective = 'PERSP'


# ───────────────────────────── catalogue

class Page(bpy.types.Operator):
    """Page du catalogue"""
    bl_idname, bl_label, bl_options = 'directworld.page', tr("Page"), {'INTERNAL'}
    pas: IntProperty()

    def execute(self, context):
        context.scene.directworld.page = max(0, context.scene.directworld.page + self.pas)
        return {'FINISHED'}


class Filtrer(bpy.types.Operator):
    """Montre cette catégorie"""
    bl_idname, bl_label, bl_options = 'directworld.filtrer', tr("Catégorie"), {'INTERNAL'}
    nom: StringProperty()

    def execute(self, context):
        e = context.scene.directworld
        e.categorie, e.page = self.nom, 0
        l = choix(e, scene.zone(context.scene))
        if l and e.choisi not in [m['id'] for m in l]:
            e.choisi = l[0]['id']
        return {'FINISHED'}


class Choisir(bpy.types.Operator):
    """Choisir ce meuble"""
    bl_idname, bl_label, bl_options = 'directworld.choisir', tr("Choisir"), {'INTERNAL'}
    id: StringProperty()

    @classmethod
    def description(cls, context, p):
        return p.id

    def execute(self, context):
        context.scene.directworld.choisi = self.id
        return {'FINISHED'}


# ───────────────────────────── tri par Claude

class Trier(bpy.types.Operator):
    """Claude regarde les images des meubles que leur nom ne suffit pas à ranger. Le coût estimé s'affiche d'abord"""
    bl_idname, bl_label = 'directworld.trier', tr("Trier avec Claude")
    combien: EnumProperty(name="", items=(('TOUT', tr("Tout trier"), tr("Tous les meubles à trier")),
                                          ('UNE', tr("Essayer 1 planche"), tr("Les {} premiers seulement", tri.PAR_PLANCHE))), default='TOUT')

    @classmethod
    def poll(cls, context):
        return scene.zone(context.scene) is not None and scene.Etat.dessin is not None and not DEMANDE['ids']

    def liste(self, context):
        l = a_trier(scene.zone(context.scene))
        return l[:tri.PAR_PLANCHE] if self.combien == 'UNE' else l

    def invoke(self, context, event):
        l = a_trier(scene.zone(context.scene))
        if not l:
            dire(tr("Tous les meubles sont déjà rangés"))
            return {'CANCELLED'}
        for m in l[:6]:
            if m['id'] not in IMAGES:
                montrer(m['id'])
        self.combien = 'TOUT'
        return context.window_manager.invoke_props_dialog(self, width=460, title=tr("Trier {} avec Claude", combien(len(l))), confirm_text=tr("Trier"))

    def draw(self, context):
        l, meubles = self.layout, self.liste(context)
        l.label(text=tr("Leur nom ne suffit pas. Claude regarde leurs images et les range."))
        g = l.grid_flow(row_major=True, columns=6, even_columns=True, even_rows=True, align=True)
        for m in meubles[:6]:
            b = g.box().column(align=True)
            b.template_icon(icon_value=IMAGES[m['id']].icon_id if m['id'] in IMAGES else 0, scale=3.4)
            b.label(text=m['id'])
        if tri.planches(len(a_trier(scene.zone(context.scene)))) > 1:
            r = l.row(align=True)
            for c, t in ('TOUT', tr("Tout trier")), ('UNE', tr("Essayer 1 planche")):
                r.prop_enum(self, 'combien', c, text=t)
        n = tri.planches(len(meubles))
        for a, b in ((tr("Images à regarder"), tr("{} planches" if n > 1 else "{} planche", n) + ', ' + combien(len(meubles))),
                     (tr("Coût estimé"), tr("environ {} tokens", tri.milliers(tri.cout(len(meubles)))))):
            r = l.box().row()
            r.label(text=a)
            q = r.row()
            q.alignment = 'RIGHT'
            q.label(text=b)
        c = l.column(align=True)
        c.label(text=tr("Estimation seulement : le vrai coût dépend du modèle et de la conversation."), icon='INFO')
        c.label(text=tr("Un meuble incertain reste dans « À trier ». Ton serveur ne change pas."), icon='BLANK1')

    def execute(self, context):
        l = self.liste(context)
        if not l:
            return {'CANCELLED'}
        if context.window:
            context.window.cursor_set('WAIT')
        try:
            DEMANDE['texte'] = tri.demande(ici('tri'), l, [scene.vignette(m['id']) for m in l])
        except OSError as ex:
            dire(str(ex), True)
            return {'CANCELLED'}
        finally:
            if context.window:
                context.window.cursor_set('DEFAULT')
        DEMANDE.update(ids=[m['id'] for m in l], de=cle_zone())
        context.window_manager.clipboard = DEMANDE['texte']
        dire(tr("La demande est copiée : colle-la à ton Claude relié à Blender. Rien n'est dépensé avant"))
        return {'FINISHED'}


def lire_reponse():
    f = ici('tri', 'reponse.json', de=DEMANDE['de'])
    if not os.path.isfile(f) or time.time() - os.path.getmtime(f) < .5:        # le temps de finir l'écriture
        return
    try:
        with open(f, encoding='utf-8-sig') as r:
            ok, reste = classeur(DEMANDE['de']).reponse(r.read(), DEMANDE['ids'])
        dire(tr("Claude a rangé {}", combien(ok)) + (tr(", {} encore à trier", reste) if reste else ""))
        DEMANDE['ids'] = []
    except (OSError, ValueError) as ex:
        dire(tr("Réponse de Claude illisible : {}", ex), True)
    os.replace(f, f[:-5] + '_lue.json')


class ArreterTri(bpy.types.Operator):
    """N'attend plus la réponse de Claude"""
    bl_idname, bl_label, bl_options = 'directworld.arreter_tri', tr("Arrêter"), {'INTERNAL'}

    def execute(self, context):
        DEMANDE['ids'] = []
        dire(tr("Tri arrêté"))
        return {'FINISHED'}


# ───────────────────────────── placer

class Placer(bpy.types.Operator):
    """Le meuble suit la souris. Clic : poser. Maj + clic : poser et continuer. R : tourner. Échap : arrêter"""
    bl_idname, bl_label, bl_options = 'directworld.placer', tr("Ajouter dans la zone"), {'UNDO'}
    actif = False
    reprise: BoolProperty(options={'SKIP_SAVE'}, description=tr("Déplacer le meuble choisi au lieu d'en ajouter un"))
    poses = 0

    @classmethod
    def poll(cls, context):
        z = scene.zone(context.scene)
        return bool(z) and scene.Etat.dessin is not None and context.mode == 'OBJECT' and context.scene.directworld.choisi in z.catalogue

    @classmethod
    def description(cls, context, p):
        return (tr("Le meuble choisi suit la souris. ") if p.reprise else tr("Le meuble suit la souris. ")) + tr("Clic : poser. R : tourner. Échap : arrêter")

    def nouveau(self, context, yaw=0., face=None):
        z, e = scene.zone(context.scene), context.scene.directworld
        t = z.taille
        self.ob = scene.creer(e.choisi, z, (t[0] // 2 + .5, min(e.coupe, t[1]) - .5, t[2] // 2 + .5), yaw, face, e.pixels)

    def choisir(self, context):
        for o in context.selected_objects:
            o.select_set(False)
        self.ob.select_set(True)
        context.view_layer.objects.active = self.ob

    def execute(self, context):
        """Sans souris (connecteur, script) : au milieu de la zone."""
        self.nouveau(context)
        self.choisir(context)
        return {'FINISHED'}

    def invoke(self, context, event):
        self.region = next((r for r in context.area.regions if r.type == 'WINDOW'), None) if context.area and context.area.type == 'VIEW_3D' else None
        if self.region is None:
            return self.execute(context)
        if self.reprise:
            self.ob = context.object
            self.avant = (self.ob.location.copy(), self.ob.rotation_euler.copy(), self.ob.directworld.face)
        else:
            self.nouveau(context)
        Placer.actif = True
        context.window_manager.modal_handler_add(self)
        self.aider(context)
        return {'RUNNING_MODAL'}

    def aider(self, context):
        """Barre du bas : les gestes, et pourquoi la place ne va pas."""
        non = next((n for o, _, n in scene.problemes(scene.zone(context.scene)) if o == self.ob), None)
        context.workspace.status_text_set((tr("ATTENTION : {}  ·  ", non) if non else "") + tr("Clic : poser  ·  Maj + clic : poser et continuer"
                                          "  ·  R : tourner (Maj + R : dans l'autre sens)  ·  Échap : arrêter"))

    def finir(self, context, garder):
        Placer.actif = False
        context.workspace.status_text_set(None)
        if garder:
            self.choisir(context)
        elif self.reprise:
            self.ob.location, self.ob.rotation_euler, self.ob.directworld.face = self.avant
        else:
            bpy.data.objects.remove(self.ob)
        SALE['oui'] = True
        return {'FINISHED' if garder or self.poses else 'CANCELLED'}

    def modal(self, context, event):
        try:
            return self.geste(context, event)
        except Exception:                     # ne jamais laisser la souris prise
            self.finir(context, False)
            raise

    def geste(self, context, event):
        if event.type in {'ESC', 'RIGHTMOUSE'}:
            return self.finir(context, False)
        x, y = event.mouse_x - self.region.x, event.mouse_y - self.region.y
        dedans = 0 <= x < self.region.width and 0 <= y < self.region.height
        if event.type == 'MOUSEMOVE' and dedans:
            self.suivre(context, (x, y))
            context.area.tag_redraw()
            return {'RUNNING_MODAL'}
        if event.type == 'R' and event.value == 'PRESS':
            pas = math.radians(22.5 if self.ob.directworld.libre else 45)
            self.ob.rotation_euler[2] += pas if event.shift else -pas
            scene.ranger(self.ob, scene.zone(context.scene))
            context.area.tag_redraw()
            return {'RUNNING_MODAL'}
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS' and dedans:
            if not event.shift or self.reprise:
                return self.finir(context, True)
            self.poses += 1
            self.nouveau(context, scene.yaw_de(self.ob), self.ob.directworld.face)
            self.suivre(context, (x, y))
            return {'RUNNING_MODAL'}
        # la vue bouge toujours (molette, clic molette, pavé) ; le reste du clavier attend la fin
        passe = event.type.startswith(('MIDDLEMOUSE', 'WHEEL', 'NUMPAD', 'TRACKPAD', 'NDOF', 'TIMER', 'WINDOW'))
        return {'PASS_THROUGH'} if passe else {'RUNNING_MODAL'}

    def suivre(self, context, souris):
        r3 = context.space_data.region_3d
        touche = rayon(context, view3d_utils.region_2d_to_origin_3d(self.region, r3, souris),
                       view3d_utils.region_2d_to_vector_3d(self.region, r3, souris), self.ob)
        if touche:
            scene.viser(self.ob, scene.zone(context.scene), *touche)
            self.aider(context)


def rayon(context, depart, sens, sauf):
    """Le premier point touché (point, normale tournée vers nous), sans compter le meuble tenu."""
    dep = context.evaluated_depsgraph_get()
    p = Vector(depart)
    for _ in range(64):
        ok, lieu, n, _, ob, _ = context.scene.ray_cast(dep, p, sens)
        if not ok:
            return None
        if ob.original != sauf:
            return lieu, (-n if n.dot(sens) > 0 else n)
        p = lieu + Vector(sens).normalized() * 1e-3
    return None


class Tourner(bpy.types.Operator):
    """Tourne les meubles choisis"""
    bl_idname, bl_label, bl_options = 'directworld.tourner', tr("Tourner"), {'REGISTER', 'UNDO', 'INTERNAL'}
    degres: FloatProperty()

    def execute(self, context):
        z = scene.zone(context.scene)
        for o in context.selected_objects:
            if o.directworld.id and z:
                o.rotation_euler[2] -= math.radians(self.degres)
                scene.ranger(o, z)
        return {'FINISHED'}


class Supprimer(bpy.types.Operator):
    """Enlève les meubles choisis"""
    bl_idname, bl_label, bl_options = 'directworld.supprimer', tr("Supprimer"), {'REGISTER', 'UNDO', 'INTERNAL'}

    def execute(self, context):
        for o in list(context.selected_objects):
            if o.directworld.id:
                bpy.data.objects.remove(o)
        return {'FINISHED'}


class Montrer(bpy.types.Operator):
    """Choisit ce meuble dans la vue"""
    bl_idname, bl_label, bl_options = 'directworld.montrer', tr("Montrer"), {'INTERNAL'}
    nom: StringProperty()

    def execute(self, context):
        o = context.scene.objects.get(self.nom)
        if o:
            for q in context.selected_objects:
                q.select_set(False)
            o.hide_viewport = False
            o.select_set(True)
            context.view_layer.objects.active = o
        return {'FINISHED'}


# ───────────────────────────── envoyer

class Copier(bpy.types.Operator):
    """Copie ce texte"""
    bl_idname, bl_label, bl_options = 'directworld.copier', tr("Copier"), {'INTERNAL'}
    texte: StringProperty()

    def execute(self, context):
        context.window_manager.clipboard = self.texte
        self.report({'INFO'}, tr("Copié : ") + self.texte)
        return {'FINISHED'}


class Envoyer(bpy.types.Operator):
    """Envoie les meubles placés ; rien ne change en jeu avant /directworld poser"""
    bl_idname, bl_label = 'directworld.envoyer', tr("Envoyer la zone")

    @classmethod
    def poll(cls, context):
        return scene.zone(context.scene) is not None and not TRAVAIL['fil']

    def execute(self, context):
        z, de, nom = scene.zone(context.scene), cle_zone(context.scene), context.scene.directworld.ouverte
        if not acces(de):
            dire(tr("Le serveur de cette pièce n'est plus dans ta liste"), True)
            return {'CANCELLED'}
        s, la = serveur(de), nom_de(de)
        for o in scene.meubles():
            scene.ranger(o, z)
        # un meuble mal placé part quand même : le serveur le saute et le dit ; un meuble disparu ferait refuser le plan
        bons = [p for _, p, _ in scene.problemes(z) if p['id'] in z.catalogue]
        if s.souci() or len(bons) > regles.MAX_MEUBLES:
            dire(s.souci() or tr("{} meubles : {} au plus par zone", len(bons), regles.MAX_MEUBLES), True)
            return {'CANCELLED'}
        f = ici('plans', nom + '.json', de=de)
        try:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, 'w', encoding='utf-8', newline='') as w:
                w.write(regles.ecrire_plan(z, bons))
        except OSError as ex:
            dire(str(ex), True)
            return {'CANCELLED'}
        en_fond(tr("Envoi…"), lambda: s.envoyer(f, f'DirectWorld/plans/{nom}.json'), lambda _: dire(tr("{} : envoi réussi sur « {} »", combien(len(bons)), la)))
        return {'FINISHED'}


class Avant(bpy.types.Operator):
    """Tourne la flèche bleue : elle montre l'avant du meuble"""
    bl_idname, bl_label, bl_options = 'directworld.avant', tr("Avant"), {'UNDO', 'INTERNAL'}
    sens: IntProperty(default=1)

    def execute(self, context):
        c = nouveau.chef(nouveau.morceaux(context), context)
        if c:
            e = c.directworld_neuf
            e.avant = (e.avant + self.sens) % 4
            if 'taille' in e and self.sens % 2:
                l, p, h = e['taille']
                e['taille'] = [p, l, h]
        return {'FINISHED'}


class EnvoyerNeuf(bpy.types.Operator):
    """Envoie le meuble choisi ; il entre au catalogue avec /directworld ajouter, en jeu"""
    bl_idname, bl_label = 'directworld.envoyer_neuf', tr("Envoyer ce meuble")

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and not TRAVAIL['fil'] and bool(nouveau.morceaux(context))

    def execute(self, context):
        try:
            envoyer_neuf(context, nouveau.morceaux(context))
        except (ValueError, OSError) as ex:
            dire(str(ex), True)
            return {'CANCELLED'}
        return {'FINISHED'}


def envoyer_neuf(context, l, fait=lambda m, la: None, rate=lambda non: None):
    s, de, z, e = serveur(), reglages().choisi, zone_du_choisi(), nouveau.chef(l, context).directworld_neuf
    NEUF['mesure'] = nouveau.Mesure(context, l, e.avant)          # la taille automatique en dépend
    if s.souci():
        raise ValueError(s.souci())
    m, _ = nouveau.construire(context, l, e, e.taille(), z.minecraft if z else None)
    la = nom_de(de)
    f = nouveau.ecrire(m, ici(de=de))
    avant = (scene.arrivee(ici('catalogue', m['id'] + '.zip', de=de)) or (0,))[0]
    classeur(de).corriger(m['id'], nouveau.CATEGORIES[int(e.categorie[1:])])

    def fini(_):
        ATTENDUS[m['id'], de] = dict(avant=avant, debut=time.monotonic(), tour=time.monotonic() + 4)
        dire(tr("« {} » est parti sur « {} ». En jeu, clique « Le recevoir » dans le tchat", m['nom'], la))
        fait(m, la)

    en_fond(tr("Envoi…"), lambda: s.envoyer(f, f"DirectWorld/nouveaux/{m['id']}.json"), fini, rate)


class Direct(bpy.types.Operator):
    """Claude écrit le meuble dans un fichier de ce PC, et il se construit ici. Seulement des données, jamais de code"""
    bl_idname, bl_label = 'directworld.direct', tr("En direct")
    bl_options = {'INTERNAL'}

    def execute(self, context):
        r = reglages()
        r.direct = not r.direct
        garder_reglages()
        direct.oublier()
        try:
            direct.ecouter(commun('direct'), False)
        except OSError as ex:
            dire(str(ex), True)
        return {'FINISHED'}


class DirectGeste(bpy.types.Operator):
    """Pendant que le meuble se construit"""
    bl_idname, bl_label = 'directworld.direct_geste', tr("En direct")
    bl_options = {'INTERNAL'}
    quoi: StringProperty()

    def execute(self, context):
        if self.quoi == 'envoyer' and direct.C['c']:
            envoyer_direct(direct.C['c'].nom)
        elif self.quoi == 'refuser':
            direct.repondre(commun('direct'), 'pas_envoye', nom=direct.C['demande'])
            direct.C['demande'] = ''
        elif self.quoi == 'vite':
            direct.C.update(vite=True, pause=False)
        else:
            direct.C['pause'] = not direct.C['pause']
        return {'FINISHED'}


# ───────────────────────────── panneaux

class Base:
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'DirectWorld'


class Ouvert(Base):
    @classmethod
    def poll(cls, context):
        return scene.zone(context.scene) is not None


def lignes(l, texte, context, icone='NONE'):
    """Un texte long, coupé à la largeur du panneau."""
    n = max(20, int(context.region.width / (7 * context.preferences.system.ui_scale)) - 4)
    ligne = ''
    for mot in texte.split(' '):
        if ligne and len(ligne) + len(mot) >= n:
            l.label(text=ligne, icon=icone)
            ligne, icone = '', 'BLANK1' if icone != 'NONE' else 'NONE'
        ligne += (' ' if ligne else '') + mot
    l.label(text=ligne, icon=icone)


def sur_le_choisi():
    a = acces()
    return tr("Envoyer sur « {} »", a.nom) if a else tr("Envoyer en jeu")


def message(l, context):
    e = context.scene.directworld
    if e.message:
        c = l.column(align=True)
        c.alert = e.souci
        lignes(c, e.message, context, 'ERROR' if e.souci else 'INFO')


class MenuServeurs(bpy.types.Menu):
    bl_idname, bl_label = 'DIRECTWORLD_MT_serveurs', tr("Serveur")

    def draw(self, context):
        l, r = self.layout, reglages()
        l.operator_context = 'INVOKE_DEFAULT'
        for a in r.serveurs:
            l.operator('directworld.choisir_serveur', text=f'{a.nom}  ·  {a.plugin}' if a.plugin else a.nom,
                       icon='CHECKMARK' if a.cle == r.choisi else 'BLANK1').cle = a.cle
        l.separator()
        l.operator('directworld.relier', text=tr("Ajouter un serveur…"), icon='ADD').cle = ''
        if acces():
            l.operator('directworld.relier', text=tr("Changer son accès…"), icon='URL').cle = r.choisi
            l.operator('directworld.renommer_serveur', text=tr("Renommer…"), icon='GREASEPENCIL')
            l.operator('directworld.retirer_serveur', text=tr("Retirer de la liste…"), icon='X')


class PanneauServeur(Base, bpy.types.Panel):
    bl_idname, bl_label, bl_order = 'DIRECTWORLD_PT_serveur', tr("Serveur"), 0

    def draw(self, context):
        l, a = self.layout, acces()
        if a:
            l.menu('DIRECTWORLD_MT_serveurs', text=a.nom, icon='NETWORK_DRIVE')
        else:
            l.operator('directworld.relier', text=tr("Ajouter un serveur…"), icon='ADD').cle = ''


class PanneauZone(Base, bpy.types.Panel):
    bl_idname, bl_label, bl_order = 'DIRECTWORLD_PT_zone', tr("Zone"), 2

    def draw(self, context):
        l, e = self.layout, context.scene.directworld
        r = l.row(align=True)
        r.prop(e, 'nom', text="")
        r.operator('directworld.actualiser', text="", icon='FILE_REFRESH')
        r.operator('directworld.ouvrir')
        z = scene.zone(context.scene)
        if z:
            l.label(text=tr("{} × {} × {} blocs · Paper {} · {}", z.taille[0], z.taille[2], z.taille[1], z.minecraft, z.source or tr("sans meubles")))
            l.prop(e, 'coupe', slider=True)
            if acces(cle_zone()) != acces():
                c = l.column(align=True)
                c.alert = True
                lignes(c, tr("Cette pièce vient de « {} »", nom_de(cle_zone()) or e.nom_serveur or '?'), context, 'ERROR')
        if z or not reglages().direct:                          # sinon la carte « En direct », juste au-dessus, le dit déjà
            message(l, context)


class PanneauCatalogue(Ouvert, bpy.types.Panel):
    bl_idname, bl_label, bl_order = 'DIRECTWORLD_PT_catalogue', tr("Catalogue du serveur"), 3

    def draw(self, context):
        l, e, z = self.layout, context.scene.directworld, scene.zone(context.scene)
        if scene.Etat.dessin is None:
            lignes(l, tr("Clique sur « Ouvrir » pour recharger les meubles"), context, 'INFO')
            return
        l.prop(e, 'recherche', icon='VIEWZOOM')
        r, comptes = classeur(), {}
        for m in z.catalogue.values():
            c = r.categorie(m)
            comptes[c] = comptes.get(c, 0) + 1
        large = context.region.width / context.preferences.system.ui_scale > 300        # panneau étroit : deux par ligne
        g = l.grid_flow(row_major=True, columns=3 if large else 2, even_columns=True, align=True)
        for c, n in [('', len(z.catalogue))] + [(c, comptes[c]) for c in tri.CATEGORIES if c in comptes]:
            q = g.row(align=True)
            q.alert = c == tri.A_TRIER
            q.operator('directworld.filtrer', text=f"{tri.affiche(c) if c else tr('Tout')} {n}", depress=e.categorie == c).nom = c
        tous = choix(e, z)
        pages = max(1, math.ceil(len(tous) / PAR_PAGE))
        page = min(e.page, pages - 1)
        VISIBLES[:] = [m['id'] for m in tous[page * PAR_PAGE:(page + 1) * PAR_PAGE]]
        g = l.grid_flow(row_major=True, columns=4, even_columns=True, even_rows=True, align=True)
        for id_ in VISIBLES:
            b = g.box().column(align=True)
            b.template_icon(icon_value=IMAGES[id_].icon_id if id_ in IMAGES else 0, scale=3.6)
            b.operator('directworld.choisir', text=z.catalogue[id_]['nom'], depress=id_ == e.choisi).id = id_
        if not tous:
            l.label(text=tr("Aucun meuble"))
        if pages > 1:
            r = l.row(align=True)
            q = r.row(align=True)
            q.enabled = page > 0
            q.operator('directworld.page', text="", icon='TRIA_LEFT').pas = -1
            q = r.row()
            q.alignment = 'CENTER'
            q.label(text=f"{page + 1} / {pages}  ·  {combien(len(tous))}")
            q = r.row(align=True)
            q.enabled = page < pages - 1
            q.operator('directworld.page', text="", icon='TRIA_RIGHT').pas = 1
        c = z.catalogue.get(e.choisi)
        if c:
            l.label(text=c['nom'], icon='CHECKMARK')
            r = l.split(factor=.35)
            r.label(text=tr("Catégorie"))
            r.prop(e, 'rangement', text="")
        q = l.row()
        q.enabled = bool(c and c['libre'])
        q.prop(e, 'pixels')
        r = l.row()
        r.scale_y = 1.3
        r.operator('directworld.placer')


class PanneauMeuble(Base, bpy.types.Panel):
    bl_idname, bl_label, bl_order = 'DIRECTWORLD_PT_meuble', tr("Meuble choisi"), 4

    @classmethod
    def poll(cls, context):
        o, z = context.object, scene.zone(context.scene)
        return z is not None and o is not None and o.select_get() and o.directworld.id in z.catalogue

    def draw(self, context):
        l, o, z = self.layout, context.object, scene.zone(context.scene)
        l.label(text=z.catalogue[o.directworld.id]['nom'])
        if regles.FACES[o.directworld.face][1] is None:
            r = l.row(align=True)
            r.label(text=tr("Tourner"))
            for d, t, i in (-45, "45°", 'LOOP_BACK'), (45, "45°", 'LOOP_FORWARDS'):
                r.operator('directworld.tourner', text=t, icon=i).degres = d
        if z.catalogue[o.directworld.id]['libre']:
            l.prop(o.directworld, 'libre')
        r = l.row(align=True)
        r.operator('directworld.placer', text=tr("Déplacer")).reprise = True
        r.operator('directworld.supprimer')
        non = next((n for q, _, n in scene.problemes(z) if q == o), None)
        c = l.column()
        c.alert = non is not None
        lignes(c, non or tr("La place est libre"), context, 'ERROR' if non else 'CHECKMARK')


class PanneauRangement(Ouvert, bpy.types.Panel):
    bl_idname, bl_label, bl_order = 'DIRECTWORLD_PT_rangement', tr("Rangement"), 5

    def draw(self, context):
        l, z, r = self.layout, scene.zone(context.scene), classeur()
        reste = len(a_trier(z))
        main = sum(r.choix.get(i, ('', ''))[1] == 'main' for i in z.catalogue)
        claude = sum(r.choix.get(i, ('', ''))[1] == 'claude' for i in z.catalogue)
        nom = sum(i not in r.choix and r.categorie(m) != tri.A_TRIER for i, m in z.catalogue.items())
        c = l.column(align=True)
        c.label(text=tr("{} rangés par leur nom, sans token", nom), icon='CHECKMARK')
        if claude or main:
            c.label(text=' · '.join(t for t, n in ((tr("{} par Claude", claude), claude), (tr("{} à la main", main), main)) if n), icon='CHECKMARK')
        if DEMANDE['ids']:
            lignes(l, tr("En attente de Claude : {}", combien(len(DEMANDE['ids']))), context, 'TIME')
            q = l.row(align=True)
            q.operator('directworld.copier', text=tr("Copier la demande"), icon='COPYDOWN').texte = DEMANDE['texte']
            q.operator('directworld.arreter_tri')
        elif reste:
            c.label(text=tr("{} à trier", combien(reste)), icon='QUESTION')
            q = l.row(align=True)
            q.operator('directworld.trier', text=tr("Trier avec Claude…"))
            q.operator('directworld.filtrer', text=tr("Trier à la main")).nom = tri.A_TRIER


class PanneauEnvoi(Ouvert, bpy.types.Panel):
    bl_idname, bl_label, bl_order = 'DIRECTWORLD_PT_envoi', tr("Envoyer en jeu"), 6

    def draw(self, context):
        l, e, tous = self.layout, context.scene.directworld, scene.problemes(scene.zone(context.scene))
        non = [(o, n) for o, _, n in tous if n]
        l.label(text=f"{combien(len(tous))} · " + (tr("{} à revoir", len(non)) if non else tr("aucun problème")), icon='ERROR' if non else 'CHECKMARK')
        c = l.column(align=True)
        for o, n in non[:6]:
            c.operator('directworld.montrer', text=tr("{} : {}", o.name, n), icon='RESTRICT_SELECT_OFF').nom = o.name
        r = l.row()
        r.scale_y = 1.3
        la = nom_de(cle_zone())
        if not la:
            lignes(l, tr("Le serveur de cette pièce n'est plus dans ta liste"), context, 'ERROR')
            return
        r.operator('directworld.envoyer', text=tr("Envoyer sur « {} »", la))
        l.label(text=tr("Puis en jeu, sur « {} » :", la))
        c = l.column(align=True)
        for a in tr("poser"), tr("annuler"):
            t = f"/directworld {a} {e.ouverte}"
            c.operator('directworld.copier', text=t, icon='COPYDOWN').texte = t


def champ(l, nom):
    """Un nom à droite, puis la place du réglage, comme dans les panneaux de Blender."""
    s = l.split(factor=.3)
    q = s.row()
    q.alignment = 'RIGHT'
    q.label(text=nom)
    return s.row(align=True)


class PanneauDirect(Base, bpy.types.Panel):
    bl_idname, bl_label, bl_order = 'DIRECTWORLD_PT_direct', tr("En direct avec Claude"), 1

    def draw(self, context):
        l, c, oui = self.layout, direct.C['c'], reglages().direct
        r = l.row()
        r.scale_y = 1.3
        r.operator('directworld.direct', text=tr("En direct : allumé") if oui else tr("En direct : éteint"), icon='RADIOBUT_ON' if oui else 'RADIOBUT_OFF', depress=oui)
        if bpy.app.factory_startup:
            lignes(l, tr("Blender est lancé avec ses réglages d'usine : ces réglages ne seront pas gardés."), context, 'INFO')
        if not oui:
            lignes(l, tr("Allume, puis demande un meuble à Claude : il se construit ici, sous tes yeux."), context, 'INFO')
            return
        if c is None:
            lignes(l, tr("J'attends Claude. Dis-lui par exemple : « crée-moi un buffet »"), context, 'TIME')
        elif not c.fini:
            n = c.total - len(c.file)
            k = l.column(align=True)
            k.label(text=tr("Claude construit « {} »", c.nom), icon='GREASEPENCIL')
            k.progress(factor=n / max(1, c.total), type='BAR', text=tr("{} éléments, la suite arrive", n) if c.attend and not c.file else tr("{} éléments sur {}", n, c.total))
            if context.mode != 'OBJECT':
                l.label(text=tr("Reviens en mode Objet"), icon='INFO')
            r = l.row(align=True)
            p = direct.C['pause']
            r.operator('directworld.direct_geste', text=tr("Reprendre") if p else tr("Pause"), icon='PLAY' if p else 'PAUSE').quoi = 'pause'
            r.operator('directworld.direct_geste', text=tr("Tout montrer"), icon='FF').quoi = 'vite'
        elif c.vivant():
            k = l.column(align=True)
            k.label(text=tr("« {} » est prêt", c.nom), icon='CHECKMARK')
            demande = bool(direct.C['demande'])
            lignes(k, tr("Claude veut l'envoyer en jeu. D'accord ?") if demande else tr("Une retouche ? Dis-la à Claude."), context, 'QUESTION' if demande else 'BLANK1')
            r = l.row(align=True)
            r.scale_y, r.enabled = 1.3, not TRAVAIL['fil']
            r.operator('directworld.direct_geste', text=sur_le_choisi(), icon='EXPORT').quoi = 'envoyer'
            if demande:
                r.operator('directworld.direct_geste', text=tr("Refuser"), icon='X').quoi = 'refuser'
        l.prop(reglages(), 'confirmer')
        message(l, context)


class PanneauNouveau(Base, bpy.types.Panel):
    bl_idname, bl_label, bl_options, bl_order = 'DIRECTWORLD_PT_nouveau', tr("Nouveau meuble"), {'DEFAULT_CLOSED'}, 7

    def draw(self, context):
        NEUF['vue'] = time.monotonic()
        l = self.layout
        if context.mode != 'OBJECT':
            l.label(text=tr("Reviens en mode Objet"), icon='INFO')
            return
        obs = nouveau.morceaux(context)
        if not obs:
            lignes(l, tr("Demande un meuble à Claude, ou fais-le en cubes (1 mètre = 1 bloc). Puis sélectionne tous ses objets."), context, 'INFO')
            message(l, context)
            return
        e, m = nouveau.chef(obs, context).directworld_neuf, NEUF['mesure']
        r = l.split(factor=.34)
        r.box().template_icon(icon_value=IMAGES['*neuf'].icon_id if '*neuf' in IMAGES else 0, scale=5.4)
        c = r.column(align=True)
        c.label(text=tr("Nom en jeu"))
        c.prop(e, 'nom', text="")
        c.label(text=tr("Catégorie"))
        c.prop(e, 'categorie', text="")
        c = l.column()
        champ(c, tr("Se pose")).prop(e, 'pose', expand=True)
        r = champ(c, tr("Blocs occupés"))
        for k in ('larg', 'prof', 'haut'):
            r.prop(e, k)
        champ(c, "").prop(e, 'solide')
        r = champ(c, tr("Avant"))
        r.operator('directworld.avant', text="90°", icon='LOOP_BACK').sens = -1
        r.operator('directworld.avant', text="90°", icon='LOOP_FORWARDS').sens = 1
        champ(c, tr("Au clic")).prop(e, 'clic', text="")
        if e.clic == 'coffre':
            champ(c, "").prop(e, 'rangees')
        elif e.clic == 'commande':
            champ(c, "").prop(e, 'commande', text="", icon='CONSOLE')
        if m is None or NEUF['cle'] != tuple(o.name for o in obs):
            l.label(text=tr("Mesure…"))
            return
        c = l.column(align=True)
        tout = verifs(e, zone_du_choisi())
        for t, genre in tout:
            q = c.column(align=True)
            q.alert = genre != 'ok'
            lignes(q, t, context, {'ok': 'CHECKMARK', 'attention': 'ERROR', 'non': 'CANCEL'}[genre])
        r = l.row()
        r.scale_y = 1.3
        r.enabled = all(g != 'non' for _, g in tout)
        r.operator('directworld.envoyer_neuf', text=sur_le_choisi())
        message(l, context)
        id_ = nouveau.identifiant(e.nom)
        if id_:
            lignes(l, tr("Puis en jeu : clique « Le recevoir » dans le tchat. Ou tape :"), context)
            c = l.column(align=True)
            for a in tr("ajouter"), tr("donner"), tr("retirer"):
                t = f"/directworld {a} {id_}"
                c.operator('directworld.copier', text=t, icon='COPYDOWN').texte = t
            lignes(l.column(align=True), tr("Le pack se refait : les joueurs connectés le reçoivent à nouveau."), context)


CLASSES = (Acces, Reglages, Scene, Meuble, Nouveau, Avant, EnvoyerNeuf, Direct, DirectGeste, Actualiser, Relier, ChoisirServeur, RenommerServeur, RetirerServeur, Ouvrir, Page, Filtrer, Choisir, Trier, ArreterTri, Placer, Tourner, Supprimer, Montrer, Copier, Envoyer,
           MenuServeurs, PanneauServeur, PanneauZone, PanneauCatalogue, PanneauMeuble, PanneauRangement, PanneauEnvoi, PanneauDirect, PanneauNouveau)
SUIVIS = ((bpy.app.handlers.depsgraph_update_post, change), (bpy.app.handlers.load_post, charge),
          (bpy.app.handlers.undo_post, revenu), (bpy.app.handlers.redo_post, revenu))


def register():
    global IMAGES
    for c in CLASSES:
        if issubclass(c, bpy.types.Operator):
            c.bl_description = tr(c.__doc__)
        bpy.utils.register_class(c)
    bpy.types.Scene.directworld = PointerProperty(type=Scene)
    bpy.types.Object.directworld = PointerProperty(type=Meuble)
    bpy.types.Object.directworld_neuf = PointerProperty(type=Nouveau)
    if not bpy.app.background:
        NEUF['trace'] = bpy.types.SpaceView3D.draw_handler_add(tracer, (), 'WINDOW', 'POST_VIEW')
    IMAGES = bpy.utils.previews.new()
    for l, f in SUIVIS:
        l.append(f)
    bpy.app.timers.register(battement, persistent=True)


def unregister():
    direct.oublier()
    if bpy.app.timers.is_registered(battement):
        bpy.app.timers.unregister(battement)
    for l, f in SUIVIS:
        if f in l:
            l.remove(f)
    bpy.utils.previews.remove(IMAGES)
    if NEUF['trace']:
        bpy.types.SpaceView3D.draw_handler_remove(NEUF['trace'], 'WINDOW')
        NEUF['trace'] = None
    del bpy.types.Object.directworld_neuf, bpy.types.Object.directworld, bpy.types.Scene.directworld
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    scene.Etat.zone = scene.Etat.dessin = scene.Etat.sources = None
    CLASSEURS.clear()
    DEMANDE['ids'] = []
