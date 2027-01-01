"""Installer DirectWorld sur ce PC. Sans option : regarde et dit ce qui manque, sans rien changer.

python installer.py [--fichiers [dossier]] [--code <dossier>] [--serveur <dossier>] [--blender [programme]] [--plugin] [--worldedit] [--craftengine] [--oraxen [jar]] [--minecraft <version>]
  --fichiers : range dans Téléchargements (ou <dossier>) le jar du plugin et le zip du module, à donner à la personne
  --code    : copie le code dans <dossier>, prêt à compiler
  --blender : installe le module dans Blender (4.2 au moins, fermé)
  --plugin  : dépose le jar dans <dossier>/plugins ; l'ancien est gardé à côté, hors du dossier plugins
  --worldedit : s'il manque, prend sur Modrinth la version faite pour ce serveur et la vérifie (gratuit)
  --craftengine : pareil pour CraftEngine, seulement s'il n'y a aucun plugin de meubles (gratuit)
  --oraxen  : dépose l'Oraxen que la personne a acheté ; sans jar, le cherche dans Téléchargements. Ne le télécharge jamais
  --distant <accès> : à distance, par l'accès rclone que la personne a réglé dans Blender (« directworld »). Montre ce qui manque, sans rien changer ;
              avec --deposer, met WorldEdit, CraftEngine et DirectWorld dans « plugins » et relit chaque fichier. N'affiche jamais l'accès lui-même
Sans accès : --worldedit --craftengine --minecraft 1.21.11 les range dans Téléchargements, à déposer ensuite chez l'hébergeur."""
import argparse
import base64
import filecmp
import glob
import hashlib
import io
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)                                     # sans « .. » : sous Windows, un chemin ne doit pas dépasser 260 caractères
PRET = os.path.join(RACINE, 'pret')
SOURCE = os.path.join(RACINE, 'source')
if not os.path.isdir(SOURCE):                                     # pris directement sur GitHub : le code est à la racine du dépôt
    SOURCE = os.path.dirname(os.path.dirname(RACINE))
MEUBLES = {'Oraxen', 'CraftEngine', 'Nexo', 'ItemsAdder'}
WORLDEDIT = 'worldedit', 'WorldEdit', 'https://enginehub.org/worldedit'
CRAFTENGINE = 'craftengine', 'CraftEngine', 'https://modrinth.com/plugin/craftengine', '26.12.3'


def lancer(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL, timeout=180, **k)


def numero(t):
    return tuple(map(int, re.findall(r'\d+', t)[:3]))


def blenders():
    """[(version, programme)], le plus récent d'abord."""
    l = [shutil.which('blender'), '/Applications/Blender.app/Contents/MacOS/Blender', os.path.expanduser('~/Applications/Blender.app/Contents/MacOS/Blender')]
    for v in ('ProgramFiles', 'ProgramFiles(x86)'):
        if os.environ.get(v):
            l += glob.glob(os.path.join(os.environ[v], 'Blender Foundation', 'Blender *', 'blender.exe'))
            l += glob.glob(os.path.join(os.environ[v], 'Steam', 'steamapps', 'common', 'Blender', 'blender.exe'))
    out = []
    for f in dict.fromkeys(f for f in l if f and os.path.isfile(f)):
        m = re.search(r'Blender (\d+\.\d+(?:\.\d+)?)', lancer(f, '--version').stdout)
        if m:
            out.append((m.group(1), f))
    return sorted(out, key=lambda a: numero(a[0]), reverse=True)


def jar(ou):
    """Refait le jar du plugin dans « ou » : le skill le garde en texte, car Claude refuse un skill qui contient une archive."""
    l = glob.glob(os.path.join(PRET, 'DirectWorld-*.jar.txt'))
    if len(l) != 1:
        sys.exit('DirectWorld-*.jar.txt : introuvable dans « pret »')
    return detexte(l[0], os.path.join(ou, os.path.basename(l[0])[:-4]))


