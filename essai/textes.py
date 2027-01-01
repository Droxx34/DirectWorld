"""Chaque texte du module Blender a son anglais, avec les mêmes trous, et rien ne traîne : python3 essai/textes.py (sans Blender)."""
import ast
import glob
import os
import re
import sys

ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender', 'directworld')
vus, soucis, EN = {}, [], {}
for f in sorted(glob.glob(os.path.join(ICI, '*.py'))):
    with open(f, encoding='utf-8') as r:
        t = ast.parse(r.read())
    nom = os.path.basename(f)
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('tr', 'autre') and n.args:
            a = n.args[0]
            for c in [a] if isinstance(a, ast.Constant) else [a.body, a.orelse] if isinstance(a, ast.IfExp) else []:
                vus[c.value] = nom
                trous = c.value.count('{}')
                if n.func.id == 'tr' and trous != len(n.args) - 1:
                    soucis.append(f'{nom} : {trous} trous, {len(n.args) - 1} valeurs : {c.value}')
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'NOMS' and isinstance(n.value, ast.Tuple):
            vus.update({c.value: nom for c in n.value.elts})
        if isinstance(n, ast.ClassDef) and any(ast.unparse(b) == 'bpy.types.Operator' for b in n.bases):
            vus[ast.get_docstring(n, clean=False)] = nom
        if nom == 'langue.py' and isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'EN':
            if len(n.value.keys) != len({k.value for k in n.value.keys}):
                soucis.append('une phrase deux fois')
            EN = ast.literal_eval(n.value)
soucis += [f'pas en anglais ({f}) : {t}' for t, f in vus.items() if t not in EN]
soucis += [f'ne sert plus : {t}' for t in EN if t not in vus]
soucis += [f'pas les mêmes trous : {t}' for t, e in EN.items() if t.count('{}') != e.count('{}')]
soucis += [f'du français : {e}' for e in EN.values() if re.search('[éèêàçù«»]|directworld (exporter|poser|annuler|ajouter|retirer|donner)', e)]
print('\n'.join(soucis) or f'OK   {len(EN)} textes')
sys.exit(bool(soucis))
