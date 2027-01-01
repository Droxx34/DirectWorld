"""Un meuble envoyé entre tout seul au catalogue de la zone ouverte, dans sa catégorie : même commande que 6_nouveau.py. Le clic « Le recevoir » est remplacé par « ajouter » à la console."""
import tempfile
from outils import *
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
sys.dont_write_bytecode = True
import bac_a_sable  # s'arrête si Blender n'est pas à l'écart
import bpy
import addon_utils
addon_utils.enable('directworld', default_set=True)
from directworld import atelier, panneau, scene

P = bpy.context.preferences.addons['directworld'].preferences
P.distant, P.jeu, P.local = os.environ.get('DISTANT') or S + 'plugins', os.environ['JEU'], tempfile.mkdtemp()
e = bpy.context.scene.directworld
direct = panneau.en_fond
panneau.en_fond = lambda titre, travail, suite, rate=None: suite(travail())
CE = os.path.isdir(S + 'plugins/CraftEngine') and not os.path.isdir(S + 'plugins/Oraxen')


def attendre(vrai, duree=12):
    """Blender sans fenêtre ne fait pas tourner ses minuteries : on les remplace."""
    fin = time.time() + duree
    while time.time() < fin and not vrai():
        panneau.battement()
        time.sleep(.05)
    return bool(vrai())


def envoyer(nom, couleur, cat=None, fini=True):
    cubes = [dict(de=(3, 3, 0), a=(13, 13, 7), matiere='m'), dict(de=(3, 10, 7), a=(13, 13, 14), matiere='m')]
    obs = atelier.fabriquer(nom, {'m': dict(couleur=couleur)}, cubes, cat)
    bpy.context.view_layer.update()
    panneau.envoyer_neuf(bpy.context, obs)
    return obs


def ajouter(id_):
    verif(f'{id_} ajouté', 'Le pack se refait' in cmd(f'directworld ajouter {id_}', r'Le pack se refait|refus', 25))


def teinte(o):
    """La couleur moyenne que l'on voit sur ce meuble placé."""
    im = next(n.image for n in o.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE')
    a = np.array(im.pixels[:]).reshape(-1, 4)
    return a[a[:, 3] > .5][:, :3].mean(0)


from directworld import tri
for nom, c in {'Buffet': 'Salon', 'Toilettes': 'Salle de bain', 'Table de nuit': 'Chambre', 'Tableau blanc': 'Bureau', 'Truc': tri.A_TRIER}.items():
    verif(f'{nom} : {c}', tri.par_nom({'id': '', 'nom': nom}) == c)

if CE:
    f = S + 'plugins/CraftEngine/resources/essai_menu/configuration/menu.yml'
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w').write("categories:\n  essai:maison:\n    name: '<gold>Maison'\n    icon: minecraft:stone\n    list: ['#essai:piece_a_vivre']\n"
                       "  essai:piece_a_vivre:\n    name: '<!i><white>Salons'\n    hidden: true\n    icon: minecraft:stone\n    list: [minecraft:stone]\n")
    open(S + 'plugins/CraftEngine/resources/essai_menu/pack.yml', 'w').write('author: essai\nversion: 1.0\ndescription: essai\nnamespace: essai\n')
    cmd('ce reload config', 'eloaded|recharg', 8)
for i in ('toilette_x', 'table_x'):
    cmd(f'directworld retirer {i}', 'Le remettre|DirectWorld')
time.sleep(3)
cmd('directworld exporter arrivee world 0 -61 22 26 -54 38')
e.nom = 'arrivee'; bpy.ops.directworld.ouvrir(); print(e.message)
z, n = scene.Etat.zone, len(scene.Etat.zone.catalogue)
premier = next(iter(z.catalogue))
garde = scene.creer(premier, z, (4.5, 1.5, 4.5))

