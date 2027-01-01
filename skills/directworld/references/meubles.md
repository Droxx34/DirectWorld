# Créer un meuble

Minecraft montre sans mod des **boîtes** et des **plaques**, droites ou penchées. Une boule se fait en trois boîtes croisées, un tube en deux
boîtes tournées de 45°. À partir de Minecraft 26.1, de vraies formes lisses sont possibles : voir la fin.

**Claude est sur le même PC que Blender : passe par `direct.md`**, le meuble se construit sous les yeux de la personne. Mêmes mots qu'ici, en JSON (`tour`, `de`
et `a` en listes). Sans accès à son PC, ce script :

```python
import bpy, importlib
nom = next(k for k in bpy.context.preferences.addons.keys() if k.split('.')[-1] == 'directworld')
atelier = importlib.import_module(f'{nom}.atelier')
atelier.fabriquer("Tabouret",
    {'bois':    {'couleur': '#9a6a3a', 'grain': .08},
     'coussin': {'dessin': ["rrrrrrrr", "rRRRRRRr", "rRRRRRRr", "rrrrrrrr"], 'couleurs': {'r': '#a02020', 'R': '#c03030'}}},
    [dict(de=(4, 4, 0), a=(6, 6, 7), matiere='bois'),   dict(de=(10, 4, 0), a=(12, 6, 7), matiere='bois'),
     dict(de=(4, 10, 0), a=(6, 12, 7), matiere='bois'), dict(de=(10, 10, 0), a=(12, 12, 7), matiere='bois'),
     dict(de=(3, 3, 7), a=(13, 13, 9), matiere='bois', faces={'dessus': 'coussin'})],
    categorie='Salon', clic='asseoir')
```

- Unité : le pixel, 16 par bloc. x vers la droite, y vers le fond, z en haut. **L'avant est du côté y = 0.**
- `faces` : `avant`, `arriere`, `gauche`, `droite`, `dessus`, `dessous`. `tour=(x, y, z)` : degrés autour du centre du cube.
- `grain` : .04 à .1 donne l'air Minecraft. Un `dessin` s'étire sur toute la face : fais-le aux dimensions de la face, une lettre
  par pixel (deux par pixel si le détail compte). Couleurs sur 8 chiffres (`#rrggbbaa`) pour la transparence.
- `lieu=(-3, 0, 0)` : où le construire dans Blender, en blocs. Mets-le à côté de la zone ouverte : c'est un modèle, pas un meuble posé.
- Refaire avec le même nom remplace le meuble : corrige l'appel, ne bricole pas les objets un par un.

Réglages : `pose` ('sol', 'mur', 'plafond'), `solide` (True), `clic` ('rien', 'asseoir', 'coffre', 'commande'), `rangees` (1 à 6),
`commande` (sans « / » ; `<player>` : le joueur). La commande part avec les droits du joueur qui clique, jamais ceux de la console.
Catégories : Salon, Chambre, Cuisine, Salle de bain, Bureau, Éclairage, Rangement, Extérieur, Plantes, Commerce, Décoration.

## La méthode

1. **Comprendre** : à quoi il sert, contre un mur ou non, le style de la pièce. Une photo aide : relève les proportions, pas la marque.
2. **Les volumes** : 5 à 10 cubes, une seule couleur par matière.
3. **Regarder** : `print(atelier.regarder(r'…/vue.png', obs, '1.21.11'))`, où `obs` est ce que rend `fabriquer`, et la version est celle du serveur.
   L'image montre quatre côtés, comme le jeu ; la liste dit ce qui cloche (faces qui clignotent, trop grand, angle impossible). Ouvre l'image.
4. **Corriger** : les proportions d'abord, ensuite seulement les détails. Refais 3 après chaque passage. Deux ou trois passages suffisent.
5. **Montrer** l'image à la personne. Elle décide.

Pars d'un exemple proche : `exemples/meubles.py` en contient dix, contrôlés (canape, fauteuil, lit, lampadaire, bibliotheque, plante, bureau, evier,
table_basse, suspension). Lis seulement celui qu'il te faut (`grep -n "EXEMPLES\['lit'\]" -A 8`), change ses mesures, ses couleurs et ses détails.

