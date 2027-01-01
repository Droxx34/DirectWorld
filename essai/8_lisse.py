"""Meubles lisses (Minecraft 26.1 et plus), de Blender au serveur, puis relus dans Blender : BLENDER_USER_RESOURCES=<dossier temporaire> SERVEUR=<dossier> JEU=<client.jar> python 8_lisse.py [-r]"""
import tempfile
from outils import *
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
sys.dont_write_bytecode = True
import bac_a_sable  # s'arrête si Blender n'est pas à l'écart
import bpy
import addon_utils
addon_utils.enable('directworld', default_set=True)
from directworld import atelier, nouveau, panneau, scene

V = os.environ.get('VERSION', '26.2')
P = bpy.context.preferences.addons['directworld'].preferences
P.distant, P.jeu, P.local = os.environ.get('DISTANT') or S + 'plugins', os.environ['JEU'], tempfile.mkdtemp()
e = bpy.context.scene.directworld
panneau.en_fond = lambda titre, travail, suite, rate=None: suite(travail())
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
scene.zone = lambda s, vraie=scene.zone: vraie(s) or type('Z', (), dict(minecraft='26.2'))()                 # comme si une zone du serveur était ouverte
C = lambda de, a, m, **k: dict(de=de, a=a, matiere=m, **k)
M_ = {'bleu': dict(couleur='#3a7f9f'), 'fonce': dict(couleur='#2c6680'), 'jaune': dict(couleur='#f0b43c'), 'bois': dict(couleur='#6b4426', grain=.08), 'rouge': dict(couleur='#c8643c')}
CANAPE = ([C((2, 1, 3), (46, 14, 7), 'fonce', arrondi=1.2)] + [C((x, .5, 6.5), (x + 13.9, 11.5, 10.5), 'bleu', arrondi=1.7) for x in (3, 17, 31.1)]
          + [C((x, 10.5, 9), (x + 13.7, 14.5, 19.5), 'bleu', arrondi=1.9, tour=(-10, 0, 0)) for x in (3.1, 17.1, 31.2)]
          + [C((x, .2, 2.4), (x + 4.4, 15.5, 14), 'bleu', arrondi=2.1) for x in (0, 43.6)] + [C((x, y, 0), (x + 2, y + 2, 3), 'bois') for x in (3, 43) for y in (1, 12)])
LAMPE = [C((4, 4, 0), (12, 12, 1), 'bois', forme='cylindre'), C((7.4, 7.4, 1), (8.6, 8.6, 9), 'bois', forme='cylindre', pas=8), C((3, 3, 8), (13, 13, 15), 'jaune', forme='boule')]
SUSPENSION = [C((3, 3, 6), (13, 13, 15), 'rouge', forme='boule'), C((7.6, 7.6, 14), (8.4, 8.4, 16), 'bois')]
ids, mods = [], {}
for nom, cubes, r, lieu in (("Canapé lisse", CANAPE, dict(clic='asseoir'), (0, 0, 0)), ("Lampe ronde", LAMPE, dict(clic='commande', commande='me CLIC_<player>'), (5, 0, 0)),
                            ("Suspension ronde", SUSPENSION, dict(pose='plafond', solide=False), (8, 0, 0))):
    obs = atelier.fabriquer(nom, M_, cubes, 'Salon', lieu, **r)
    bpy.context.view_layer.update(); n = obs[0].directworld_neuf; m = nouveau.Mesure(bpy.context, obs, 0); panneau.NEUF['mesure'] = m
    if not ids: verif('refusé avant 26.1', any(g == 'non' for _, g in nouveau.verifier(m, nom, n.taille(), '1.21.11')))
    if V != '26.2': nouveau.lisse_connu = lambda v: True                 # un vieux serveur : c'est lui qui doit refuser
    f, mod = nouveau.construire(bpy.context, obs, n, n.taille(), V)
    d = nouveau.decalage(m, n.taille(), n.pose)
    dessines = np.concatenate([np.array([(q[2] + q[3], q[2]) + ((q[2] + q[3] + q[4],) if q[0] == 'carre' else (q[2] + q[4],)) for q in mod.lisse]).reshape(-1, 3) @ nouveau.DEMI + mod.deplacement]
                              + [np.array([a[0] for a in mod.faces_cubes()]).reshape(-1, 3)] * bool(mod.elements))
    dg = bpy.context.evaluated_depsgraph_get(); vrais = np.array([scene.vers_jeu(o.matrix_world @ v.co) for o in obs for v in o.evaluated_get(dg).data.vertices]) + d
    ec = max(np.abs(dessines - q).max(1).min() for q in vrais)
    print(f['id'], n.taille(), len(m.cubes), 'cubes', len(f['lisse']), 'faces', len(json.dumps(f)) // 1024, 'Ko', nouveau.verifier(m, nom, n.taille(), V), f['sieges'], mod.unies)
    verif(f'{nom} : mêmes points que Blender ({ec:.4f} bloc)', ec < .002)
    print(atelier.regarder(f"/tmp/lisse_{f['id']}.png", obs, V))
    panneau.NEUF['cle'] = None
    bpy.ops.directworld.envoyer_neuf(); print(e.message); ids.append(f['id']); mods[f['id']] = mod
if V != '26.2':
    verif('refusé par le serveur', '26.1' in cmd(f'directworld ajouter {ids[0]}', r'Le pack se refait|refus|26\.1', 25)); sys.exit()
for i in ids: verif(f'{i} ajouté', 'Le pack se refait' in cmd(f'directworld ajouter {i}', r'Le pack se refait|refus|pas pu', 25))
time.sleep(8)
plan('lisse', [M(ids[0], 2, -60, 40, 90), M(ids[1], 7, -60, 40, 45), M(ids[2], 11, -58, 40, 0, face='down')], {(11, -57, 40): 'minecraft:stone'})
cmd('directworld annuler lisse'); verif('posés', '3 meubles pos' in cmd('directworld poser lisse'))
cmd('directworld exporter lisse_vu world 0 -61 34 16 -54 46')
e.nom = 'lisse_vu'; bpy.ops.directworld.ouvrir(); print(e.message); bpy.context.view_layer.update(); z = scene.Etat.zone
for o in bpy.data.collections[scene.FIXES].objects:
    id_ = o.name.split('.')[0]; f = next(m for m in z.fixes if m['id'] == id_)
    a = math.radians(-f['yaw']); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    attendu = np.concatenate([q[0] for q in mods[id_].faces()]) @ R.T + np.array(f['case']) + .5
    vu = np.array([scene.vers_jeu(o.matrix_world @ v.co) for v in o.data.vertices]).reshape(-1, 3)
    ec = min(max(np.abs(attendu - q - k).max(1).min() for q in vu) for k in (0, np.array(z.coin)))
    verif(f'{id_} : le pack le montre au bon endroit ({ec:.4f} bloc, {len(vu)} points)', ec < .003 and len(vu) > 100)
if '-g' not in sys.argv: cmd('directworld annuler lisse')
if '-r' in sys.argv:
    for i in ids: verif(f'{i} retiré', 'Le remettre' in cmd(f'directworld retirer {i}', r'Le remettre|refus|encore', 25))