def detexte(f, vers):
    with open(f, 'rb') as e, open(vers, 'wb') as s:
        base64.decode(e, s)
    return vers


def zip_module(ou):
    d = os.path.join(SOURCE, 'blender', 'directworld')
    with open(os.path.join(d, 'blender_manifest.toml'), encoding='utf-8') as f:
        nom = os.path.join(ou, 'directworld-' + re.search(r'^version = "(.+)"', f.read(), re.M).group(1) + '.zip')
    with zipfile.ZipFile(nom, 'w', zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for n in sorted(os.listdir(d)):
            if n.endswith(('.py', '.toml')):
                z.write(os.path.join(d, n), n)
    return nom


def code(d):
    if os.path.exists(d):
        sys.exit(f'{d} existe déjà : choisis un dossier neuf')
    shutil.copytree(SOURCE, d, ignore=shutil.ignore_patterns('.git', 'build', '.gradle', 'skills', '*.jar'))
    f = os.path.join(d, 'gradle', 'wrapper', 'gradle-wrapper.jar')
    detexte(f + '.txt', f)
    os.remove(f + '.txt')
    print('Code prêt dans', d)


def ouvert():
    """Blender est-il ouvert ? Il réécrirait ses réglages en se fermant. Ne compte pas celui qui lance ce script, faute de Python."""
    try:
        if os.name == 'nt':
            pids = re.findall(r'^"[^"]*","(\d+)"', lancer('tasklist', '/FI', 'IMAGENAME eq blender.exe', '/FO', 'CSV', '/NH').stdout, re.M)
        else:
            pids = lancer('pgrep', '-x', '-i', 'blender').stdout.split()
    except OSError:
        return False
    return any(int(p) != os.getpid() for p in pids)


def module(programme):
    if ouvert():
        sys.exit('Blender est ouvert : la personne enregistre son travail et le ferme, puis recommence')
    with tempfile.TemporaryDirectory() as t:
        r = lancer(programme, '--command', 'extension', 'install-file', '--repo', 'user_default', '--enable', zip_module(t))
    print((r.stdout + r.stderr).strip()[-600:])
    l = lancer(programme, '--command', 'extension', 'list').stdout
    if 'directworld' not in l:
        sys.exit("Le module n'apparaît pas dans Blender : installe-le à la main (references/installer.md)")
    print('Module installé dans Blender.')


def plugin(d):
    p = os.path.join(d, 'plugins')
    with tempfile.TemporaryDirectory() as t:
        notre = jar(t)
        la = os.path.join(p, os.path.basename(notre))
        if os.path.isfile(la) and filecmp.cmp(notre, la, shallow=False):
            return print('Déjà là :', os.path.basename(la))
    for f in glob.glob(os.path.join(p, 'DirectWorld-*.jar')):
        garde = os.path.join(d, 'directworld_ancien')
        os.makedirs(garde, exist_ok=True)
        shutil.move(f, os.path.join(garde, os.path.basename(f)))
        print('Ancien gardé dans', garde)
    neuf = jar(p)
    print('Déposé :', os.path.basename(neuf), '(actif au prochain redémarrage du serveur)')


def lire(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'directworld-installer'}), timeout=60) as r:
        return r.read()


def fiche(jar):
    """(nom, version, Java demandé) d'un plugin ; jar : un chemin ou un fichier ouvert."""
    try:
        with zipfile.ZipFile(jar) as z:
            f = next((f for f in ('paper-plugin.yml', 'plugin.yml') if f in z.namelist()), None)
            if not f:
                return None
            t = z.read(f).decode('utf-8', 'replace')
            nom, version, classe = (re.search(rf'^{c}\s*:\s*["\']?([^"\'\r\n]+)', t, re.M) for c in ('name', 'version', 'main'))
            c = classe.group(1).strip().replace('.', '/') + '.class'
            return nom.group(1).strip(), version.group(1).strip(), z.read(c)[7] - 44 if c in z.namelist() else 0
    except (OSError, zipfile.BadZipFile, AttributeError):
        return None


