"""Blender → serveur → Blender, sans fenêtre : BLENDER_USER_RESOURCES=<dossier temporaire> SERVEUR=<dossier> JEU=<client.jar> python 5_blender.py (avec le module « bpy » de PyPI)."""
import shutil, tempfile
from outils import *
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
sys.dont_write_bytecode = True
import bac_a_sable  # s'arrête si Blender n'est pas à l'écart
import bpy
import addon_utils
addon_utils.enable('directworld', default_set=True)
from directworld import panneau, regles, scene, tri

P = bpy.context.preferences.addons['directworld'].preferences
P.distant, P.jeu, P.local = os.environ.get('DISTANT') or S + 'plugins', os.environ['JEU'], tempfile.mkdtemp()
e = bpy.context.scene.directworld
panneau.en_fond = lambda titre, travail, suite, rate=None: suite(travail())      # sans fenêtre, les minuteries ne tournent pas

# décor : une pièce avec un meuble déjà là
mur = {(x, y, z): 'minecraft:white_concrete' for x in range(200, 210) for y in range(-60, -56) for z in range(200, 208) if x in (200, 209) or z == 200}
mur |= {(x, -61, z): 'minecraft:oak_planks' for x in range(200, 210) for z in range(200, 208)}
mur |= {(x, -56, z): 'minecraft:stone_slab[type=top]' if x > 206 else 'minecraft:stone' for x in range(200, 210) for z in range(200, 208)}
mur |= {(204, -59, 200): 'minecraft:glass', (205, -59, 200): 'minecraft:glass'}
plan('decor', [M('chair', 208, -60, 206, 225), M('table', 203, -60, 206)], mur)
for c in ('annuler piece', 'annuler decor', 'poser decor', 'exporter piece world 199 -61 199 210 -55 208'): cmd('directworld ' + c)
if os.path.exists(D + 'plans/piece.json'): os.remove(D + 'plans/piece.json')

bpy.ops.directworld.actualiser(); verif('zones listées', 'piece' in panneau.NOMS)
e.nom = 'piece'; bpy.ops.directworld.ouvrir(); print(e.message)
z = scene.Etat.zone
verif('zone ouverte, pack pris sur le serveur', z is not None and not e.souci and len(z.fixes) == 2)


def poser(id_, case, face, yaw=0, libre=False, d=(0, 0, 0)):
    """Comme à la souris : on vise le milieu de la face qui porte le meuble."""
    n = regles.FACES[face][0]
    c = [case[i] - z.coin[i] + .5 for i in range(3)]
    ob = scene.creer(id_, z, c, yaw, libre=libre)
    scene.viser(ob, z, scene.vers_blender([c[i] - n[i] * .5 + (d[i] if not n[i] else 0) for i in range(3)]), scene.vers_blender(n))
    ob.rotation_euler[2] = -math.radians(yaw) if regles.FACES[face][1] is None else ob.rotation_euler[2]
    scene.ranger(ob, z)
    return ob


obs = [poser('cart', (202, -60, 203), 'up', 90), poser('chair', (206, -60, 203), 'up', 30, True, (.25, 0, -.125)), poser('shelf', (202, -58, 201), 'south'),
       poser('d_mur', (201, -60, 204), 'east'), poser('d_partout', (208, -58, 203), 'west'), poser('d_lustre', (205, -57, 204), 'down', 45),
       poser('d_libre', (206, -60, 201), 'south'), poser('cadre', (204, -60, 206), 'up', 135), poser('coach', (206, -60, 207), 'up', 0)]
pb = [(o.name, n) for o, _, n in scene.problemes(z) if n]
verif(f'aucun problème {pb}', not pb)
trop = poser('cart', (202, -60, 203), 'up'); non = [n for o, _, n in scene.problemes(z) if n]; bpy.data.objects.remove(trop)
verif(f'place prise vue {non}', len(non) == 1)
bpy.ops.directworld.envoyer(); print(e.message)
s = cmd('directworld poser piece'); verif('le serveur pose tout', f'{len(obs)} meubles pos' in s and 'revoir' not in s)
cmd('directworld exporter retour world 199 -61 199 210 -55 208')


def coins(o):
    return np.array([scene.vers_jeu(o.matrix_world @ v.co) for v in o.data.vertices])


bpy.context.view_layer.update()
avant = {i: coins(o) for i, o in enumerate(obs)}; ids = [o.directworld.id for o in obs]
e.nom = 'retour'; bpy.ops.directworld.ouvrir(); bpy.context.view_layer.update()
la = [(o.name.split('.')[0], coins(o)) for o in bpy.data.collections[scene.FIXES].objects]
for n, b in la[:3] if '-v' in sys.argv else (): print(n, b[:4].tolist(), [a[:4].tolist() for i, a in avant.items() if ids[i] == n])
for i, a in avant.items():
    ec = min((np.abs(a - b).max() for n, b in la if n == ids[i] and len(a) == len(b)), default=9)
    verif(f'{ids[i]} : au même endroit en jeu ({ec:.4f} bloc)', ec < .003)
# rouvrir la zone : le plan revient, ses cases sont libres
cmd('directworld exporter piece world 199 -61 199 210 -55 208')
e.nom = 'piece'; bpy.ops.directworld.ouvrir(); print(e.message); z = scene.Etat.zone
pb = [(o.name, n) for o, _, n in scene.problemes(z) if n]
verif(f'rouverte : {len(scene.meubles())} meubles, problèmes {pb}', len(scene.meubles()) == len(obs) and not pb)

# tri
l = panneau.a_trier(z); print('à trier :', [m['id'] for m in l], '· coût', tri.cout(len(l)))
bpy.ops.directworld.trier(); T = panneau.ici('tri')
print(open(os.path.join(T, 'demande.md'), encoding='utf-8').read()[-500:]); print(panneau.DEMANDE['texte'])
shutil.copy(os.path.join(T, 'planche_1.png'), '/tmp/planche_1.png')
json.dump({l[0]['id']: 'Salon', l[1]['id']: 'N importe quoi', 'cart': 'Bureau'}, open(os.path.join(T, 'reponse.json'), 'w'))
os.utime(os.path.join(T, 'reponse.json'), (1, 1)); n = len(l); panneau.lire_reponse(); print(e.message)
r = panneau.classeur()
verif('réponse appliquée, le reste ignoré', len(panneau.a_trier(z)) == n - 1 and 'cart' not in r.choix)
e.choisi = l[0]['id']; e.rangement = 'C2'; r2 = tri.Rangement(r.fichier)
verif('correction à la main gardée sur le disque', r2.choix[l[0]['id']] == [tri.CATEGORIES[2], 'main'])
r2.reponse(json.dumps({l[0]['id']: 'Salon'}), [l[0]['id']]); verif('la main gagne sur Claude', r2.choix[l[0]['id']][1] == 'main')
bpy.ops.wm.save_as_mainfile(filepath='/tmp/essai.blend')
cmd('directworld annuler piece'); cmd('directworld annuler decor')
