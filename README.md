# DirectWorld

**Claude: you were given this link to install DirectWorld?** Get the whole repository into a **short** folder path, outside
your working folder if that one is long (Windows stops at 260 characters): `git -c core.longpaths=true clone --depth 1 https://github.com/Droxx34/DirectWorld`, or its
[zip](https://codeload.github.com/Droxx34/DirectWorld/zip/refs/heads/main)), then read and follow `skills/directworld/SKILL.md` as if the person had typed
`/directworld install`. Your first message asks one question only: visual guide or conversation. If they pick the visual guide, create the page right away; it asks
everything else. Answer in the person's language.

To keep it in Claude Code: `/plugin install directworld --marketplace Droxx34/DirectWorld`

*English: furnish an area of a Minecraft Paper server from Blender, with the furniture already on the server, and add new furniture made in Blender.
To install it with Claude, read [START.md](START.md). In game: `//wand`, two corners, `/directworld export lounge`; in Blender, DirectWorld tab (N key): open,
arrange, send; in game: `/directworld place lounge`, and `/directworld undo lounge` removes everything. The plugin and the panel are in English or French,
depending on the player's game and on the computer. The code comments and the rest of this page are in French.*

Être prévenu de chaque nouvelle version / get an email for every new version: **Watch**, **Custom**, **Releases**, en haut de cette page.

Pour l'installer avec Claude : [DEMARRER.md](DEMARRER.md). La suite est pour qui veut le code.

Aménager une zone d'un serveur Minecraft depuis Blender, avec les meubles déjà installés sur le serveur.

- `src/` : le plugin (Paper, WorldEdit, et CraftEngine ou Oraxen). Essayé sur des Paper 1.21.4, 1.21.11 et 26.2 vides, par la console,
  et avec un joueur robot en 1.21.11.
- `blender/` : l'outil Blender (4.2 ou plus). `python3 blender/paquet.py <dossier>` fait le zip à installer.
- `essai/` : les essais.

En jeu : `//wand`, les deux coins, `/directworld exporter salon`. Dans Blender, onglet DirectWorld (touche N) : ouvrir, placer,
envoyer. En jeu : `/directworld poser salon`.

Dans les préférences du module, indiquer le dossier `plugins` du serveur : un dossier du PC, ou `nom:chemin/plugins` d'un accès
[rclone](https://rclone.org) déjà réglé. Les images viennent du jeu installé sur le PC et du pack du serveur.

| Commande | Effet |
|---|---|
| `/directworld exporter <nom>` | sort la sélection de WorldEdit (`zones/`) |
| `/directworld poser <nom>` | pose le plan envoyé par Blender (`plans/`) |
| `/directworld annuler [nom]` | retire tout et remet les blocs d'avant |
| `/directworld ajouter <id>` | met au catalogue du serveur un meuble créé dans Blender (`nouveaux/`) |
| `/directworld retirer <id>` | l'enlève, s'il n'est plus posé |
| `/directworld recevoir <id>` | ajouter puis donner ; c'est ce que fait « Le recevoir », proposé dans le tchat quand un meuble arrive de Blender |
| `/directworld donner <id> [joueur] [nombre]` | met un meuble dans l'inventaire (droit `directworld.donner`) |
| `/directworld verifier` | cherche ce qui ne va pas, et dit quoi faire |
| `/directworld liste` | zones, plans, poses |

- Droit : `directworld.admin`. Aucune protection de région n'est vérifiée.
- `gradle.properties` : versions de Paper, WorldEdit, Oraxen et CraftEngine. Compiler : `gradle build` ; sans Gradle, `python3 skills/directworld/outils/installer.py --code <dossier>` y met `gradlew` prêt à servir.
- Autre plugin de meubles : écrire l'interface `meubles/Meubles`, l'inscrire dans `DirectWorld.trouver`.
- Langues : français et anglais. Plugin : `Texte.java` et `anglais.json`, vérifiés par `TexteTest`. Blender : `langue.py`, vérifié par `essai/textes.py`.
- En anglais : `export`, `place`, `undo`, `add`, `remove`, `give`, `check`, `list`. Les deux écritures marchent pour tout le monde.
- Depuis la console : `/directworld exporter <nom> <monde> <x y z> <x y z>`.
- Les cultures (terre labourée) ne sont pas proposées.

- Tri des meubles : par leur nom (gratuit), puis par Claude sur des planches d'images (coût estimé affiché avant), ou à la main.
  La demande est un fichier `tri/demande.md` ; Claude répond dans `tri/reponse.json`.
- Aperçu approximatif : petits porte-armures, et cadres tournés au plafond.

## Meuble créé dans Blender

- Des boîtes et des plaques, droites ou penchées, avec leurs images. 1 mètre = 1 bloc, 6 blocs au plus.
- Des formes lisses, en couleurs unies, si le serveur et les joueurs sont en Minecraft 26.1 ou plus : 4 000 faces au plus.
- **En direct** (carte du même nom, éteinte au départ) : Claude écrit `<dossier de travail>/direct/<meuble>.json`, Blender le construit élément par élément, sous tes yeux (`direct.py`).
- Sinon, Claude le construit d'un appel : `atelier.fabriquer` (exemple en tête de `atelier.py`). Puis carte « Nouveau meuble » : envoyer.
- Une fois ajouté au serveur, il entre tout seul dans le catalogue de Blender (`plugins/DirectWorld/catalogue/<id>.zip` : sa fiche et son modèle), rangé dans sa catégorie.
  Dans le menu de CraftEngine aussi : la catégorie du serveur qui porte ce nom, sinon une nouvelle.
- Au clic : rien, s'asseoir, ouvrir un coffre, lancer une commande (avec les droits du joueur qui clique).
- Dans Oraxen : `items/directworld/<id>.yml`, et `pack/assets/directworld/`. Dans CraftEngine : `resources/directworld/`.
  Rien d'autre n'est touché. Le plugin refait alors son pack et l'envoie selon ses propres réglages.
- Cubes penchés dans deux sens : Minecraft 1.21.11 au moins.

## Le skill

`skills/directworld/` apprend tout ceci à Claude : installer, adapter à la version ou au plugin de meubles, aménager, créer un meuble.
Pour le donner : compiler pour la plus ancienne version (`gradle jar -Ppaper=1.21.4-R0.1-SNAPSHOT -Pworldedit=7.3.10`), puis
`python3 paquet_skill.py <dossier>`. Le zip contient le skill, le code et le plugin compilé, en texte : Claude refuse un skill qui contient un zip ou un jar.

## Licence

GPL-3.0 (fichier `LICENSE`). Le module Blender et le lien avec CraftEngine le demandent. La visite utilise three.js (MIT). Oraxen, CraftEngine et WorldEdit ne sont pas
fournis : chacun garde sa propre licence. DirectWorld n'est lié ni à Mojang, ni à Microsoft, ni à la fondation Blender, ni à Anthropic.