def presents(d):
    return {f[0] for f in map(fiche, glob.glob(os.path.join(d, 'plugins', '*.jar'))) if f}


def java(d, minecraft):
    """Le Java du serveur, lu dans sa console ; sinon celui que Minecraft demande."""
    try:
        with open(os.path.join(d or '', 'logs', 'latest.log'), encoding='utf-8', errors='replace') as f:
            for _, l in zip(range(200), f):
                m = re.search(r'Running Java (\d+)', l)
                if m:
                    return int(m.group(1))
    except OSError:
        pass
    return 25 if numero(minecraft) >= (26,) else 21


def telechargements():
    return os.path.join(os.path.expanduser('~'), 'Downloads')


def modrinth(d, minecraft, projet, nom, secours, essayee=None, ou=None):
    """Prend un plugin gratuit sur Modrinth : la version essayée avec DirectWorld si elle va, sinon la plus récente pour ce serveur."""
    if d and not minecraft:
        m = re.search(r'Minecraft : ([\d.]+)', lancer(sys.executable, os.path.join(ICI, 'serveur.py'), d, env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}).stdout)
        minecraft = m and m.group(1)
    if not minecraft:
        sys.exit('Version du serveur inconnue (jamais démarré ?) : demande laquelle la personne a choisie, puis ajoute --minecraft 1.21.11')
    q = urllib.parse.urlencode({'loaders': '["paper","spigot","bukkit"]', 'game_versions': f'["{minecraft}"]'})
    try:
        l = json.loads(lire(f'https://api.modrinth.com/v2/project/{projet}/version?{q}'))
        l.sort(key=lambda v: (v['version_number'] == essayee, v['version_type'] == 'release', v['date_published']), reverse=True)
        j = java(d, minecraft)
        for v in l[:8]:
            f = next((f for f in v['files'] if f['primary']), v['files'][0])
            o = lire(f['url'])
            if hashlib.sha512(o).hexdigest() != f['hashes']['sha512']:
                sys.exit(f'{nom} : le fichier reçu est abîmé, recommence')
            p = fiche(io.BytesIO(o))
            if p and p[0] == nom and p[2] <= j:
                ou = ou or (os.path.join(d, 'plugins') if d else telechargements())
                os.makedirs(ou, exist_ok=True)
                with open(os.path.join(ou, os.path.basename(f['filename'])), 'wb') as s:
                    s.write(o)
                print(f'{nom} {p[1]} pour Minecraft {minecraft} (Java {p[2]} au moins), dans {ou}')
                return os.path.join(ou, os.path.basename(f['filename']))
    except (urllib.error.URLError, OSError) as e:
        sys.exit(f'Modrinth ne répond pas ({e}) : prends {nom} sur {secours}')
    sys.exit(f'Aucun {nom} pour Minecraft {minecraft} et Java {j} : {secours}')


def worldedit(d, minecraft):
    if d and presents(d) & {'WorldEdit', 'FastAsyncWorldEdit'}:
        return print('WorldEdit : déjà là')
    modrinth(d, minecraft, *WORLDEDIT)


def craftengine(d, minecraft):
    deja = presents(d) & MEUBLES if d else ()
    if deja:
        return print('Meubles : déjà là,', ', '.join(deja))
    modrinth(d, minecraft, *CRAFTENGINE)


def rclone():
    # juste après « winget install », le chemin n'est pas encore connu des programmes déjà ouverts
    f = shutil.which('rclone') or os.path.join(os.environ.get('LOCALAPPDATA') or '', 'Microsoft', 'WinGet', 'Links', 'rclone.exe')
    return f if os.path.isfile(f) else None


