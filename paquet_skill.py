"""Le skill à donner : python3 paquet_skill.py <dossier de sortie>. Le jar doit être compilé pour la plus ancienne version (1.21.4)."""
import base64
import glob
import json
import os
import re
import subprocess
import sys
import zipfile

R = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(R, 'skills', 'directworld')
sortie = sys.argv[1]
with open(os.path.join(R, 'gradle.properties'), encoding='utf-8') as f:
    reglages = dict(re.findall(r'^(\w+)=(.+)$', f.read(), re.M))
version, skill = reglages['version'], reglages['skill']      # du plugin et du module, puis du skill
jar = os.path.join(R, 'build', 'libs', f'DirectWorld-{version}.jar')
subprocess.run([sys.executable, os.path.join(R, 'blender', 'paquet.py'), sortie], capture_output=True, check=True)
source = subprocess.run(['git', '-C', R, 'ls-files'], capture_output=True, text=True, check=True).stdout.split('\n')
nom = os.path.join(sortie, f'skill-directworld-{skill}.zip')


# Claude refuse un skill qui contient un zip, et un jar en est un : il part en texte, outils/installer.py le refait.
# Ce texte est aussi dans le dépôt : Claude peut prendre le skill directement sur GitHub.
pret = os.path.join(SKILL, 'pret', os.path.basename(jar) + '.txt')
for f in glob.glob(os.path.join(SKILL, 'pret', '*')):
    os.remove(f)
os.makedirs(os.path.dirname(pret), exist_ok=True)
with open(jar, 'rb') as e, open(pret, 'wb') as s:
    base64.encode(e, s)
with open(os.path.join(R, '.claude-plugin', 'plugin.json'), encoding='utf-8') as f:
    if json.load(f)['version'] != skill:
        sys.exit('.claude-plugin/plugin.json : pas la même version que « skill » dans gradle.properties')


with zipfile.ZipFile(nom, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in glob.glob(os.path.join(SKILL, '**', '*'), recursive=True):
        if os.path.isfile(f) and (f.endswith(('.md', '.py')) or os.path.basename(os.path.dirname(f)) == 'page'):
            z.write(f, 'directworld/' + os.path.relpath(f, SKILL).replace(os.sep, '/'))
    for f in source:
        if f and not f.startswith(('skills/', '.claude-plugin/')):
            z.write(os.path.join(R, f), 'directworld/source/' + f)
    z.write(os.path.join(R, 'LICENSE'), 'directworld/LICENSE')
    z.write(pret, f'directworld/pret/{os.path.basename(pret)}')
with zipfile.ZipFile(nom) as z:
    mauvais = [f for f in z.namelist() if z.read(f)[:2] == b'PK' or f.endswith(('.zip', '.jar')) or not re.fullmatch(r'[\w./-]+', f, re.A)]
if mauvais:
    sys.exit(f'Claude refuserait ce skill : {mauvais}')
print(nom)

# le fichier à partager : le guide dans les deux langues, lisible d'un double clic, et le skill à donner à Claude sans l'ouvrir
tout = os.path.join(sortie, f'DirectWorld-{skill}-a-partager.zip')
with zipfile.ZipFile(tout, 'w', zipfile.ZIP_DEFLATED) as z:
    for md, txt in ('DEMARRER.md', 'LIS-MOI pour demarrer (francais)'), ('START.md', 'READ ME to get started (English)'):
        with open(os.path.join(R, md), encoding='utf-8') as f:
            guide = re.sub(r'^#+ ', '', f.read(), flags=re.M).replace('**', '').replace('`', '')
        z.writestr(f'DirectWorld/1 - {txt}.txt', '\ufeff' + guide.replace('\n', '\r\n'))
    z.write(nom, 'DirectWorld/' + os.path.basename(nom))
print(tout)