## Les recettes

| Effet | Comment |
|---|---|
| Rond, tube, abat-jour | `rond(x, y, rayon, bas, haut, matiere)` des exemples : 4 boîtes croisées, 8 côtés |
| Coussin, tissu | une texture `coussin(clair, fonce)` : le bord plus sombre donne le volume. Pencher de 8 à 16° |
| Bois | `grain` .08, plateau plus clair que les pieds, un débord de 0,5 à 1 pixel |
| Métal | presque noir ou gris, `grain` .03 : la matière lisse se lit par contraste avec le bois |
| Verre, eau | couleur sur 8 chiffres (`#bfe3ea66`), en une seule plaque : deux vitres l'une derrière l'autre s'affichent mal |
| Écran, tableau, livres | un `dessin` sur la face avant, 12 à 16 lettres de large |
| Feuilles, rideaux, grilles | une plaque (`y` égal des deux côtés) avec des pixels `#00000000` ; 6 à 8 plaques penchées font une plante |
| Tiroirs, portes | une plaque de 0,5 pixel posée devant, 0,3 pixel de jour entre deux, une poignée |
| Même style pour une pièce | garde les mêmes matières (copie le dictionnaire), la même épaisseur de plateau et les mêmes pieds |

## Pour que ce soit réussi

- Mesures réelles : une assise à 7 à 10 pixels, une table à 12 à 16, une table basse à 7 à 9, un lit à 9 à 11, une étagère à 28 à 34.
- Trois ou quatre couleurs : une claire, une sombre, une vive en petite quantité.
- Des pieds ou un socle plus foncés posent le meuble au sol. Un objet dessus (livre, tasse, plante) le rend vivant.
- Casse la symétrie une fois : un coussin de travers, un livre penché.
- 10 à 40 cubes suffisent ; au-delà de 150, le jeu peine. Six blocs au plus de chaque côté.
- Deux faces au même endroit clignotent : décale l'une de 0,2 pixel.
- À partir de Minecraft 1.21.11, un cube peut pencher dans deux sens ; avant, un seul. Avant 1.21.6, de 22,5° en 22,5°.

## Des formes lisses

Un canapé aux bords ronds, une boule, un vrai cylindre : possible **sans mod si le serveur et tous les joueurs sont en Minecraft 26.1 ou plus**.
Demande-le avant. Un joueur plus ancien (ViaVersion) ne verrait pas le meuble. Sinon, reste en cubes.

```python
dict(de=(3, .5, 6), a=(17, 11, 10), matiere='bleu', arrondi=1.7)              # un coussin ; tour=(-10, 0, 0) pour un dossier
dict(de=(4, 4, 0), a=(12, 12, 1), matiere='bois', forme='cylindre')           # debout ; tour=(90, 0, 0) pour le coucher
dict(de=(3, 3, 8), a=(13, 13, 15), matiere='jaune', forme='boule')            # pas=12 : plus fin, plus lourd
```

- Mélange les deux : lisse pour ce qui est rond, cubes simples pour les pieds, l'écran, les dessins. **Une forme lisse n'a que des couleurs unies.**
- Un objet que la personne a modelé elle-même part tel quel, s'il est léger. Trop lourd : modificateur Décimer (Decimate) sur une copie.
- Vise moins de 1 500 faces ; 4 000 au plus. `arrondi` avec `pas=2` au lieu de 3 en enlève la moitié. `regarder(…, version)` les compte.
- Dans la main et l'inventaire, le joueur voit une image du meuble. Posé, il est en relief.
- Clic, siège, coffre et commande marchent comme pour les cubes.
- Essayé : trois meubles posés puis relus sans écart sur un serveur 26.2, avec CraftEngine et Oraxen, et acceptés par le code du jeu. Un canapé
  de ce genre a été vu dans le jeu en 26.2. Le poids de beaucoup de meubles lisses au même endroit n'a pas été mesuré : commence petit.
