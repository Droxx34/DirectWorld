"""Plusieurs serveurs : reprise de l'accès d'avant la 0.11.0, liste, zone liée à son serveur, envoi au bon endroit, « En direct », retrait.
BLENDER_USER_RESOURCES=<dossier temporaire> SERVEUR=<serveur> SERVEUR2=<un autre> JEU=<client.jar> RCLONE=<rclone 1.75 ou plus> blender -b --factory-startup --python 14_serveurs.py
Les deux serveurs peuvent être éteints, avec une zone « arrivee » déjà exportée : leurs fichiers DirectWorld sont copiés, rien n'y est écrit."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender')]
sys.dont_write_bytecode = True
import bac_a_sable  # s'arrête si Blender n'est pas à l'écart
import bpy
import addon_utils

T = tempfile.mkdtemp()
os.environ['RCLONE_CONFIG'] = os.path.join(T, 'rclone.conf')         # jamais la vraie configuration
CONF = os.environ['RCLONE_CONFIG']
open(CONF, 'w').close()
A, B = os.path.join(T, 'a'), os.path.join(T, 'b')
for d, s in (A, 'SERVEUR'), (B, 'SERVEUR2'):
    shutil.copytree(os.path.join(os.environ[s], 'plugins', 'DirectWorld'), os.path.join(d, 'plugins', 'DirectWorld'))
    shutil.rmtree(os.path.join(d, 'plugins', 'DirectWorld', 'plans'), ignore_errors=True)
addon_utils.enable('directworld', default_set=True)
from directworld import atelier, direct, panneau, scene, sources

P, e, rate = bpy.context.preferences.addons['directworld'].preferences, bpy.context.scene.directworld, []


def verif(t, ok):
    rate.extend([] if ok else [t])
    print(('OK   ' if ok else 'RATÉ ') + t, flush=True)


def tout_de_suite(titre, travail, suite, rate=lambda non: None):
    try:
        suite(travail())
    except (OSError, ValueError, KeyError) as ex:
        panneau.dire(str(ex), True)
        rate(str(ex))


panneau.en_fond = tout_de_suite
op = bpy.ops.directworld
noms = lambda: [a.nom for a in P.serveurs]
cle = lambda nom: next(a.cle for a in P.serveurs if a.nom == nom)
conf = lambda: [l.strip()[1:-1] for l in open(CONF) if l.startswith('[')]
plan = lambda d: os.path.join(d, 'plugins', 'DirectWorld', 'plans', 'arrivee.json')

# réglages d'avant la 0.11.0
P.local = os.path.join(T, 'travail')
os.makedirs(P.local)
with open(os.path.join(P.local, 'categories.json'), 'w') as w:
    w.write('{}')
P.distant, P.jeu = os.path.join(A, 'plugins'), os.environ['JEU']
verif("l'ancien accès devient le premier de la liste", noms() == ['Mon serveur'] and P.serveurs[0].distant == os.path.join(A, 'plugins') and P.serveurs[0].jeu == os.environ['JEU'] and not P.distant)
verif('son dossier de travail ne change pas', panneau.ici('zones') == os.path.join(P.local, 'zones') and panneau.classeur().fichier == os.path.join(P.local, 'categories.json'))
panneau.reprendre()
verif('repris une seule fois', len(P.serveurs) == 1)
e.nom = 'arrivee'
verif('zone ouverte', op.ouvrir() == {'FINISHED'} and e.serveur == 'directworld' and scene.Etat.zone is not None)
sources_a = scene.Etat.zone.source
op.renommer_serveur(nom=' Serveur  de test ')
verif('renommé', noms() == ['Serveur de test'] and P.serveurs[0].cle == 'directworld')

# le deuxième, sur ce PC
op.relier(nom='serveur DE test', lieu='PC', dossier=B)
verif(f'nom déjà pris : {e.message}', len(P.serveurs) == 1 and e.souci)
op.relier(nom='', lieu='PC', dossier=B)
verif(f'sans nom : {e.message}', len(P.serveurs) == 1 and e.souci)
op.relier(nom='Essai', lieu='PC', dossier=os.path.join(T, 'rien'))
verif(f'dossier absent : {e.message}', len(P.serveurs) == 1 and e.souci)
op.relier(nom='Essai', lieu='PC', dossier=f'"{B}"')
verif('ajouté : dossier du serveur entre guillemets', noms() == ['Serveur de test', 'Essai'] and P.serveurs[1].distant == os.path.join(B, 'plugins'))
verif('choisi, avec son dossier à lui', P.choisi == 'directworld-essai' and panneau.ici('x', de=P.choisi) == os.path.join(P.local, 'serveurs', 'essai', 'x'))
verif('les zones montrées sont les siennes', set(panneau.NOMS) == {f[:-8] for f in os.listdir(os.path.join(B, 'plugins', 'DirectWorld', 'zones'))})
acces = P.serveurs[1]
acces.jeu = os.environ['JEU']

# la zone ouverte vient toujours du premier
z = scene.zone(bpy.context.scene)
scene.creer(next(iter(z.catalogue)), z, (4.5, 1.5, 4.5))
op.envoyer()
verif(f'la zone part sur son serveur : {e.message}', os.path.isfile(plan(A)) and not os.path.exists(plan(B)) and 'Serveur de test' in e.message)
verif('le catalogue montré est celui de la zone', panneau.ici() == P.local and panneau.zone_du_choisi() is None)
obs = atelier.fabriquer('Cube du deux', {'m': dict(couleur='#a02020')}, [dict(de=(3, 3, 0), a=(13, 13, 7), matiere='m')], 'Salon')
bpy.context.view_layer.update()
panneau.envoyer_neuf(bpy.context, obs)
neuf = lambda d: os.path.isfile(os.path.join(d, 'plugins', 'DirectWorld', 'nouveaux', 'cube_du_deux.json'))
verif(f'un nouveau meuble part sur le serveur choisi : {e.message}', neuf(B) and not neuf(A) and 'Essai' in e.message)
verif('sa catégorie est rangée chez lui', 'cube_du_deux' in panneau.classeur('directworld-essai').choix and 'cube_du_deux' not in panneau.classeur('directworld').choix)
verif('son arrivée est attendue là-bas', list(panneau.ATTENDUS) == [('cube_du_deux', 'directworld-essai')])
panneau.ATTENDUS.clear()

# « En direct »
d = os.path.join(P.local, 'direct')
os.makedirs(d, exist_ok=True)


def ecrire(nom, o):
    with open(os.path.join(d, nom), 'w', encoding='utf-8') as w:
        json.dump(o, w)
    os.utime(os.path.join(d, nom), (time.time() - 1,) * 2)
    for _ in range(4):
        direct.C['tour'] = 0
        panneau.suivre_direct(scene.zone(bpy.context.scene))
    with open(os.path.join(d, 'retour.json'), encoding='utf-8') as r:
        return json.load(r)


P.direct = True
ecrire('banc.json', {'nom': 'Banc', 'categorie': 'Salon', 'fini': True, 'matieres': {'b': {'couleur': '#9a6a3a'}}, 'cubes': [{'de': [1, 1, 0], 'a': [15, 9, 8], 'matiere': 'b'}]})
r = ecrire('envoyer.json', {'nom': 'Banc'})
verif(f"deux serveurs, Claude ne dit pas lequel : {r.get('raison')}", r['etat'] == 'erreur')
r = ecrire('envoyer.json', {'nom': 'Banc', 'serveur': 'Serveur de test'})
verif(f"Claude en vise un autre : {r.get('raison')}", r['etat'] == 'erreur')
r = ecrire('envoyer.json', {'nom': 'Banc', 'serveur': 'essai'})
verif(f'le bon : {r}', r['etat'] == 'envoye' and r['serveur'] == 'Essai')
direct.C['etat'] = 0
direct.C['tour'] = 0
panneau.suivre_direct(scene.zone(bpy.context.scene))
with open(os.path.join(d, 'etat.json'), encoding='utf-8') as f:
    r = json.load(f)
verif(f'etat.json : {r}', r['nom_serveur'] == 'Essai' and r['serveurs'] == noms() and r['minecraft'] is None)
panneau.annoncer()
with open(os.path.join(P.local, 'serveurs.json'), encoding='utf-8') as f:
    r = json.load(f)['serveurs']
verif('serveurs.json', [(s['nom'], s['choisi']) for s in r] == [('Serveur de test', False), ('Essai', True)])
P.direct = False

# la même zone, sur l'autre serveur
e.nom = 'arrivee'
op.ouvrir()
print(e.message)
verif(f'zone du deuxième : {sources_a} puis {scene.Etat.zone.source}', e.serveur == 'directworld-essai' and scene.Etat.zone.source != sources_a and panneau.ici() == os.path.join(P.local, 'serveurs', 'essai') + os.sep * panneau.ici().endswith(os.sep))
verif('son plugin est noté', acces.plugin == scene.Etat.zone.source)
op.choisir_serveur(cle='directworld')
verif('retour au premier : la zone reste au deuxième', P.choisi == 'directworld' and panneau.cle_zone() == 'directworld-essai')

# deux hébergeurs
ports, serveurs = [], []
for dossier in A, B:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        ports.append(s.getsockname()[1])
    serveurs.append(subprocess.Popen([os.environ['RCLONE'], '--config', os.devnull, '--cache-dir', os.path.join(dossier, 'cache'), 'serve', 'sftp', dossier, '--addr', f'127.0.0.1:{ports[-1]}', '--user', 'essai', '--pass', 'essai'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
time.sleep(1.5)
try:
    P.rclone = os.environ['RCLONE']
    loin = dict(lieu='LOIN', genre='SFTP', hote='127.0.0.1', utilisateur='essai')
    op.relier(nom='Survie', port=ports[1], mot_de_passe='non', **loin)
    verif(f'mauvais mot de passe : {e.message}', len(P.serveurs) == 2 and not conf() and panneau.REFUS['nom'] == 'Survie')
    op.relier(nom='Survie', port=ports[1], mot_de_passe='essai', **loin)
    verif(f'Survie : {e.message}', len(P.serveurs) == 3 and conf() == ['directworld-survie'] and P.serveurs[2].distant == 'directworld-survie:plugins' and P.serveurs[2].empreinte.startswith('SHA256:'))
    op.relier(cle='directworld', port=ports[0], mot_de_passe='essai', **loin)
    verif(f'le premier passe à distance : {e.message}', sorted(conf()) == ['directworld', 'directworld-survie'] and noms()[0] == 'Serveur de test' and P.serveurs[0].distant == 'directworld:plugins')
    op.relier(nom='Essai 2', port=ports[0], mot_de_passe='essai', **loin)
    verif('un quatrième ne touche pas aux autres', sorted(conf()) == ['directworld', 'directworld-essai-2', 'directworld-survie'])
    panneau.annoncer()
    os.symlink(P.local, os.path.join(T, 'DirectWorld'))
    inst = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'directworld', 'outils', 'installer.py')
    for nom, attendu in ('Survie', 'Serveur    : Survie'), ('Essai', '--serveur'), ('Inconnu', 'Il y a : Serveur de test, Essai, Survie'):
        r = subprocess.run([shutil.which('python3'), inst, '--distant', nom], capture_output=True, text=True, env={**os.environ, 'HOME': T, 'PATH': os.path.dirname(os.environ['RCLONE']) + ':' + os.environ['PATH']})
        verif(f'installer.py --distant {nom}', attendu in r.stdout + r.stderr or print(r.stdout, r.stderr))
    op.choisir_serveur(cle=cle('Survie'))
    os.remove(os.path.join(B, 'plugins', 'DirectWorld', 'nouveaux', 'cube_du_deux.json'))
    panneau.envoyer_neuf(bpy.context, atelier.collection('Cube du deux').objects[:])
    verif(f'envoi par SFTP : {e.message}', neuf(B) and not neuf(A))
    op.retirer_serveur()
    verif(f'retiré, avec son accès : {e.message}', noms() == ['Serveur de test', 'Essai', 'Essai 2'] and 'directworld-survie' not in conf() and neuf(B))
    op.choisir_serveur(cle='directworld-essai')
    op.relier(cle='directworld', nom='Serveur de test', lieu='PC', dossier=A)
    verif('le premier revient sur ce PC : son accès est effacé', conf() == ['directworld-essai-2'] and P.choisi == 'directworld')
finally:
    for s in serveurs:
        s.kill()
op.choisir_serveur(cle='directworld-essai')
op.retirer_serveur()
verif('la zone ouverte a perdu son serveur : rien ne part', op.envoyer() == {'CANCELLED'} and not os.path.exists(plan(B)))
print(e.message, '|', e.nom_serveur)
shutil.rmtree(T, ignore_errors=True)
print(f'{len(rate)} ratés : {rate}' if rate else 'TOUT OK')
sys.exit(bool(rate))
