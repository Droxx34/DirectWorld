"""Tout en anglais, du meuble créé à l'annulation : serveur lancé avec -Duser.language=en, puis
LC_ALL=en_US.UTF-8 BLENDER_USER_RESOURCES=<dossier temporaire> SERVEUR=<dossier> JEU=<client.jar> python 9_anglais.py"""
import tempfile
from outils import *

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
panneau.en_fond = lambda titre, travail, suite, rate=None: suite(travail())
dits = []


def voir(t):
    print(' ', t)
    dits.append(t)


def jeu(c, attend, t=15):
    s = cmd('directworld ' + c, attend, t)
    dits.append(re.sub(r'\[[^]]*\]:? ?|suspension\S*', '', s))
    verif(c, re.search(attend, s))
    return s


obs = atelier.fabriquer("Test stool", {'wood': {'couleur': '#9a6a3a'}}, [dict(de=(3, 3, 0), a=(13, 13, 10), matiere='wood')], categorie='Living room', clic='asseoir')
verif('catégorie anglaise', obs[0].directworld_neuf.categorie == 'C0')
for t, _ in atelier.regarder(os.path.join(P.local, 'v.png')): voir(t)
if os.path.exists(D + 'poses/flat.json'): cmd('directworld undo flat', 'undone|Nothing')
cmd('directworld remove test_stool', 'removed|not added|No furniture')
bpy.ops.directworld.envoyer_neuf(); voir(e.message)
jeu('add test_stool', 'added to')
time.sleep(3)
cmd('fill 300 -61 300 306 -61 306 minecraft:stone', 'filled|No blocks|not loaded')
jeu('export flat world 300 -61 300 306 -56 306', 'exported')
bpy.ops.directworld.actualiser(); voir(e.message)
e.nom = 'flat'; bpy.ops.directworld.ouvrir(); voir(e.message)
z = scene.Etat.zone
e.choisi = next(i for i in z.catalogue if 'test_stool' in i)
verif('rangé', panneau.tri.affiche(panneau.classeur().categorie(z.catalogue[e.choisi])) == 'Living room')
bpy.ops.directworld.placer(); ob = bpy.context.object; ob.location = scene.vers_blender((3.5, 1.5, 3.5)); scene.ranger(ob, z)
voir(str([n for _, _, n in scene.problemes(z)]))
ob.location = scene.vers_blender((3.5, 3.5, 3.5)); scene.ranger(ob, z); voir(scene.problemes(z)[0][2])
ob.location = scene.vers_blender((3.5, 1.5, 3.5)); scene.ranger(ob, z)
bpy.ops.directworld.envoyer(); voir(e.message)
jeu('place flat', '1 item.s. placed')
jeu('list', 'Furniture made in Blender')
jeu('check', 'DirectWorld check')
jeu('remove test_stool', 'still placed')
jeu('undo flat', 'undone')
jeu('remove test_stool', 'removed from')
reste = [t for t in dits if re.search('[éèêàçù«]', t)]
verif('pas un mot de français', not reste); print(*reste, sep='\n')
