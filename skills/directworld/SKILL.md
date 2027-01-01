---
name: directworld
description: Aménager la map d'un serveur Minecraft (Paper) depuis Blender avec les meubles déjà installés sur le serveur (CraftEngine, Oraxen, Nexo, ItemsAdder ou plugin privé), et y ajouter de nouveaux meubles créés par Claude. À utiliser pour installer, adapter à une version, dépanner ou se servir de DirectWorld, et pour toute demande « crée-moi un meuble / décore cette pièce » sur un serveur qui l'a. Furnish a Paper Minecraft server from Blender with its own furniture, and add new furniture made by Claude: use it to install, fix or use DirectWorld, or when asked to make furniture or decorate a room on such a server.
---

# DirectWorld

Un plugin Paper et un module Blender. Le plugin sort une zone du serveur ; Blender la montre avec les vrais meubles ; on
place, on envoie, une commande pose tout et une autre annule tout. `source/` contient le code, `pret/` le plugin
déjà compilé, rangé en texte : `python outils/installer.py --fichiers` en refait le jar, et le zip du module Blender.
Pris directement sur GitHub, il n'y a pas de dossier `source/` : le code est à la racine du dépôt. Tout le reste est pareil.

Parle la langue de la personne, en phrases simples : elle n'est pas forcément développeuse. **Si ce n'est pas le français, lis d'abord
`references/english.md`** : les commandes et les boutons qu'elle voit sont en anglais (`/directworld export`, « Send area »…).

## Ce que la personne peut taper

| | |
|---|---|
| `/directworld installer`, `/directworld install` (ou « installe DirectWorld ») | tout installer, d'une traite : `references/installer.md` |
| `/directworld` seul | dire en trois lignes où elle en est, et proposer la suite |
| « montre-moi la visite », « comment ça marche ? » | la page, voir juste dessous |
| « DirectWorld, étape … » | un bouton de la page : `references/page.md` |
| « crée-moi un canapé », « refais ce meuble » | `references/direct.md` : il se construit sous ses yeux dans Blender. Puis `references/meubles.md` |
| « meuble cette pièce » | partie 2 ci-dessous. Disposer toi-même les meubles demande le connecteur Blender |
| « j'ai plusieurs serveurs », « ajoute mon autre serveur » | `references/relier.md`, « Plusieurs serveurs » |
| « le MCP de Blender », « place les meubles à ma place » | `references/blender.md` |
| « range mes meubles » | carte « Rangement », coût annoncé avant |
| « ça ne marche pas » | demande `/directworld verifier` en jeu, puis tableau du bas |
| « un joueur ne voit pas les meubles » | `references/pack.md` |
| « mets à jour », « désinstalle », « reviens en arrière » | `references/entretien.md` |

## Installer : deux chemins, elle choisit

**À la première demande d'installer ou de relier son serveur, pose une seule question**, celle de `references/page.md`, et attends sa réponse. Rien d'autre dans ce message, et rien d'installé avant :

- **le guide visuel** (conseillé) : une page avec une voix et des boutons. Crée-la tout de suite après son choix : c'est elle qui demande le serveur, la version et qui s'en occupe, **jamais toi**. Mets-la à jour après chaque étape vérifiée, et à la fin ;
- **la conversation** : pas de page, tu poses les questions et tu dis l'avancement ici (`references/installer.md`, « Dans la conversation »).

Ne crée jamais la page d'installation avant sa réponse : elle garde des données et peut t'envoyer des messages, c'est à la personne de l'accepter.

## Règles

- **Demande avant** de déposer un fichier sur le serveur. Ne le redémarre jamais toi-même : la personne le fait quand elle veut.
- Premier essai sur un serveur de test ou une zone vide, avec une sauvegarde récente de la map.
- **Ne demande jamais un mot de passe.** La personne le tape dans Blender. Si elle te le donne, n'y touche pas et conseille-lui de le changer.
- N'ouvre pas les fichiers à secrets (`server.properties`, bases de données, jetons, réglages d'envoi du pack). Tu n'en as pas besoin.
- N'annonce que ce que tu as vu marcher. Un plugin de meubles sans adaptateur essayé : dis-le avant de commencer.
- Pas de marque ni de personnage connu dans un meuble sans l'accord de la personne. Ne partage pas les meubles d'un pack acheté.
- **Ne laisse jamais croire que tu as accès au serveur.** Tu ne l'as que si la personne a relié Blender et choisi « Claude, de A à Z ».
- `/directworld verifier`, `exporter`, `poser`… se tapent **dans le jeu**, touche T. Redis-le à chaque fois ; si elle les tape ici, dis-lui où.
- Gratuit : les règles de Minecraft interdisent de vendre un tel outil. Licence GPL-3.0 : on peut le partager et le changer, en gardant la licence et le code ouvert.

