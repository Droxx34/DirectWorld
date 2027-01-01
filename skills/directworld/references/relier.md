# Relier Blender au serveur

Blender **lit** le dossier `plugins` du serveur : les zones exportées, la liste des meubles et leurs images (le pack). Il y **écrit** les plans et les
meubles nouveaux, dans `plugins/DirectWorld` seulement. C'est Blender qui a cet accès : tu n'as jamais besoin du mot de passe. Si la personne a choisi
« Claude, de A à Z », tu peux déposer les plugins par ce même accès, avec `outils/installer.py --distant`, et seulement ainsi.

Blender peut avoir **plusieurs serveurs** : carte « Serveur », tout en haut de l'onglet DirectWorld. Un serveur de plus : voir la fin de cette page.

## Le serveur est sur ce PC, ou sur le réseau de la maison

Blender, touche N, onglet DirectWorld, **« Ajouter un serveur »** : un nom, « Sur ce PC », et coller le chemin du dossier. C'est tout. Ou par le connecteur :

```python
import bpy
print(bpy.ops.directworld.relier('EXEC_DEFAULT', nom='Mon serveur', lieu='PC', dossier=r'C:\MonServeur'), bpy.context.scene.directworld.message)
```

## Le serveur est chez un hébergeur

1. Installer rclone (voir `installer.md`), puis relancer Blender.
2. Trouver l'accès aux fichiers dans le panneau de l'hébergeur : page « SFTP », « FTP » ou « Accès fichiers ». Il y a une adresse, un port, un
   utilisateur ; le mot de passe est souvent celui du panneau. Sur un panneau Pterodactyl : Paramètres, « SFTP Details », port 2022 en général.
3. Blender, touche N, onglet DirectWorld, **« Ajouter un serveur »** : lui donner un nom, recopier ces lignes, taper le mot de passe, OK.
4. Le module cherche le dossier `plugins` tout seul et montre les zones.

**Mot de passe changé, serveur déplacé** : menu « Serveur », « Changer son accès… ». L'accès d'avant n'est remplacé que si la nouvelle connexion marche et qu'il y a un
dossier `plugins`. Sinon Blender le dit, et propose ensuite « Le relier quand même ».

**À qui on parle.** En SFTP, rclone retient l'identité du serveur à la première connexion. Si elle change, rien n'est envoyé, pas même le mot de passe. Un
accès fait avant la 0.8.1 est complété tout seul à la prochaine lecture. Limite à connaître : la toute première connexion ne peut être comparée à rien. Si
l'hébergeur donne son empreinte (« SHA256:… »), compare-la à celle écrite dans les préférences du module, sous « Identité du serveur » (ou par `outils/installer.py --distant directworld`). Il faut rclone 1.75 ou plus.

Le mot de passe ne passe pas par Claude. rclone le garde dans son propre fichier, seulement brouillé : ne pas partager ce fichier. FTP simple envoie le mot
de passe en clair ; préférer SFTP quand l'hébergeur l'offre. Si l'hébergeur permet de créer un accès limité au dossier `plugins`, c'est mieux.

| Message | À vérifier |
|---|---|
| Utilisateur ou mot de passe refusé | l'utilisateur complet (souvent `nom.abcd1234`), et le mot de passe du panneau, pas celui de Minecraft |
| Pas de réponse | l'adresse sans `sftp://`, le port, SFTP ou FTP |
| Le serveur accepte la connexion mais ne répond pas ; ou relié, mais Blender reste bloqué en lisant le serveur | le module a-t-il au moins la 0.10.4 ? Avant, certains hébergeurs SFTP bloquaient toute lecture : mets le module à jour, sans refaire « Relier ». Déjà à jour : réessaie, puis demande à l'hébergeur |
| Connecté, mais aucun dossier « plugins » | cocher « Le relier quand même », puis écrire le chemin dans les préférences du module, après les deux points : `directworld:chemin/plugins` |
| Certificat pas reconnu (FTPS) | le nom donné par l'hébergeur, pas une adresse en chiffres ; sinon SFTP |
| L'identité du serveur a changé | l'hébergeur a-t-il réinstallé ou déplacé le serveur ? Oui : « Changer son accès… », cocher « Accepter la nouvelle identité ». Non, ou pas sûr : ne pas cocher. Ne conseille jamais de cocher sans la réponse de l'hébergeur |
| rclone est trop ancien | `rclone selfupdate`, ou `winget upgrade Rclone.Rclone`, `brew upgrade rclone` |
| rclone est introuvable | relancer Blender, ou indiquer `rclone.exe` dans les préférences |

## Plusieurs serveurs

Un serveur d'essai et le vrai, par exemple. Menu « Serveur », « Ajouter un serveur… ». Chacun a son nom, son accès, ses zones, son catalogue et son rangement, et il lui faut **son propre
plugin DirectWorld** : installe-le comme pour le premier.

- **Celui du menu** reçoit les meubles nouveaux et donne la liste des zones. **Une zone ouverte reste liée au sien**, même si la personne en choisit un autre : le panneau le dit, et
  « Envoyer sur « … » » porte toujours le bon nom.
- `~/DirectWorld/serveurs.json` te donne les noms, l'accès de chacun et celui qui est choisi. Il n'y a aucun secret dedans. Ne le modifie pas.
- `python outils/installer.py --distant "Survie"` accepte le nom écrit dans Blender. Le premier serveur a l'accès `directworld`, les autres `directworld-<nom>`.
- **Dis toujours le nom du serveur avant d'envoyer ou de déposer**, et attends son oui pour celui-là. Changer de serveur, c'est elle qui le fait, dans le menu.
- « Retirer de la liste… » efface l'accès de ce PC. Rien ne change sur le serveur.

Essayé avec un serveur de test : SFTP (même quand il ne répond pas aux commandes), FTP et FTPS, et aussi avec le rclone de Windows.
