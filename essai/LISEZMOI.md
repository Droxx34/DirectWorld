**Essais qui ouvrent Blender (`5_` à `11_`, `14_`, `connecteur_dans_blender.py`) : jamais avec les vrais réglages de la personne.** Ils enregistrent des préférences ;
avec `--factory-startup` seul, ils pourraient remplacer les siennes par des réglages d'usine. Crée d'abord un dossier temporaire, puis donne-le à Blender :
`export BLENDER_USER_RESOURCES=$(mktemp -d)` (Windows, PowerShell : `$env:BLENDER_USER_RESOURCES = (New-Item -ItemType Directory "$env:TEMP\dw_essai").FullName`).
Sans ça, `bac_a_sable.py` les arrête tout de suite, avant toute écriture. Un nouvel essai avec Blender commence par `import bac_a_sable`.

Essai sur un serveur vide (monde plat) avec WorldEdit et Oraxen (ses meubles d'exemple).
Le serveur lit ses commandes dans le tube `cmd` de son dossier et écrit sa console dans `sortie.log` :
`mkfifo cmd; java -jar paper.jar nogui 3<>cmd <&3 > sortie.log 2>&1`
Puis `SERVEUR=<dossier> python3 1_poser.py`, `2_changer.py`, redémarrer le serveur, `3_annuler.py`.
À la fin, l'herbe des cases (0, -61, 20) et (2, -61, 20) peut être devenue terre : c'est le décor de l'essai, pas le plan.

Essai avec un joueur robot (`joueur/`) : `essai.yml` va dans `plugins/Oraxen/items`, `Temoin.java` est un petit plugin qui
note les évènements d'Oraxen (il refuse exprès la chaise). Serveur en `online-mode=false`, sur la machine d'essai seulement.
`npm i mineflayer`, puis `SERVEUR=<dossier> node joueur.js` : sélection WorldEdit, clic sur le PC, coffre plein annulé.

Aperçu et Blender : `modeles.py` et `essai.yml` d'abord, puis redémarrer. `4_apercu.py` compare l'aperçu du catalogue aux meubles
posés ; `5_blender.py` fait l'aller-retour avec Blender sans fenêtre (`pip install bpy`).
`6_nouveau.py` crée cinq meubles dans Blender, les ajoute, les pose et les relit (`-r` : les retire à la fin). Sans `-r`,
`joueur/donner.js` reçoit un meuble, le pose à la main et essaie sans droit.
`joueur/nouveaux.js` s'assoit ensuite dessus, ouvre le coffre et clique le lustre.

CraftEngine, à la place d'Oraxen : `craftengine.yml` va dans `plugins/CraftEngine/resources/essai/configuration`. `7_craftengine.py` pose, relit et
retire (`-g` : les laisse), `6_nouveau.py` marche avec les deux, `joueur/craftengine.js` est son robot.
`8_lisse.py` : meubles lisses, serveur 26.1 ou plus (`VERSION=1.21.11` : vérifie le refus). `lisse/Lire.java` relit leurs définitions d'objet avec le code du jeu.
Avant de livrer : refaire `6_nouveau.py` et `8_lisse.py` sur un serveur tout neuf (sans dossier `resources/directworld`), pas seulement sur un serveur déjà utilisé.
Langues : lancer le serveur des essais avec `-Duser.language=fr` et `LC_ALL=fr_FR.UTF-8` (ils lisent la console en français). `textes.py` : chaque texte du
module a son anglais. `joueur/langues.js` : un joueur français, un anglais, un allemand. `9_anglais.py` : tout en anglais, serveur en `-Duser.language=en`.
`11_arrivee.py` : un meuble envoyé entre tout seul au catalogue de la zone ouverte et dans sa catégorie ; une retouche change celui qui est placé. Même commande que `6_nouveau.py`.
`12_page.js` : la page d'installation, avec et sans base ; aucune ligne ne doit tourner sans fin. `node essai/12_page.js` (Playwright), `LANGUE_EN=1` pour l'anglais.
`13_sftp.py` : un hébergeur SFTP qui ne répond jamais aux commandes ; relier, lire, envoyer, accès d'avant la 0.10.4, `installer.py`. `python essai/13_sftp.py <rclone>` (paramiko).
`14_serveurs.py` : plusieurs serveurs ; reprise des réglages d'avant la 0.11.0, zone liée à son serveur, envoi au bon endroit, deux accès SFTP, retrait. Sa commande est en haut du fichier.
`10_direct.py` : la création en direct et tout ce qu'elle refuse ; `joueur/recevoir.js` ensuite : le message « Le recevoir », sur un serveur à deux places.
`joueur/verifier.js` : `/directworld verifier`, quand le joueur a reçu, refusé ou raté le pack.

## Simulations (dossier `simulation`)

- `serveur_sftp_muet.py` : un faux hébergeur SFTP qui accepte une commande et n'y répond jamais, ou qui les refuse.
- `serveur_ftp.py` : un faux hébergeur FTP ou FTPS. FTPS : certificat au nom de `localhost`, donné à rclone par `SSL_CERT_FILE`.
- `connecteur_dans_blender.py` : `blender --python` ce fichier, puis `envoyer_a_blender.py < script.py`. Même idée que le connecteur de Blender Lab.
- Windows : Wine 9, avec Python, rclone, Java et `bpy` pour Windows. Ce que Wine n'a pas : `CopyFile2` (retirer `_winapi.CopyFile2`), `crealf`
  (mettre le vrai `ucrtbase.dll` à côté de Python), `GetAnycastIpAddressTable` et `ConvertLengthToIpv4Mask` (petite DLL entre Java et IPHLPAPI).
  Lancer Python avec de vrais tubes en entrée et en sortie ; commander le serveur par RCON.
