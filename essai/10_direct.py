"""« En direct » : Claude écrit un meuble dans un fichier, Blender le construit, le retouche et l'envoie. Sans fenêtre, donc sans Ctrl + Z.
BLENDER_USER_RESOURCES=<dossier temporaire> SERVEUR=<dossier> blender -b --factory-startup --python 10_direct.py ; puis joueur/recevoir.js, serveur allumé (le robot doit être là avant l'envoi : -e l'attend)."""
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
S = os.environ['SERVEUR'].rstrip('/') + '/'
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
sys.dont_write_bytecode = True
import bac_a_sable  # s'arrête si Blender n'est pas à l'écart
import bpy
import addon_utils

addon_utils.enable('directworld', default_set=True)
from directworld import atelier, direct, panneau

P, D = bpy.context.preferences.addons['directworld'].preferences, tempfile.mkdtemp()
P.distant, P.local, P.direct = S + 'plugins', D, True
d, rate = os.path.join(D, 'direct'), []
os.makedirs(d)


def verif(t, ok):
    rate.extend([] if ok else [t])
    print(('OK   ' if ok else 'RATÉ ') + t)


def passe(n=1, **plus):
    """Une seconde de Blender, à la main : les minuteries ne tournent pas sans fenêtre."""
    for _ in range(n):
        direct.C['tour'] = 0
        r = panneau.suivre_direct(None)
    return r


def ecrire(nom, o, attendre=True):
    with open(os.path.join(d, nom), 'w', encoding='utf-8') as w:
        w.write(o if isinstance(o, str) else json.dumps(o))
    vieux = time.time() - 1
    os.utime(os.path.join(d, nom), (vieux, vieux + len(json.dumps(o)) % 97 / 200))


def retour():
    with open(os.path.join(d, 'retour.json'), encoding='utf-8') as r:
        return json.load(r)


def objets(nom):
    c = atelier.collection(nom)
    return {o.name: tuple(round(v, 3) for v in o.location) for o in c.objects} if c else {}


TABOURET = {'nom': 'Tabouret direct', 'categorie': 'Salon', 'reglages': {'clic': 'asseoir'}, 'fini': False,
            'matieres': {'bois': {'couleur': '#9a6a3a', 'grain': .08}, 'tissu': {'dessin': ['rR', 'Rr'], 'couleurs': {'r': '#a02020', 'R': '#c03030'}}},
            'cubes': [{'de': [x, y, 0], 'a': [x + 2, y + 2, 7], 'matiere': 'bois'} for x in (4, 10) for y in (4, 10)]}
avant = {o.name for o in bpy.data.objects}
ecrire('tabouret.json', TABOURET)
passe()
verif('un élément à la fois', len(objets('Tabouret direct')) == 1)
passe(3)
verif('la suite est attendue', len(objets('Tabouret direct')) == 4 and not direct.C['c'].fini)
passe()
TABOURET['cubes'].append({'de': [3, 3, 7], 'a': [13, 13, 9], 'matiere': 'bois', 'faces': {'dessus': 'tissu'}})
TABOURET['fini'] = True
premiers = objets('Tabouret direct')
ecrire('tabouret.json', TABOURET)
passe()
verif('les premiers ne sont pas refaits', direct.C['c'].total == 1 and premiers.items() <= objets('Tabouret direct').items())
passe()
r = retour()
verif(f"construit et contrôlé {r}", r['etat'] == 'construit' and r['envoyable'] and r['elements'] == 5 and os.path.getsize(r['image']) > 3000)
verif('à côté de la scène, sans y toucher', avant <= {o.name for o in bpy.data.objects} and min(v[0] for v in objets('Tabouret direct').values()) > 1)
with open(os.path.join(d, 'etat.json')) as f:
    verif("etat.json : Blender écoute", json.load(f)['actif'] is True)

# la personne déplace tout et change un réglage, puis Claude retouche
for o in atelier.collection('Tabouret direct').objects:
    o.location.x += 2
e = bpy.data.objects['Tabouret direct 1'].directworld_neuf
e.solide = False
la = objets('Tabouret direct')
TABOURET['matieres']['bois']['couleur'] = '#4a2a1a'
ecrire('tabouret.json', TABOURET)
passe(7)
verif('« plus foncé » : au même endroit, réglages gardés', objets('Tabouret direct') == la and not next(
    o for o in atelier.collection('Tabouret direct').objects if o.directworld_neuf.nom).directworld_neuf.solide and retour()['refaits'] == 5)
verif('anciennes matières effacées', len([m for m in bpy.data.materials if 'Tabouret direct' in m.name]) == 2)

# retrouvé après un redémarrage de Blender : rien n'est refait pour rien
direct.oublier()
TABOURET['cubes'][0]['a'][2] = 6
ecrire('tabouret.json', TABOURET)
passe(3)
verif('un seul élément change', retour()['refaits'] == 1 and objets('Tabouret direct').keys() == la.keys())

