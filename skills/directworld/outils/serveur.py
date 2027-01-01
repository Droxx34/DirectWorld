"""Ce qu'il faut savoir d'un serveur : python3 serveur.py <dossier du serveur>. Lit la version et le nom des plugins, rien d'autre."""
import json
import os
import re
import sys
import zipfile

MEUBLES = {'Oraxen': 'pris en charge, essayé en 1.222.1', 'CraftEngine': 'pris en charge, essayé en 26.12.3', 'Nexo': 'adaptateur à écrire', 'ItemsAdder': 'adaptateur à écrire'}


def champ(texte, nom):
    m = re.search(rf'^{nom}\s*:\s*(.+?)\s*$', texte, re.M)
    return m.group(1).strip('\'"') if m else '?'


def version(d):
    try:
        with open(os.path.join(d, 'version_history.json'), encoding='utf-8') as f:
            t = json.load(f).get('currentVersion', '')
        m = re.search(r'MC: ([\d.]+)', t) or re.search(r'\b(\d+\.\d+(?:\.\d+)?)-', t)
        return m.group(1) if m else None
    except (OSError, ValueError):
        dossier = os.path.join(d, 'versions')           # Paper y range le jeu
        noms = os.listdir(d) + (os.listdir(dossier) if os.path.isdir(dossier) else [])
        noms = [re.search(r'^(?:(?:paper|purpur|folia)-)?(\d+\.\d+(?:\.\d+)?)(?:-.*)?(?:\.jar)?$', n) for n in noms]
        return max((m.group(1) for m in noms if m), key=lambda v: tuple(map(int, v.split('.'))), default=None)


def plugins(d):
    out = {}
    for n in sorted(os.listdir(d)):
        if n.endswith('.jar'):
            try:
                with zipfile.ZipFile(os.path.join(d, n)) as z:
                    f = next((f for f in ('paper-plugin.yml', 'plugin.yml') if f in z.namelist()), None)
                    if f:
                        t = z.read(f).decode('utf-8', 'replace')
                        out[champ(t, 'name')] = champ(t, 'version')
            except (OSError, zipfile.BadZipFile):
                print(f'illisible : {n}')
    return out


racine = sys.argv[1]
if os.path.basename(os.path.normpath(racine)) == 'plugins':
    racine = os.path.dirname(os.path.normpath(racine))
v, l = version(racine), plugins(os.path.join(racine, 'plugins'))
print(f"Minecraft : {v or 'inconnu (serveur jamais démarré ?), demander la version choisie'}")
if v and tuple(map(int, v.split('.'))) < (1, 21, 4):
    print('  trop ancien pour le jar fourni : references/adapter.md')
print(f"WorldEdit : {l.get('WorldEdit') or l.get('FastAsyncWorldEdit') or 'absent, à installer'}")
print('Meubles   : ' + (', '.join(f'{n} {l[n]} ({q})' for n, q in MEUBLES.items() if n in l) or 'aucun plugin connu, CraftEngine est gratuit'))
print('DirectWorld :', l.get('DirectWorld', 'pas installé'))
print('Plugins :', ', '.join(sorted(l)))