envoyer('Toilette X', '#e0e0e0')
verif('« Le recevoir » pas cliqué : rien au catalogue', not attendre(lambda: 'toilette_x' in z.catalogue, 6) and ('toilette_x', 'directworld') in panneau.ATTENDUS)
ajouter('toilette_x')
ok = attendre(lambda: 'toilette_x' in z.catalogue)
verif(f'arrivé dans la zone ouverte : {e.message}', ok and len(z.catalogue) == n + 1)
verif('message : Salle de bain, deviné par son nom', 'Salle de bain' in e.message and not panneau.ATTENDUS)
verif('rien d\'autre ne bouge', scene.Etat.zone is z and garde.name in bpy.data.objects and len(scene.meubles()) == 1)
e.categorie = 'Salle de bain'
verif('rangé', [m['id'] for m in panneau.choix(e, z)].count('toilette_x') == 1)
o = scene.creer('toilette_x', z, (8.5, 1.5, 4.5), 90)
verif(f'son vrai modèle ({len(o.data.polygons)} faces) et sa couleur {teinte(o).round(2)}', len(o.data.polygons) >= 10 and teinte(o).min() > .6)
verif('sa petite image', scene.vignette('toilette_x')[..., 3].max() > .9)

lieu = tuple(o.location)
envoyer('Toilette X', '#202060'); ajouter('toilette_x')
ok = attendre(lambda: teinte(o).max() < .5)
verif(f'retouche : le meuble placé change de couleur sans bouger {teinte(o).round(2)}', ok and tuple(o.location) == lieu and len(z.catalogue) == n + 1)
verif('aucun reste', not [d.name for l in (bpy.data.meshes, bpy.data.images, bpy.data.materials) for d in l if d.name.startswith('ancien ')])

envoyer('Table X', '#aa6633', 'Salon'); ajouter('table_x')
ok = attendre(lambda: 'table_x' in z.catalogue)
verif(f'la table : {e.message}', ok and 'Salon' in e.message)
if CE:
    y = S + 'plugins/CraftEngine/resources/directworld/configuration/'
    t = open(y + 'table_x.yml').read(); m = open(y + 'menu.categories.yml').read()
    verif('CraftEngine : dans la catégorie « Salons » du serveur, trouvée dans une autre', 'category: essai:piece_a_vivre' in t and 'directworld:salon' not in m)
    verif('CraftEngine : « Salle de bain » créée', 'category: directworld:salledebain' in open(y + 'toilette_x.yml').read() and 'Salle de bain' in m and 'icon: directworld:toilette_x' in m)
    print(m)

# arrivée pendant que Blender était fermé : le fichier .blend rouvert la demande tout seul au serveur
if not os.environ.get('DISTANT'):
    os.remove(panneau.ici('catalogue', 'table_x.zip'))
    scene.Etat.zone = None
    ok = attendre(lambda: scene.Etat.zone and 'table_x' in scene.Etat.zone.catalogue)
    verif(f'.blend rouvert : arrivée demandée au serveur : {e.message}', ok)

# « plus tard » : la recherche s'est arrêtée, « Ouvrir » la même zone le retrouve, avec le plan d'avant
panneau.ATTENDUS.clear()
e.nom = 'arrivee'; bpy.ops.directworld.ouvrir()
z = scene.Etat.zone
verif('zone rouverte sans nouvel export : toujours là', {'toilette_x', 'table_x'} <= set(z.catalogue))
scene.Etat.zone = None; z = scene.zone(bpy.context.scene); panneau.battement()
verif('fichier .blend rouvert : toujours là', {'toilette_x', 'table_x'} <= set(z.catalogue))
time.sleep(4)
verif('retiré du serveur', 'Le remettre' in cmd('directworld retirer toilette_x', 'Le remettre|encore', 20))
bpy.ops.directworld.ouvrir(); z = scene.Etat.zone
verif('zone rouverte : parti', 'toilette_x' not in z.catalogue and 'table_x' in z.catalogue)
if CE:
    verif('CraftEngine : catégorie vide retirée', not os.path.exists(y + 'menu.categories.yml') or 'salledebain' not in open(y + 'menu.categories.yml').read())
time.sleep(4)
cmd('directworld exporter arrivee world 0 -61 22 26 -54 38')
bpy.ops.directworld.ouvrir(); z = scene.Etat.zone
verif('nouvel export : la table vient du serveur', 'table_x' in z.catalogue and len(scene.creer('table_x', z, (4.5, 1.5, 4.5)).data.polygons) >= 10)
cmd('directworld retirer table_x')