def rc(*a, texte=True):
    # sans shell, et vite pour une liste : voir blender/directworld/sources.py
    if a[0] == 'lsf':
        a += ('--contimeout', '15s', '--timeout', '30s', '--retries', '1', '--low-level-retries', '2')
    try:
        r = subprocess.run([rclone() or sys.exit("rclone : absent, voir references/installer.md"), *a], capture_output=True, stdin=subprocess.DEVNULL,
                           timeout=90 if a[0] == 'lsf' else 600, env={**os.environ, 'RCLONE_SFTP_SHELL_TYPE': 'none'})
    except subprocess.TimeoutExpired:
        raise OSError('il accepte la connexion mais ne répond pas. Réessaie une fois, puis la personne demande à son hébergeur') from None
    if r.returncode:
        l = r.stderr.decode('utf-8', 'replace').strip().splitlines()
        if 'host key mismatch' in ' '.join(l) or 'no key is pinned' in ' '.join(l):
            sys.exit("L'identité du serveur a changé, rien n'a été envoyé. Arrête-toi : la personne demande à son hébergeur s'il l'a réinstallé, "
                     "puis le relie à nouveau dans Blender en cochant « Accepter la nouvelle identité du serveur »")
        raise OSError(re.sub(r'\b\d+(\.\d+){3}\b', '…', l[-1][-200:]) if l else 'rclone : erreur sans détail')
    return r.stdout.decode('utf-8', 'replace') if texte else r.stdout


def identite(nom):
    """SFTP : un accès fait avant la 0.8.1 ne vérifiait pas à qui il parle. rclone retient l'identité du serveur, une seule fois.
    La configuration est lue ici sans jamais être montrée : il n'en sort que l'empreinte, qui n'est pas un secret."""
    def lire():
        return dict([m.strip() for m in l.split('=', 1)] for l in rc('config', 'show', nom).splitlines() if '=' in l)
    r = lire()
    if r.get('type') != 'sftp':
        return print('Identité   : pas vérifiée, c\'est du FTP simple (le mot de passe passe en clair)' if r.get('explicit_tls') != 'true' else 'Identité   : certificat vérifié (FTPS)')
    if not r.get('host_keys') and not r.get('known_hosts_file'):
        try:
            rc('lsf', '--dirs-only', '--sftp-pin-host-key', nom + ':')
        except OSError as e:
            if 'unknown flag' not in str(e):
                raise
            sys.exit("rclone est trop ancien pour vérifier l'identité du serveur : « rclone selfupdate » ou « winget upgrade Rclone.Rclone » (1.75 ou plus)")
        r = lire()
    cles = [c.split()[-1] for c in r.get('host_keys', '').strip('"').split(',') if c.strip()]
    print('Identité   : retenue,', ', '.join('SHA256:' + base64.b64encode(hashlib.sha256(base64.b64decode(c)).digest()).decode().rstrip('=') for c in cles) or 'known_hosts')


def du_panneau(acces):
    """Le nom que la personne a donné à son serveur dans Blender (« Survie ») devient son accès ; le reste ne change pas."""
    if ':' in acces or acces + ':' in rc('listremotes').split():
        return acces
    try:
        with open(os.path.join(os.path.expanduser('~'), 'DirectWorld', 'serveurs.json'), encoding='utf-8') as f:
            l = json.load(f)['serveurs']
    except (OSError, ValueError, KeyError):
        return acces
    s = next((s for s in l if s['nom'].casefold() == acces.casefold()), None)
    if not s:
        if l:
            sys.exit(f"Pas de serveur « {acces} » dans Blender. Il y a : " + ', '.join(s['nom'] for s in l))
        return acces
    if not re.match(r'[^:/\\]{2,}:', s['acces']):
        sys.exit(f"« {s['nom']} » est un dossier de ce PC : --serveur \"{os.path.dirname(os.path.normpath(s['acces']))}\"")
    print('Serveur    :', s['nom'])
    return s['acces']