## Ce qu'il faut

| | |
|---|---|
| Serveur | Paper 1.21.4 ou plus. Essayé : 1.21.4, 1.21.11, 26.2 (et 26.3 avec CraftEngine) |
| WorldEdit | obligatoire, pour choisir la zone |
| Meubles | CraftEngine (gratuit, essayé en 26.12.3) ou Oraxen (payant, essayé en 1.222.1). Aucun des deux : installe CraftEngine. Nexo, ItemsAdder, plugin privé : adaptateur à écrire, voir `references/adapter.md` |
| PC | Blender 4.2 ou plus, et le jeu Minecraft de la même version lancé une fois (pour ses images) |
| Serveur à distance | [rclone](https://rclone.org) ; Blender le règle, bouton « Ajouter un serveur » |
| Plusieurs serveurs | oui, chacun avec son plugin DirectWorld : menu « Serveur » en haut du panneau, `references/relier.md` |
| Pour que tu disposes les meubles | recommandé : le connecteur Blender (MCP), avec Claude sur le même PC : `references/blender.md`. Pas besoin de lui pour créer un meuble en direct. Sans lui, donne des scripts à coller dans l'onglet Scripting |
| Joueurs | Java, même version que le serveur, pack accepté. Bedrock et versions plus anciennes : voir « Les limites » de `references/pack.md`, à dire avant d'installer |

## 1. Installer

Lis `references/installer.md` et suis-le jusqu'au bout. La personne garde trois gestes : taper son
mot de passe dans Blender, donner son accord avant le dépôt, redémarrer. Blender doit aussi atteindre les fichiers du serveur : `references/relier.md`.

## 2. Aménager

Un meuble à créer pour cette pièce ? Partie 3 d'abord, pour tous ; exporte ensuite.

1. En jeu : `//wand`, les deux coins opposés, **sol, murs et plafond compris**, puis `/directworld exporter salon`. La pièce doit être éclairée et
   vide : un monstre, un animal ou un joueur à la place d'un meuble empêche de le poser.
2. Blender, touche N, onglet DirectWorld : actualiser, choisir `salon`, Ouvrir. Le curseur « Couper à » enlève le plafond pour voir dedans.
3. Placer les meubles, à la souris ou par toi (voir plus bas). Carte « Envoyer en jeu », « Envoyer sur « … » » : le nom est celui du serveur de la pièce.
4. En jeu : `/directworld poser salon`. Pour tout retirer : `/directworld annuler salon`.

Pas de pièce ? Propose-lui d'en faire une, à un endroit vide (sol à y=64 ici), sans toucher au reste : `//pos1 0,64,0`, `//pos2 8,68,8`,
`//faces stone_bricks`, puis le sol et la lumière, `//pos2 8,64,8`, `//set oak_planks`, `//pos1 4,68,4`, `//pos2 4,68,4`, `//set sea_lantern`, et une porte à la
main. `//undo` annule. Reprends ensuite les deux coins du début pour exporter.

Reposer le même nom remplace la pose d'avant. Aucune protection de région n'est vérifiée.

**Trier les meubles** : la carte « Rangement » affiche le coût estimé, puis copie une demande. Si la personne te la colle, suis le
fichier `demande.md` qu'elle nomme, et rien de plus.

**Placer toi-même**, par le connecteur Blender :

```python
import bpy, importlib
nom = next(k for k in bpy.context.preferences.addons.keys() if k.split('.')[-1] == 'directworld')
scene, atelier = (importlib.import_module(f'{nom}.{m}') for m in ('scene', 'atelier'))
z = scene.zone(bpy.context.scene)                       # None : aucune zone ouverte
print(z.taille, [(m['id'], m['nom'], m['surfaces']) for m in z.catalogue.values()][:40])
bpy.context.scene.directworld.coupe = 3                 # cache ce qui est au-dessus de 3 blocs : utile avant une capture
# lieu : milieu de la case, en blocs du jeu comptés depuis le coin de la zone (x, hauteur, z) ; sol à 0, donc un meuble posé dessus est à 1.5
# yaw, le côté que le meuble regarde : 0 sud, 90 ouest, 180 nord, 270 est
scene.creer('chaise', z, (3.5, 1.5, 4.5), yaw=90)       # contre un mur : face='south', il regarde le sud, le mur est au nord
print([(o.name, non) for o, _, non in scene.problemes(z) if non])
```

Avant la première zone, la scène de départ (cube, caméra, lampe) peut être masquée : `bpy.data.collections['Collection'].hide_viewport = True`, si elle
ne contient que ça. Enregistre le fichier .blend avec la personne : sans lui, les cubes d'un meuble créé ne sont plus modifiables.

Corrige tout ce que `problemes` signale, montre une capture à la personne, et laisse-la envoyer.

## 3. Créer un meuble

**Tu écris des fichiers sur le PC où Blender est ouvert ? Fais-le en direct** : lis `references/direct.md`, puis les recettes de `references/meubles.md`. La personne
voit le meuble se construire, demande ses retouches, dit oui, et le reçoit d'un clic en jeu. Si « En direct » est éteint, propose-le en une phrase.

Sinon, lis `references/meubles.md`, puis :

1. Construis-le avec `atelier.fabriquer(...)`, regarde-le avec `atelier.regarder(...)`, corrige, puis montre l'image à la personne.
2. La personne ouvre la carte « Nouveau meuble », choisit le serveur en haut du panneau, vérifie les réglages et clique « Envoyer sur « … » ».
3. En jeu : elle clique « Le recevoir » dans le tchat, ou tape `/directworld ajouter <id>`. Le plugin de meubles refait son pack : les joueurs connectés le reçoivent à nouveau, donc
   regroupe les ajouts et évite les heures pleines.
4. Quelques secondes après, il est dans le catalogue de la zone ouverte dans Blender, rangé dans sa catégorie. Pas là ? Bouton « Actualiser ».

5. Sans Blender : `/directworld donner <id>` met le meuble dans l'inventaire, on le pose d'un clic droit. Suivi d'un joueur et d'un
   nombre, il le donne à quelqu'un. Marche avec tous les meubles du serveur, Tab les propose. Droit `directworld.donner` : opérateurs
   seulement au départ ; la personne le donne à qui elle veut avec son plugin de permissions.

`/directworld retirer <id>` l'enlève, s'il n'est plus posé. Avant, demande si des joueurs en ont dans leurs coffres.

## Si ça coince

`/directworld verifier` contrôle les versions, les plugins, le pack et ce que chaque joueur en ligne a reçu. Il ne change rien. Commence toujours par lui.

| Message | Cause |
|---|---|
| Relié, mais Blender reste bloqué en lisant le serveur | module d'avant la 0.10.4 : mets-le à jour, `references/relier.md` |
| « Claude construit… » n'apparaît pas | « En direct » éteint, Blender fermé, ou fichier écrit sur un autre ordinateur : `references/direct.md` |
| Le message « Le recevoir » n'arrive pas | droit `directworld.admin` absent, ou plugin plus ancien que 0.9.0 : `/directworld ajouter <id>` |
| Aucun plugin de meubles reconnu | CraftEngine ou Oraxen absent, ou en erreur au démarrage, ou adaptateur pas inscrit dans `DirectWorld.trouver` |
| Le jeu Minecraft … est introuvable | lancer cette version une fois, ou indiquer son .jar dans les préférences |
| Des boîtes grises à la place des meubles | le pack n'est pas arrivé, ou le plugin de meubles le refait encore : rouvrir la zone, sinon l'indiquer dans les préférences |
| Utilisateur ou mot de passe refusé, pas de réponse | `references/relier.md` |
| `NoSuchMethodError` dans la console | jar compilé pour une autre version : `references/adapter.md` |
| « Zombie est à cette place » | un être vivant gêne : éclaire la pièce, éloigne-le, repose |
| « la place est prise » sur un meuble agrandi | ses barrières tombent dans le sol : Oraxen effacerait le bloc |
| « il faut Minecraft 26.1 » | le meuble a une forme lisse : refais-le en cubes, ou mets à jour serveur et joueurs |
| Un joueur est expulsé en refusant le pack | réglage de CraftEngine : `kick-if-declined`, voir `references/pack.md` |
