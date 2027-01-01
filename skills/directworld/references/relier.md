# Relier Blender au serveur

Blender **lit** le dossier `plugins` du serveur : les zones exportées, la liste des meubles et leurs images (le pack). Il y **écrit** les plans et les
meubles nouveaux, dans `plugins/DirectWorld` seulement. C'est Blender qui a cet accès : tu n'as jamais besoin du mot de passe. Si la personne a choisi
« Claude, de A à Z », tu peux déposer les plugins par ce même accès, avec `outils/installer.py --distant`, et seulement ainsi.

## Le serveur est sur ce PC, ou sur le réseau de la maison

Blender, Édition, Préférences, Add-ons, DirectWorld, « Dossier « plugins » du serveur » : choisir le dossier. C'est tout. Ou par le connecteur :

```python
import bpy
k = next(k for k in bpy.context.preferences.addons.keys() if k.split('.')[-1] == 'directworld')
bpy.context.preferences.addons[k].preferences.distant = r'C:\MonServeur\plugins'
bpy.ops.wm.save_userpref()
print(bpy.ops.directworld.actualiser())
```

## Le serveur est chez un hébergeur

1. Installer rclone (voir `installer.md`), puis relancer Blender.
2. Trouver l'accès aux fichiers dans le panneau de l'hébergeur : page « SFTP », « FTP » ou « Accès fichiers ». Il y a une adresse, un port, un
   utilisateur ; le mot de passe est souvent celui du panneau. Sur un panneau Pterodactyl : Paramètres, « SFTP Details », port 2022 en général.
3. Blender, touche N, onglet DirectWorld, **« Relier un serveur à distance »** : recopier ces lignes, taper le mot de passe, OK.
4. Le module cherche le dossier `plugins` tout seul et montre les zones.

Refaire ce geste ne casse rien : l'accès d'avant n'est remplacé que si la nouvelle connexion marche.

Le mot de passe ne passe pas par Claude. rclone le garde dans son propre fichier, seulement brouillé : ne pas partager ce fichier. FTP simple envoie le mot
de passe en clair ; préférer SFTP quand l'hébergeur l'offre. Si l'hébergeur permet de créer un accès limité au dossier `plugins`, c'est mieux.

| Message | À vérifier |
|---|---|
| Utilisateur ou mot de passe refusé | l'utilisateur complet (souvent `nom.abcd1234`), et le mot de passe du panneau, pas celui de Minecraft |
| Pas de réponse | l'adresse sans `sftp://`, le port, SFTP ou FTP |
| Connecté, mais aucun dossier « plugins » | écrire le chemin dans les préférences : `directworld:chemin/plugins` |
| Certificat pas reconnu (FTPS) | le nom donné par l'hébergeur, pas une adresse en chiffres ; sinon SFTP |
| rclone est introuvable | relancer Blender, ou indiquer `rclone.exe` dans les préférences |

Essayé avec un serveur de test : SFTP, FTP et FTPS, et aussi avec le rclone de Windows.
