# Adapter à un serveur

Travaille sur une copie du code : `python outils/installer.py --code <dossier neuf>`. Une seule règle : **ne suppose aucune méthode**. Lis-la dans le jar installé sur le serveur
(`javap -cp plugin.jar nom.de.Classe`) ou dans la documentation du plugin, puis compile.

## Autre version de Minecraft

1. `gradle.properties` : `paper` (liste : https://repo.papermc.io/repository/maven-public/io/papermc/paper/paper-api/maven-metadata.xml),
   `worldedit`, `oraxen`, `craftengine`, et `java` (21 jusqu'à 1.21.11, 25 pour 26.1 et plus : la version doit être installée).
2. `./gradlew build` (Gradle lui-même tourne avec Java 21). Le jar est dans `build/libs/`.

| Minecraft | paper | worldedit | java | état |
|---|---|---|---|---|
| 1.21.4 | 1.21.4-R0.1-SNAPSHOT | 7.3.10 | 21 | essayé |
| 1.21.11 | 1.21.11-R0.1-SNAPSHOT | 7.3.17 | 21 | essayé, aussi avec 7.4.2 à 7.4.6 |
| 26.2 | 26.2.build.135-stable | 7.4.5 | 25 | essayé |

**Avant 1.21.4**, il y a plus de travail : les objets n'ont pas encore de définition dans le pack (`assets/…/items/`). Il faut lire les
`overrides` et `custom_model_data` des modèles, dans `Oraxen.java`, `OraxenVues.java` et, côté Blender, `modeles.faces_objet`.
Jamais essayé : préviens la personne, propose plutôt une mise à jour du serveur.

## Autre plugin de meubles

Tout passe par une interface, `meubles/Meubles.java` ; le reste du plugin n'a pas à changer. `Oraxen.java` et `CraftEngine.java` servent d'exemples ; s'il y a les deux plugins, Oraxen passe devant.

1. Ajoute le plugin en `compileOnly` dans `build.gradle.kts` (son dépôt Maven, ou `files("…/plugin.jar")`), et en `softdepend`
   dans `plugin.yml`.
2. Écris la classe, inscris-la dans `DirectWorld.trouver()`.
3. Dans l'ordre, en essayant à chaque pas sur un serveur vide :

| Méthodes | Donne |
|---|---|
| `catalogue`, `fiche` (sans `vues`) | la liste dans Blender, en boîtes grises |
| `poser`, `id`, `retirer`, `tournees` | poser et annuler. Un contenu (coffre) ne se perd jamais |
| `objet`, `ids` | `/directworld donner` : l'objet à poser à la main |
| `annoncer` | un meuble cliquable le reste : regarde si l'API envoie elle-même l'évènement de pose |
| `racine` | sa case, si l'entité est décalée |
| `pack`, `vues`, `vue` | l'aspect exact |
| `occupees`, `Fiche.cases` | la place prise, si le plugin ne pose pas de barrières (CraftEngine a des boîtes de collision) |
| `ajouter`, `oublier`, `ajoute` | les meubles créés dans Blender. Sinon : `throw new IOException("pas encore possible avec …")` |

**L'aspect** (`Vue`) : le modèle, la position d'affichage (`fixed`, `head`, `none`…) et une matrice, colonne par colonne. Pour une entité
`item_display`, elle suit le jeu : lacet et tangage, translation, rotation gauche, échelle, rotation droite, demi-tour (voir
`OraxenVues.affiche`). Le plus sûr : pose le meuble, lis l'entité (`vue`), et fais dire la même chose au catalogue (`vues`).
`essai/4_apercu.py` compare les deux.

**CraftEngine** : les objets qui tournent, les textes, les blocs et les porte-armures d'un meuble ne sont pas montrés dans Blender ; en jeu ils y sont.

**Meubles créés** : `Nouveau.pack()` donne les fichiers à mettre dans le pack et `Meubles.ecrire` les pose ; l'adaptateur n'écrit que ses réglages.
Un meuble lisse a sa propre définition d'objet : `Nouveau.definition()`, à donner au plugin comme `item_model`.

**Nexo** vient de la même famille qu'Oraxen et lui ressemble ; **ItemsAdder** a sa propre API et son dossier `contents/`. Aucun des deux
n'a été essayé ici.

**Plugin privé.** Avec son code ou son jar et l'accord de son auteur : même méthode. Sans rien : regarde ce que ses meubles laissent dans
le monde (`/data get entity @e[type=item_display,sort=nearest,limit=1]`). Tu pourras au mieux montrer et poser leur apparence ;
le clic, le coffre et la suite resteront à ce plugin. Dis-le.

## Essayer

`essai/LISEZMOI.md` : serveur vide sur ta machine, puis `1_poser.py` à `8_lisse.py`, et un joueur robot. La personne doit avoir
accepté le contrat de Minecraft (`eula.txt`). Ensuite seulement, son serveur de test, puis le vrai.
