"""Un hébergeur SFTP qui ne répond jamais aux commandes : lire, envoyer, et les accès réglés avant la 0.10.4. Il faut rclone 1.75 et paramiko.
python essai/13_sftp.py <rclone> [genre]   genre : muet (par défaut), refuse. Ne touche à aucun accès rclone de ce PC."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
import types

ICI = os.path.dirname(os.path.abspath(__file__))
exe, genre = os.path.abspath(sys.argv[1]), (sys.argv[2:] or ['muet'])[0]
T = tempfile.mkdtemp()
os.environ['RCLONE_CONFIG'] = os.path.join(T, 'rclone.conf')
os.environ['PATH'] = os.path.dirname(exe) + os.pathsep + os.environ['PATH']
open(os.environ['RCLONE_CONFIG'], 'w').close()
srv = os.path.join(T, 'srv')
os.makedirs(os.path.join(srv, 'plugins', 'DirectWorld', 'zones'))
with open(os.path.join(srv, 'plugins', 'DirectWorld', 'zones', 'salon.zip'), 'wb') as f:
    f.write(os.urandom(300000))
PORT = {'muet': 20221, 'refuse': 20222}[genre]
faux = subprocess.Popen([sys.executable, os.path.join(ICI, 'simulation', 'serveur_sftp_muet.py'), srv, str(PORT), genre], stdout=open(os.path.join(T, 'journal'), 'w'), stderr=subprocess.DEVNULL)
p = types.ModuleType('dw')
p.__path__ = [os.path.join(ICI, '..', 'blender', 'directworld')]
sys.modules['dw'] = p
l = types.ModuleType('dw.langue')
l.tr = lambda t, *a: t.format(*a)
sys.modules['dw.langue'] = l
m = importlib.util.spec_from_file_location('dw.sources', os.path.join(p.__path__[0], 'sources.py'))
sources = importlib.util.module_from_spec(m)
m.loader.exec_module(sources)
rates = 0


def ok(quoi, f):
    global rates
    t = time.time()
    try:
        vu = f()
    except Exception as e:
        vu, quoi = False, f'{quoi} : {type(e).__name__} {e}'
    rates += not vu
    print('OK  ' if vu else 'RATÉ', f'{time.time() - t:5.1f} s', quoi, flush=True)


def rc(*a):
    return subprocess.run([exe, *a], capture_output=True, text=True, check=True).stdout


def aller_retour():
    s = sources.Serveur(exe, 'directworld:plugins', T)
    ici = os.path.join(T, 'recu.zip')
    s.prendre('DirectWorld/zones/salon.zip', ici)
    s.envoyer(ici, 'DirectWorld/plans/salon.zip')
    return open(ici, 'rb').read() == open(os.path.join(srv, 'plugins', 'DirectWorld', 'plans', 'salon.zip'), 'rb').read()


def installeur(*a):
    r = subprocess.run([sys.executable, os.path.join(ICI, '..', 'skills', 'directworld', 'outils', 'installer.py'), '--distant', 'directworld', *a], capture_output=True, text=True, timeout=60)
    print('   ', r.stdout.replace('\n', '\n     '), r.stderr[-300:])
    return r.returncode == 0


try:
    time.sleep(1.5)
    relie = lambda **k: sources.relier(exe, 'directworld', 'SFTP', '127.0.0.1', PORT, 'essai', 'essai', **k)
    lire = lambda: sources.Serveur(exe, 'directworld:plugins', T).liste('zones') == ['salon.zip']
    ok('relier', lambda: relie()[0] == 'directworld:plugins')
    ok('accès neuf sans shell', lambda: 'shell_type = none' in rc('config', 'show', 'directworld'))
    ok('lire les zones', lire)
    ok('prendre, envoyer, relire', aller_retour)
    rc('config', 'update', 'directworld', 'shell_type=', '--non-interactive')
    ok('accès de la 0.10.3, sans shell_type', lambda: 'shell_type = none' not in rc('config', 'show', 'directworld'))
    ok('   il lit, sans refaire « Relier »', lire)
    ok('   prendre, envoyer, relire', aller_retour)
    rc('config', 'update', 'directworld', 'host_keys=', '--non-interactive')
    ok("   l'identité d'un très vieil accès est retenue", lambda: sources.Serveur(exe, 'directworld:plugins', T).empreinte().startswith('SHA256:'))
    ok('relier à nouveau', lambda: relie()[0] == 'directworld:plugins')
    rc('config', 'update', 'directworld', 'shell_type=', '--non-interactive')
    for x in ('WorldEdit-7.jar', 'CraftEngine-1.jar'):
        open(os.path.join(srv, 'plugins', x), 'w').close()
    ok('installer.py --distant', installeur)
    ok('installer.py --deposer', lambda: installeur('--deposer'))
    ok('aucune commande reçue par le serveur', lambda: 'commande' not in open(os.path.join(T, 'journal')).read())
finally:
    faux.kill()
    shutil.rmtree(T, ignore_errors=True)
print('TOUT OK' if not rates else f'{rates} RATÉ')
sys.exit(bool(rates))
