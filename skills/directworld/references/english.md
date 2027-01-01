# La personne parle anglais (ou une autre langue)

Ces guides sont en français pour toi. À elle, dis tout dans sa langue, avec **les mots qu'elle voit à l'écran** :

- Plugin : chaque joueur lit selon la langue de son jeu, français ou anglais. La console suit la langue de Java. Les deux écritures des commandes marchent partout.
- Panneau Blender : français si Blender ou l'ordinateur est en français, sinon anglais. Pour changer : préférences du module, « Langue / Language », puis
  redémarrer Blender.
- La visite (`page/`) existe en français et en anglais, voix et images comprises. Elle choisit d'après la langue du navigateur ; un bouton en haut à droite en change. Titre de l'artefact en anglais : « DirectWorld tour ». Ne change pas ses fichiers.

| Commande | En anglais |
|---|---|
| `exporter` | `/directworld export <name>` |
| `poser`, `annuler` | `/directworld place <name>`, `/directworld undo [name]` |
| `ajouter`, `retirer` | `/directworld add <id>`, `/directworld remove <id>` |
| `recevoir` | `/directworld get <id>` |
| `donner` | `/directworld give <id> [player] [amount]` |
| `liste`, `verifier` | `/directworld list`, `/directworld check` |

Elle peut aussi te dire `/directworld install` : c'est « installer ».

La question du début, en anglais : « How would you like to install DirectWorld? 1. **With the visual guide** (recommended): a private page, with a voice, that shows each step. To follow
the installation, it keeps your answers and the progress in a small database only you can read, and its buttons can send me a message. Its code comes from the DirectWorld repository.
2. **Here, in the conversation**: no page, I guide you in writing. »

Sur la page, en anglais : « Claude, start to finish » ou « Me, guided », « Start the installation », « Connected », « Add them ».

| Dans Blender | En anglais |
|---|---|
| Zone, Actualiser, Ouvrir, Couper à | Area, Refresh, Open, Cut at |
| Catalogue du serveur, Ajouter dans la zone, Au pixel près | Server catalogue, Add to the area, Pixel precise |
| Meuble choisi, Déplacer, Supprimer | Selected item, Move, Delete |
| Rangement, Trier avec Claude, Trier à la main | Sorting, Sort with Claude, Sort by hand |
| Envoyer en jeu, Envoyer sur « … » | Send to the game, Send to "…" |
| Nouveau meuble | New furniture |
| En direct avec Claude, En direct : allumé | Live with Claude, Live: on |
| Pause, Tout montrer, Envoyer en jeu | Pause, Show everything, Send to the game |
| Dans le tchat du jeu : Le recevoir, Plus tard | Get it, Later |
| Se pose : au sol, au mur, au plafond | Goes on: floor, wall, ceiling |
| Au clic : rien, s'asseoir, ouvrir un coffre, lancer une commande | On click: nothing, sit down, open a chest, run a command |
| Serveur, Ajouter un serveur…, Changer son accès… | Server, Add a server…, Change its access… |
| Renommer…, Retirer de la liste… | Rename…, Remove from the list… |
| Cette pièce vient de « … » | This room comes from "…" |

Tout le reste (sans `source/` si tu lis le dépôt GitHub) : `source/blender/directworld/langue.py` et `source/src/main/resources/anglais.json` (chaque phrase française et son anglais).

Dans `atelier.fabriquer`, les mots-clés restent en français (`matiere`, `dessus`, `pose='mur'`, `clic='asseoir'`…). Seuls le nom et les objets sont à
mettre dans la langue de la personne. Catégories : Living room, Bedroom, Kitchen, Bathroom, Office, Lighting, Storage, Outdoor, Plants, Shop,
Decoration (ou leur nom français).
