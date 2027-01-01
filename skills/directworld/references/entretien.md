# Mettre à jour, revenir en arrière, désinstaller

## Mettre DirectWorld à jour

Le plugin et le module Blender vont ensemble : même version des deux côtés. `/directworld verifier` dit celle du plugin ; Blender, celle du module (Préférences, Extensions).

1. Le skill : pris sur GitHub, reprends-le (dans Claude Code : `claude plugin update directworld@directworld`) ; reçu en zip, la personne le remplace par le nouveau.
2. Module : Blender fermé, `python outils/installer.py --blender`.
3. Plugin : `python outils/installer.py --serveur <dossier> --plugin`. L'ancien jar part dans `directworld_ancien`, à côté de `plugins`. À distance, si tu déposes par l'accès de Blender :
   `--distant directworld --deposer`, qui range l'ancien. Plusieurs serveurs : un par un, avec le nom de chacun (`relier.md`). Sinon elle **retire**
   l'ancien `DirectWorld-*.jar` de `plugins`, puis dépose le nouveau. Jamais les deux ensemble.
4. Redémarrage, puis `/directworld verifier`.

Les zones, les plans, les poses et les meubles créés sont gardés : ne touche pas au dossier `plugins/DirectWorld`.

## Mettre Minecraft ou un plugin à jour

Sauvegarde d'abord. Une nouvelle version de Minecraft : attends que WorldEdit et le plugin de meubles l'annoncent. Ensuite `verifier`, puis une pose et une
annulation dans un coin vide. Une erreur `NoSuchMethodError` : `adapter.md`.

## Revenir en arrière

- **Une pose** : `/directworld annuler <nom>`, même après un redémarrage. Les blocs d'avant reviennent, le contenu des coffres tombe au sol.
- **Une version** : serveur arrêté, remettre l'ancien jar de `directworld_ancien`, enlever le nouveau. Même chose pour le module Blender, avec l'ancien zip.
- **Toute la map** : seulement avec la sauvegarde de la personne. DirectWorld n'en fait pas.

## Désinstaller

Dis-lui ce qui disparaît, et attends son accord à chaque étape.

1. `/directworld liste`. Ce qu'elle veut enlever de la map : `/directworld annuler <nom>`, **avant** de retirer le plugin. Le reste peut rester posé.
2. Les meubles créés dont elle ne veut plus : `/directworld retirer <id>`. Ceux qu'elle garde continuent sans DirectWorld : ils appartiennent au plugin de meubles.
3. Serveur arrêté : retirer `DirectWorld-*.jar` de `plugins`. Garder `plugins/DirectWorld` quelque temps : c'est lui qui permet d'annuler.
4. Blender : Préférences, Extensions, DirectWorld, « Désinstaller ».
5. Accès à distance : `rclone config`, « Delete », le nom `directworld`.

**Ne retire pas CraftEngine ou Oraxen** tant que des meubles sont posés : ils deviendraient invisibles ou inutilisables.
