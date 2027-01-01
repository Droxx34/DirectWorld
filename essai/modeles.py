"""Des meubles tout simples, en textures du jeu, pour l'essai : SERVEUR=<dossier> python3 modeles.py, puis redémarrer."""
import json, os
D = os.path.join(os.environ['SERVEUR'], 'plugins/Oraxen/pack/assets/minecraft/models/default')
FIXE = {'rotation': [-90, 0, 0], 'scale': [2, 2, 2], 'translation': [0, 0, -16]}     # debout au sol, comme les packs habituels
MUR = {'rotation': [0, 0, 0], 'scale': [2, 2, 2]}
os.makedirs(D, exist_ok=True)


def ecrire(nom, cubes, fixe=FIXE):
    t = {str(i): 'minecraft:block/' + c for i, c in enumerate(dict.fromkeys(c[2] for c in cubes))}
    par = {v[16:]: k for k, v in t.items()}
    json.dump({'textures': t, 'display': {'fixed': fixe}, 'elements': [
        {'from': a, 'to': b, 'faces': {f: {'texture': '#' + par[c]} for f in ('north', 'south', 'east', 'west', 'up', 'down')}} for a, b, c in cubes]},
        open(f'{D}/{nom}.json', 'w'))


def pieds(l, x0, z0, x1, z1, h, t): return [([x, 0, z], [x + l, h, z + l], t) for x in (x0, x1 - l) for z in (z0, z1 - l)]


B, N, L = 'oak_planks', 'dark_oak_planks', 'light_blue_wool'
ecrire('chair', [*pieds(2, 2, 2, 14, 14, 7, B), ([2, 7, 2], [14, 9, 14], L), ([2, 9, 2], [14, 19, 4], B)])
ecrire('cart', [([1, 3, 1], [15, 12, 15], B), ([3, 12, 3], [9, 16, 9], 'iron_block'), *pieds(3, 2, 2, 14, 14, 3, 'black_concrete')])
ecrire('coach', [([-16, 3, 1], [16, 8, 31], 'gray_wool'), ([-16, 8, 1], [16, 17, 6], 'gray_wool'), ([-16, 8, 6], [-12, 13, 31], N)])
ecrire('table', [([0, 12, 0], [16, 14, 16], N), *pieds(2, 1, 1, 15, 15, 12, N)])
ecrire('shelf', [([0, 6, 8], [16, 8, 16], N), ([2, 8, 10], [6, 13, 15], 'red_wool'), ([8, 8, 10], [10, 12, 15], 'lime_wool')], MUR)
ecrire('turntable_closed', [([1, 0, 1], [15, 4, 15], N), ([4, 4, 4], [12, 5, 12], 'black_concrete')])
