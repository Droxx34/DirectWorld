"""Meubles de CraftEngine (ceux d'exemple, et craftengine.yml) : zone → Blender → posés → relus → annulés.
BLENDER_USER_RESOURCES=<dossier temporaire> SERVEUR=<dossier> JEU=<client.jar> python 7_craftengine.py"""
import tempfile
from outils import *
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
sys.dont_write_bytecode = True
import bac_a_sable  # s'arrête si Blender n'est pas à l'écart
import bpy
import addon_utils
addon_utils.enable('directworld', default_set=True)
from directworld import panneau, regles, scene

P = bpy.context.preferences.addons['directworld'].preferences
P.distant, P.jeu, P.local = os.environ.get('DISTANT') or S + 'plugins', os.environ['JEU'], tempfile.mkdtemp()
e = bpy.context.scene.directworld
panneau.en_fond = lambda titre, travail, suite, rate=None: suite(travail())
mur = {(x, y, z): 'minecraft:white_concrete' for x in range(200, 210) for y in range(-60, -56) for z in range(200, 208) if x in (200, 209) or z == 200}
mur |= {(x, -61, z): 'minecraft:oak_planks' for x in range(200, 210) for z in range(200, 208)}
mur |= {(x, -56, z): 'minecraft:stone' for x in range(200, 210) for z in range(200, 208)}
plan('decor', [], mur)
for c in ('annuler piece', 'annuler decor', 'poser decor', 'exporter piece world 199 -61 199 210 -55 208'): cmd('directworld ' + c)
if os.path.exists(D + 'plans/piece.json'): os.remove(D + 'plans/piece.json')
for _ in range(40):      # le premier export demande son pack à CraftEngine
    if os.path.exists(S + 'plugins/CraftEngine/generated/resource_pack.zip'): break
    time.sleep(.5)
time.sleep(1)
e.nom = 'piece'; bpy.ops.directworld.ouvrir(); print(e.message); z = scene.Etat.zone
verif('zone ouverte avec le pack de CraftEngine', z is not None and not e.souci)
for m in z.catalogue.values(): print('  ', m['id'], '|', m['nom'], '|', m['modele'], m['surfaces'], m['cases'], {k: (v['contexte'], len(v.get('plus') or ())) for k, v in m['vues'].items()})
gris = [m['id'] for m in z.catalogue.values() for k, v in m['vues'].items() if not any(f[2] for f in scene.faces_placees(v))]
verif(f'chaque meuble a son aspect {gris}', not gris and all(m['vues'] for m in z.catalogue.values()))


def poser(id_, case, face, yaw=0, libre=False, d=(0, 0, 0)):
    n = regles.FACES[face][0]
    c = [case[i] - z.coin[i] + .5 for i in range(3)]
    ob = scene.creer(id_, z, c, yaw, libre=libre)
    scene.viser(ob, z, scene.vers_blender([c[i] - n[i] * .5 + (d[i] if not n[i] else 0) for i in range(3)]), scene.vers_blender(n))
    ob.rotation_euler[2] = -math.radians(yaw) if regles.FACES[face][1] is None else ob.rotation_euler[2]
    scene.ranger(ob, z)
    return ob


obs = [poser('default:bench', (203, -60, 203), 'up', 90), poser('default:wooden_chair', (206, -60, 203), 'up', 30, True, (.25, 0, -.125)),
       poser('default:candelabrum', (202, -58, 201), 'south'), poser('default:candelabrum', (201, -58, 204), 'east'), poser('default:flower_basket', (208, -58, 203), 'west'),
       poser('default:candelabrum', (205, -57, 204), 'down', 45), poser('default:showcase', (204, -60, 206), 'up', 180), poser('default:globe', (204, -59, 206), 'up', 45),
       poser('essai:double', (206, -60, 206), 'up', 0), poser('essai:double', (202, -60, 206), 'up', 270)]
pb = [(o.name, n) for o, _, n in scene.problemes(z) if n]
verif(f'aucun problème {pb}', not pb)
trop = poser('default:showcase', (203, -60, 204), 'up'); non = [n for o, _, n in scene.problemes(z) if n]; bpy.data.objects.remove(trop)
print('à côté du banc :', non)
bpy.ops.directworld.envoyer(); print(e.message)
s = cmd('directworld poser piece'); verif('le serveur pose tout', f'{len(obs)} meubles pos' in s and 'revoir' not in s)
cmd('directworld exporter retour world 199 -61 199 210 -55 208')


def coins(o): return np.array([scene.vers_jeu(o.matrix_world @ v.co) for v in o.data.vertices])


bpy.context.view_layer.update()
avant = {i: coins(o) for i, o in enumerate(obs)}; ids = [o.directworld.id for o in obs]
prises = {i: {tuple(c[k] + z.coin[k] for k in range(3)) for c in regles.barrieres(p, z.catalogue[p['id']])} for i, (o, p, _) in enumerate(scene.problemes(z))}
e.nom = 'retour'; bpy.ops.directworld.ouvrir(); bpy.context.view_layer.update(); r = scene.Etat.zone
la = [(o.name.rsplit('.', 1)[0] if o.name[-4] == '.' else o.name, coins(o)) for o in bpy.data.collections[scene.FIXES].objects]
for i, a in avant.items():
    ec = min((np.abs(a - b).max() for n, b in la if n == ids[i] and len(a) == len(b)), default=9)
    verif(f'{ids[i]} : au même endroit en jeu ({ec:.4f} bloc)', ec < .003)
vues = {tuple(c[k] + r.coin[k] for k in range(3)) for c in r.pleines}
verif(f'cases bloquées : comme dans Blender {vues ^ set().union(*prises.values())}', vues == set().union(*prises.values()))
# le serveur aussi voit ces cases : un meuble et un mur dedans sont refusés
b = next(iter(set(vues) - {tuple(m['case'][k] + r.coin[k] for k in range(3)) for m in r.fixes}))
plan('dedans', [M('default:globe', *b)]); s = cmd('directworld poser dedans', 'pos.s|prise'); verif('un meuble dans un autre est refusé', 'prise' in s)
plan('dedans', [], {b: 'minecraft:stone'}); s = cmd('directworld poser dedans', 'pos.s|refus'); print(b); cmd('directworld annuler dedans')
cmd('directworld exporter piece world 199 -61 199 210 -55 208')
e.nom = 'piece'; bpy.ops.directworld.ouvrir(); z = scene.Etat.zone
pb = [(o.name, n) for o, _, n in scene.problemes(z) if n]
verif(f'rouverte : {len(scene.meubles())} meubles, problèmes {pb}', len(scene.meubles()) == len(obs) and not pb)
if '-g' in sys.argv: sys.exit()
s = cmd('directworld annuler piece'); verif('tout est retiré', f'{len(obs)} meubles retir' in s)
cmd('directworld exporter retour world 199 -61 199 210 -55 208'); d = json.load(gzip.open(D + 'zones/retour.json.gz')); verif('plus rien', not d['meubles'])
cmd('directworld annuler decor')
