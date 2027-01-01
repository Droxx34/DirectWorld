"""Un meuble fait dans Blender → Oraxen ou CraftEngine → posé → relu dans Blender : BLENDER_USER_RESOURCES=<dossier temporaire> SERVEUR=<dossier> JEU=<client.jar> python 6_nouveau.py"""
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

P = bpy.context.preferences.addons['directworld'].preferences
P.distant, P.jeu, P.local = os.environ.get('DISTANT') or S + 'plugins', os.environ['JEU'], tempfile.mkdtemp()
e = bpy.context.scene.directworld
panneau.en_fond = lambda titre, travail, suite, rate=None: suite(travail())
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

M_ = {'violet': dict(couleur='#5c339e', grain=.05), 'noir': dict(couleur='#17171f', grain=.05), 'jaune': dict(couleur='#fac233', grain=.05),
      'gris': dict(couleur='#8c919e'), 'rouge': dict(couleur='#db3338', grain=.05), 'vert': dict(couleur='#40cc6b'), 'orange': dict(couleur='#e07b20'),
      'bois': dict(couleur='#9a6a3a', grain=.08),
      'ecran': dict(dessin=["nnnnnnnnnnnn", "nvvnnnnrrnnn", "nnvvnnrrnnnn", "nnnnnnnnnnnn", "nnnnbnnnnnnn", "nnnnnnnnbnnn", "nnnnjjnnnnnn", "nnnnnnnnnnnn"],
                    couleurs=dict(n='#0d1733', v='#4df299', r='#ff6680', b='#ffffff', j='#ffd94d')),
      'titre': dict(dessin=["jjjjjjjjjjjjjjjjj", "jrrrjrjjjrrrjrjrj", "jrjrjrjjjrjrjrjrj", "jrrrjrjjjrrrjrrrj", "jrjjjrjjjrjrjjrjj", "jrjjjrrrjrjrjjrjj", "jjjjjjjjjjjjjjjjj"], couleurs=dict(j='#fac233', r='#8c1f4d'))}
C = lambda de, a, m, **k: dict(de=de, a=a, matiere=m, **k)
ARCADE = [C((1, 2, 0), (15, 16, 14), 'violet'), C((0, 1, 0), (1, 15, 30), 'jaune'), C((15, 1, 0), (16, 15, 30), 'jaune'), C((1, 9, 14), (15, 16, 30), 'violet'),
          C((1, 7.7, 18), (15, 9, 27), 'noir', faces={'avant': 'ecran'}), C((1, 1, 14), (15, 9, 17), 'noir'), C((4, 4, 17), (5, 5, 20), 'gris', tour=(10, 0, 0)),
          C((3.5, 3.5, 20), (5.5, 5.5, 22), 'rouge'), C((8, 4, 17), (9.5, 5.5, 17.6), 'vert'), C((10.5, 4, 17), (12, 5.5, 17.6), 'jaune'),
          C((1, 4, 27), (15, 12, 31.5), 'jaune', faces={'avant': 'titre'}), C((5, 1.6, 5), (11, 2, 11), 'noir'), C((6, 1.4, 7), (7, 1.6, 9), 'orange'),
          C((9, 1.4, 7), (10, 1.6, 9), 'orange'), C((1, 1.5, 0), (15, 2, 2), 'noir')]
CANAPE = [C((0, 0, 3), (32, 16, 8), 'rouge'), C((0, 12, 8), (32, 16, 18), 'rouge', tour=(-8, 0, 0)), C((0, 0, 8), (3, 12, 13), 'bois'), C((29, 0, 8), (32, 12, 13), 'bois')]
MURAL = [C((0, 0, 0), (16, 6, 10), 'bois', faces={'avant': 'ecran'})]
LUSTRE = [C((7.5, 7.5, 6), (8.5, 8.5, 16), 'gris')] + [C((2, 7, 5), (14, 9, 6), 'jaune', tour=(12, 5, a)) for a in (0, 60, 120)]
GEANT = [C((0, 0, 0), (76, 20, 6), 'bois'), C((0, 0, 6), (6, 20, 70), 'bois'), C((70, 0, 6), (76, 20, 70), 'bois', tour=(0, 3, 0))]
l = [("Borne d'arcade", ARCADE, 'Salon', {}, (2, 0, 0), 0), ("Canapé d'essai", CANAPE, 'Salon', dict(clic='asseoir'), (6, 3, 0), 0),
     ("Coffre mural", MURAL, 'Rangement', dict(clic='coffre', rangees=2, pose='mur'), (0, 0, 0), 0),
     ("Lustre penché", LUSTRE, 'Éclairage', dict(clic='commande', commande='me CLIC_<player>', pose='plafond', solide=False), (-4, 0, 1), 0),
     ("Portique géant", GEANT, 'Extérieur', {}, (3, -8, 0), 3)]