def dossier_distant(acces):
    """« directworld » ou « directworld: » : cherche « plugins » comme le fait Blender ; un chemin complet est pris tel quel."""
    acces = acces if ':' in acces else acces + ':'
    if not acces.endswith(':'):
        return acces.rstrip('/')
    if acces not in rc('listremotes').split():
        sys.exit(f"L'accès « {acces[:-1]} » n'existe pas encore : la personne le règle dans Blender, « Ajouter un serveur »")
    a_voir = ['']
    for _ in range(3):
        suite = []
        for p in a_voir[:12]:
            vus = [n.rstrip('/') for n in rc('lsf', '--dirs-only', acces + p).splitlines() if n]
            if 'plugins' in vus:
                return acces + p + 'plugins'
            suite += [f'{p}{n}/' for n in vus if not n.startswith('.')]
        a_voir = suite
    sys.exit('Connecté, mais aucun dossier « plugins » : donne son chemin, « directworld:chemin/plugins »')


def envoyer(f, vers):
    try:
        rc('copyto', '--ignore-times', '--inplace', f, vers)
    except OSError as e:
        if 'unknown flag' not in str(e):
            raise
        rc('copyto', '--ignore-times', f, vers)                            # rclone d'avant 1.63
    with open(f, 'rb') as o:
        if o.read() != rc('cat', vers, texte=False):
            sys.exit(f'{os.path.basename(f)} : abîmé pendant l\'envoi. Recommence avant tout redémarrage')
    print('Déposé et relu :', os.path.basename(f))


def distant(acces, minecraft, oui):
    acces = du_panneau(acces)
    nom = acces.split(':')[0]
    if re.fullmatch(r'directworld(-[a-z0-9-]+)?', nom) and nom + ':' in rc('listremotes').split():
        identite(nom)
    d = dossier_distant(acces)
    la = {n: int(t) for t, n in (l.split(';', 1) for l in rc('lsf', '--files-only', '--format', 'sp', d).splitlines() if l.lower().endswith('.jar'))}
    connus = {'WorldEdit': r'worldedit', 'CraftEngine': r'craft-?engine', 'Oraxen': r'oraxen', 'Nexo': r'nexo', 'ItemsAdder': r'itemsadder'}
    vus = {c for c, m in connus.items() for n in la if re.search(m, n, re.I)}
    with tempfile.TemporaryDirectory() as t:
        notre = jar(t)
        nom = os.path.basename(notre)
        anciens = [n for n in la if re.match(r'DirectWorld-.*\.jar$', n) and n != nom]
        manque = [n for n, absent in (('WorldEdit', 'WorldEdit' not in vus), ('CraftEngine', not vus & MEUBLES)) if absent]
        print('Dossier    :', d.split(':', 1)[1])
        print('Déjà là    :', ', '.join(sorted(la)) or 'aucun plugin')
        if la.get(nom) == os.path.getsize(notre):
            notre = None
        elif nom in la:
            sys.exit(f'{nom} est déjà là mais différent : serveur arrêté, la personne le retire, puis recommence')
        print('À déposer  :', ', '.join(manque + ([nom] if notre else [])) or 'rien')
        if anciens:
            print('À ranger   :', ', '.join(anciens), '(dans plugins/DirectWorld/anciens)')
        if not oui:
            return
        if manque and not minecraft:
            sys.exit('Ajoute --minecraft <version du serveur>')
        f = [modrinth(None, minecraft, *{'WorldEdit': WORLDEDIT, 'CraftEngine': CRAFTENGINE}[n], ou=t) for n in manque]
        for j in f + ([notre] if notre else []):
            envoyer(j, f'{d}/{os.path.basename(j)}')
        for n in anciens:
            try:
                rc('moveto', f'{d}/{n}', f'{d}/DirectWorld/anciens/{n}')
            except OSError:
                sys.exit(f"{n} n'a pas pu être rangé (serveur allumé ?) : la personne arrête le serveur, le retire de « plugins », puis redémarre")
            print('Rangé :', n)
    print('Actif au prochain redémarrage, que fait la personne.')


