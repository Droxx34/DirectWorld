"""Le zip à installer dans Blender : python3 blender/paquet.py <dossier de sortie>."""
import os
import re
import sys
import zipfile

ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'directworld')
with open(os.path.join(ICI, 'blender_manifest.toml'), encoding='utf-8') as f:
    version = re.search(r'^version = "(.+)"', f.read(), re.M).group(1)
sortie = os.path.join(sys.argv[1], f'directworld-{version}.zip')
with zipfile.ZipFile(sortie, 'w', zipfile.ZIP_DEFLATED) as z:
    for n in sorted(os.listdir(ICI)):
        if n.endswith(('.py', '.toml')):
            z.write(os.path.join(ICI, n), n)
print(sortie)