ids, mods, avant = [], {}, {}
for nom, cubes, cat, r, lieu, tour in l:
    obs = atelier.fabriquer(nom, M_, cubes, cat, lieu, **r)
    n = obs[0].directworld_neuf; n.avant = tour
    bpy.context.view_layer.update(); m = nouveau.Mesure(bpy.context, obs, tour); panneau.NEUF['mesure'] = m
    f, mod = nouveau.construire(bpy.context, obs, n, n.taille(), '1.21.11')
    d = nouveau.decalage(m, n.taille(), n.pose)
    # chaque cube du modèle au même endroit que celui de Blender
    a = sorted(tuple(np.round(p + d, 3)) for c in m.cubes for p in np.unique(np.round(c.triangles[0].reshape(-1, 3), 4), axis=0))
    b = np.concatenate([p[0] for p in mod.faces()]); a = np.array(a)
    ec = max(np.abs(a - q).max(1).min() for q in b)
    v = nouveau.verifier(m, n.nom, n.taille(), '1.21.11')
    print(f['id'], n.taille(), 'x', mod.echelle, mod.densite, mod.image.shape, len(json.dumps(f)), 'o', [t for t, _ in v], f['sieges'])
    verif(f'modèle = Blender ({ec:.4f} bloc)', ec < .002 and all(g != 'non' for _, g in v))
    panneau.NEUF['cle'] = None
    bpy.ops.directworld.envoyer_neuf(); print(e.message); ids.append(f['id']); mods[f['id']] = mod
    im = mod.vignette(); i = bpy.data.images.new('v', 96, 96, alpha=True); i.pixels.foreach_set(im.ravel()); i.filepath_raw = f"/tmp/neuf_{f['id']}.png"; i.file_format = 'PNG'; i.save()

bpy.ops.mesh.primitive_uv_sphere_add(); s = bpy.context.object; s.directworld_neuf.nom = 'Boule'
verif('une boule est refusée', nouveau.verifier(nouveau.Mesure(bpy.context, [s], 0), 'Boule', [1, 1, 1])[0][1] == 'non'); bpy.data.objects.remove(s)

for i in ids: verif(f'{i} ajouté', 'Le pack se refait' in cmd(f'directworld ajouter {i}', r'Le pack se refait|refus', 25))
time.sleep(6)          # le pack s'écrit en fond
CE = os.path.isdir(S + 'plugins/CraftEngine') and not os.path.isdir(S + 'plugins/Oraxen')
plan('neuf', [M(ids[0], 2, -60, 30, 90), M(ids[1], 6, -60, 30, 180), M(ids[2], 10, -59, 31, 0, face='south'), M(ids[3], 14, -58, 30, 0, face='down'), M(ids[4], 20, -60, 30, 270)],
     {(10, -59, 30): 'minecraft:stone', (14, -57, 30): 'minecraft:stone'})
cmd('directworld annuler neuf'); s = cmd('directworld poser neuf'); verif('posés', '5 meubles pos' in s)
cmd('directworld exporter neuf_vu world 0 -61 22 26 -54 38')
e.nom = 'neuf_vu'; bpy.ops.directworld.ouvrir(); print(e.message); bpy.context.view_layer.update(); z = scene.Etat.zone
for o in bpy.data.collections[scene.FIXES].objects:
    id_ = o.name.split('.')[0]; f = next(m for m in z.fixes if m['id'] == id_)
    a = math.radians(-f['yaw']); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    attendu = np.concatenate([q[0] for q in mods[id_].faces()]) @ R.T + np.array(f['case']) + .5
    vu = np.array([scene.vers_jeu(o.matrix_world @ v.co) for v in o.data.vertices]); vu = vu.reshape(-1, 3)
    ec = max(np.abs(attendu - q).max(1).min() for q in vu)
    ec = min(ec, max(np.abs(attendu - np.array(z.coin) - q).max(1).min() for q in vu))
    verif(f'{id_} : le pack le montre au bon endroit ({ec:.4f} bloc)', ec < .003 and len(vu) >= 24)
r = panneau.classeur(); verif('catégories gardées', r.categorie(z.catalogue[ids[3]]) == 'Éclairage')
s = cmd(f'directworld retirer {ids[0]}', 'encore|Le remettre'); verif('retrait refusé tant que posé', 'encore' in s)

# le sol reste intact, à l'annulation aussi
cmd('directworld annuler neuf'); a, _ = zone('av')
plan('neuf', [M(ids[4], 10, -60, 10, y) for y in (0,)] + [M(ids[4], 10, -60, 0, 90), M(ids[1], 0, -60, 0, 270)] + ([] if CE else [M('agrandi', 0, -60, 10)]))
s = cmd('directworld poser neuf'); b, d = zone('ap')
if not CE: verif("un meuble agrandi dont les barrières tombent dans le sol est refusé", '3 meubles pos' in s and 'agrandi' in s)
verif('le sol ne bouge pas', all(b[c] == v for c, v in a.items() if c[1] < -60) and (len({tuple(c) for m in d['meubles'] for c in m.get('cases', ())}) if CE else sum(b[c] != v for c, v in a.items())) == 50 + 50 + 2)
cmd('directworld annuler neuf'); b, _ = zone('ap'); verif('tout est remis', a == b)
if '-r' in sys.argv:
    for i in ids: verif(f'{i} retiré', 'Le remettre' in cmd(f'directworld retirer {i}', r'Le remettre|refus|encore', 25))
