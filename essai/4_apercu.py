"""L'aperçu du catalogue est-il celui du meuble une fois posé ? (essai.yml dans plugins/Oraxen/items)"""
import math
from outils import *


def matrice(l): return [[l[c * 4 + r] for c in range(4)] for r in range(4)]


def tourne(m, yaw):
    a = math.radians(-yaw); c, s = math.cos(a), math.sin(a)
    r = [[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]]
    return [[sum(r[i][k] * m[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


MUR = {'south': (0, -1, 0), 'north': (0, 1, 180), 'east': (-1, 0, 270), 'west': (1, 0, 90)}
ids = ['cart', 'chair', 'shelf', 'table', 'd_partout', 'd_mur', 'd_libre', 'd_lustre', 'cadre', 'grand', 'petit']
_, d = zone('apercu0')
cat = {m['id']: m for m in d['catalogue']}
l, blocs, z = [], {}, 100
for i in ids:
    x = 100
    for face, yaws in (('up', (0, 45, 180, 270)), ('down', (0, 180)), *((f, (m[2],)) for f, m in MUR.items())):
        s = cat[i]['surfaces']
        if not s['sol' if face == 'up' else 'plafond' if face == 'down' else 'mur']:
            continue
        for y in yaws:
            for h in ((-60, -58) if face in MUR else (-58,)):
                l.append(dict(id=i, x=x, y=h, z=z, yaw=y, face=face))
                if face in MUR: blocs[x + MUR[face][0], h, z + MUR[face][1]] = 'minecraft:stone'
                else: blocs[x, h + (1 if face == 'down' else -1), z] = 'minecraft:stone'
                x += 4
    z += 4
plan('apercu', l, blocs)
cmd('directworld poser apercu')
cmd('directworld exporter apercu world 96 -62 96 162 -50 150')
d = json.load(gzip.open(D + 'zones/apercu.json.gz'))
faux = vus = 0
for p in l:
    e = [m for m in d['meubles'] if m['id'] == p['id'] and math.hypot(m['position'][0] - p['x'] - .5, m['position'][2] - p['z'] - .5) < 1.2 and m['plan'] == 'apercu']
    if len(e) != 1:
        print('PAS POSÉ', p); faux += 1; continue
    e, v = e[0], cat[p['id']]['vues']
    k = {'up': 'sol', 'down': 'plafond'}.get(p['face'], 'mur_bas' if p['y'] == -60 and 'mur_bas' in cat[p['id']]['vues'] else 'mur')
    a, b = tourne(matrice(v[k]['matrice']), p['yaw']), matrice(e['vue']['matrice'])
    for i, c in enumerate('xyz'):
        a[i][3] += p[c] + .5; b[i][3] += e['position'][i]
    ecart = max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4)); vus += 1
    if ecart > .002 or v[k]['contexte'] != e['vue']['contexte'] or v[k]['modele'] != e['vue']['modele']:
        faux += 1; print('ÉCART', p, k, round(ecart, 3), v[k]['modele'], e['vue']['modele'], [round(a[i][3] - b[i][3], 2) for i in range(3)])
verif(f'aperçu du catalogue = meuble posé ({vus} poses, {faux} écarts)', not faux)
cmd('directworld annuler apercu')
