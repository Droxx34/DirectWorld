"""Où est le jeu Minecraft sur ce PC, chez les launchers connus. Sert aussi à installer.py : rien de Blender ici."""
import glob
import os


def _fichiers(version):
    """{version: jar} ; « * » pour toutes."""
    m = os.path.expanduser('~')
    bases = [os.environ.get('APPDATA') or m, m, os.path.join(m, 'Library', 'Application Support'), os.path.join(m, '.local', 'share')]
    motifs = [('.minecraft', 'versions'), ('minecraft', 'versions'), ('com.modrinth.theseus', 'meta', 'versions'), ('ModrinthApp', 'meta', 'versions'),
              ('curseforge', 'minecraft', 'Install', 'versions')]
    r = {}
    for f in (f for b in bases for d in motifs for f in glob.glob(os.path.join(glob.escape(os.path.join(b, *d)), version, version + '.jar'))):
        r.setdefault(os.path.basename(f)[:-4], f)
    for b in bases:
        for f in glob.glob(os.path.join(glob.escape(os.path.join(b, 'PrismLauncher', 'libraries', 'com', 'mojang', 'minecraft')), version, f'minecraft-{version}-client.jar')):
            r.setdefault(os.path.basename(os.path.dirname(f)), f)
    return r


def jar_du_jeu(version):
    """Le jeu de cette version ; None s'il n'y est pas."""
    return _fichiers(glob.escape(version)).get(version)


def versions():
    """Les versions du jeu présentes sur le PC."""
    return sorted(_fichiers('*'))