# beaucoup de matières, comme un meuble où chaque pièce a son dessin
gros = {'nom': 'Gros', 'matieres': {f'm{i}': {'dessin': ['ab', 'ba'], 'couleurs': {'a': f'#{i * 99:06x}', 'b': '#aa8844'}} for i in range(174)},
        'cubes': [{'de': [i % 16 * 2, i // 16 * 2, 0], 'a': [i % 16 * 2 + 1.5, i // 16 * 2 + 1.5, 3], 'matiere': f'm{i}'} for i in range(174)]}
ecrire('gros.json', gros)
passe(176)
verif('174 matières acceptées', retour()['etat'] == 'construit' and retour()['elements'] == 174)
direct.C['c'] = None
ecrire('tabouret.json', TABOURET)
passe(3)

# ce qui ne va pas est refusé, la scène ne bouge pas
bon = {'nom': 'X', 'matieres': {'b': {'couleur': '#ffffff'}}, 'cubes': [{'de': [0, 0, 0], 'a': [1, 1, 1], 'matiere': 'b'}]}
la = {o.name for o in bpy.data.objects}
for i, (non, c) in enumerate([
        ('coupé', '{"nom": "X", "cub'), ('liste', []), ('sans nom', bon | {'nom': ' '}), ('code', bon | {'script': 'import os'}), ('matière', bon | {'cubes': [{'de': [0, 0, 0], 'a': [1, 1, 1], 'matiere': 'z'}]}),
        ('infini', json.dumps(bon).replace('[1, 1, 1]', '[1, 1, Infinity]')), ('trop de cubes', bon | {'cubes': bon['cubes'] * 513}), ('loin', bon | {'cubes': [{'de': [0, 0, 0], 'a': [1, 1, 9999], 'matiere': 'b'}]}),
        ('trop de matières', bon | {'matieres': {f'm{i}': {'couleur': '#ffffff'} for i in range(513)}}), ('boule énorme', bon | {'cubes': [bon['cubes'][0] | {'forme': 'boule', 'pas': 5000}]}), ('réglage', bon | {'reglages': {'clic': 'console'}}), ('couleur', bon | {'matieres': {'b': {'couleur': 'rouge'}}}),
        ('liste en matière', bon | {'cubes': [bon['cubes'][0] | {'matiere': ['b']}]}), ('liste en réglage', bon | {'reglages': {'clic': ['rien']}}), ('catégorie', bon | {'categorie': ['Salon']}), ('profond', '[' * 100000), ('trop gros', ' ' * 1_000_001)]):
    ecrire(f'mauvais{i}.json', c)
    passe()
    r = retour()
    verif(f"refusé : {non} ({r.get('raison', '')[:70]})", r['etat'] == 'refuse' and r['fichier'] == f'mauvais{i}.json' and la == {o.name for o in bpy.data.objects})

# envoyer : seulement le meuble construit, seulement sur demande
for f in os.listdir(d):
    if f.startswith('mauvais'):
        os.remove(os.path.join(d, f))
panneau.en_fond = lambda titre, travail, suite, rate=None: suite(travail())
ecrire('envoyer.json', {'nom': 'Autre'})
passe()
verif('un autre nom est refusé', retour()['etat'] == 'erreur')
f = S + 'plugins/DirectWorld/nouveaux/tabouret_direct.json'
if os.path.exists(f):
    os.remove(f)
if '-e' in sys.argv:
    print('PRÊT', flush=True)
    sys.stdin.readline()
ecrire('envoyer.json', {'nom': 'Tabouret direct'})
passe()
verif(f'envoyé {retour()}', retour()['etat'] == 'envoye' and os.path.isfile(f) and not os.path.exists(os.path.join(d, 'envoyer.json')))
os.remove(f)
P.confirmer = True
ecrire('envoyer.json', {'nom': 'Tabouret direct'})
passe()
verif('« demander avant » : rien ne part tout seul', retour()['etat'] == 'attend' and not os.path.exists(f))
bpy.ops.directworld.direct_geste(quoi='refuser')
passe()
verif('refusé dans Blender', retour()['etat'] == 'pas_envoye' and not os.path.exists(f))
ecrire('envoyer.json', {'nom': 'Tabouret direct'})
passe()
bpy.ops.directworld.direct_geste(quoi='envoyer')
verif('accepté dans Blender', retour()['etat'] == 'envoye' and os.path.exists(f))
f = os.path.join(bpy.utils.user_resource('CONFIG'), 'userpref.blend')
if os.path.exists(f):
    os.remove(f)
bpy.ops.directworld.direct()
verif(f'réglages de Blender : {"jamais touchés avec --factory-startup" if bpy.app.factory_startup else "gardés"}', os.path.exists(f) != bpy.app.factory_startup)
with open(os.path.join(d, 'etat.json')) as r:
    verif('éteint', json.load(r)['actif'] is False)
sys.exit(f'{len(rate)} ratés' if rate else 0)