def oraxen(d, jar):
    deja = presents(d) & MEUBLES
    if deja:
        return print('Meubles : déjà là,', ', '.join(deja))
    l = [jar] if jar else sorted(glob.glob(os.path.join(telechargements(), '*raxen*.jar')), key=os.path.getmtime, reverse=True)
    f = next((f for f in l if (fiche(f) or ('',))[0] == 'Oraxen'), None)
    if not f:
        sys.exit("Pas d'Oraxen dans Téléchargements. Il est payant (CraftEngine est gratuit : --craftengine). La personne l'achète et le télécharge :\n"
                 'https://www.spigotmc.org/resources/oraxen.72448/ ou https://builtbybit.com/resources/oraxen-custom-items-blocks-more.16594/')
    shutil.copy2(f, os.path.join(d, 'plugins'))
    print('Oraxen', fiche(f)[1], 'déposé')


a = argparse.ArgumentParser()
a.add_argument('--fichiers', nargs='?', const='')
a.add_argument('--code')
a.add_argument('--serveur')
a.add_argument('--blender', nargs='?', const='')
a.add_argument('--plugin', action='store_true')
a.add_argument('--worldedit', action='store_true')
a.add_argument('--craftengine', action='store_true')
a.add_argument('--oraxen', nargs='?', const='')
a.add_argument('--minecraft')
a.add_argument('--distant')
a.add_argument('--deposer', action='store_true')
# après « -- » quand Blender lance ce script, faute de Python
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [] if 'bpy' in sys.modules else None)
if a.serveur and os.path.basename(os.path.normpath(a.serveur)) == 'plugins':
    a.serveur = os.path.dirname(os.path.normpath(a.serveur))
if (a.plugin or a.oraxen is not None) and not a.serveur:
    sys.exit('Il faut --serveur <dossier>')
if a.serveur and not os.path.isdir(os.path.join(a.serveur, 'plugins')):
    sys.exit(f'Pas de dossier « plugins » dans {a.serveur}')

bl = [(v, f) for v, f in blenders()]
if a.distant:
    try:
        distant(a.distant, a.minecraft, a.deposer)
    except OSError as e:
        sys.exit(f'Serveur à distance : {e}')
    sys.exit()
if a.fichiers is not None:
    ou = a.fichiers or telechargements()
    os.makedirs(ou, exist_ok=True)
    print('Plugin, à déposer dans « plugins » :', jar(ou))
    print('Module, à installer dans Blender   :', zip_module(ou))
if a.code:
    code(a.code)
if a.fichiers is None and not a.code and a.blender is None and not a.plugin and not a.worldedit and not a.craftengine and a.oraxen is None:
    bons = [b for b in bl if numero(b[0]) >= (4, 2)]
    print('Blender   :', f'{bons[0][0]}, {bons[0][1]}' if bons else f'trop ancien ({bl[0][0]}), il faut 4.2 ou plus' if bl else 'pas trouvé (4.2 ou plus)')
    jeux = runpy.run_path(os.path.join(SOURCE, 'blender', 'directworld', 'jeux.py'))['versions']()           # la même recherche que dans Blender
    print('Jeu Minecraft de ce PC :', ', '.join(jeux) or 'pas trouvé (un autre launcher peut l\'avoir : son .jar se choisit dans les préférences du module)')
    print('rclone    :', 'là' if rclone() else 'absent (utile seulement si le serveur est à distance)')
    if a.serveur:
        print('\nLe serveur')
        vu = lancer(sys.executable, os.path.join(ICI, 'serveur.py'), a.serveur, env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}).stdout.rstrip()
        print(vu)
        m = re.search(r'Minecraft : ([\d.]+)', vu)
        if m and jeux and m.group(1) not in jeux:
            print(f'Attention : le jeu {m.group(1)} n\'a pas été trouvé sur ce PC. Blender en a besoin pour ses images : la personne lance cette version une fois')
if a.blender is not None:
    f = a.blender or next((f for v, f in bl if numero(v) >= (4, 2)), None)
    module(f) if f else sys.exit('Blender 4.2 ou plus : pas trouvé. Donne son chemin après --blender')
if a.worldedit:
    worldedit(a.serveur, a.minecraft)
if a.craftengine:
    craftengine(a.serveur, a.minecraft)
if a.plugin:
    plugin(a.serveur)
if a.oraxen is not None:
    oraxen(a.serveur, a.oraxen)
