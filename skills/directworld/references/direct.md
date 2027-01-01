# Le meuble se construit sous ses yeux

Carte « En direct avec Claude » du panneau Blender (« Live with Claude »). Tu écris un fichier JSON sur son PC, Blender construit le meuble élément par
élément dans la fenêtre déjà ouverte. Ni script à coller, ni connecteur. Il faut seulement que tu écrives des fichiers **sur le PC où Blender est ouvert**.

## Avant de commencer

Lis `~/DirectWorld/direct/etat.json` (le « Dossier de travail » des préférences du module, s'il a été changé).

- `"actif": true` et une `heure` de moins de 30 secondes : il écoute. `minecraft` : la version du serveur si une zone est ouverte ; `serveur` : l'envoi est réglé ;
  `nom_serveur` : celui qui est choisi dans Blender ; `serveurs` : tous ceux de la liste.
- Sinon, dis-le en une phrase : « Ouvre Blender, touche N, onglet DirectWorld, et allume “En direct” : tu le verras se construire. » Continue dès que c'est fait.
  Ne l'allume pas à sa place. Elle ne veut pas, ou tu n'as pas accès à son PC : `atelier.fabriquer`, comme dans `meubles.md`.

## Écrire le meuble

`~/DirectWorld/direct/<nom>.json`, en UTF-8. Mêmes mesures et mêmes mots que `atelier.fabriquer` (lis `meubles.md` : méthode, recettes, proportions), en JSON :

```json
{"nom": "Tabouret", "categorie": "Salon", "reglages": {"clic": "asseoir"}, "fini": false,
 "matieres": {"bois": {"couleur": "#9a6a3a", "grain": 0.08},
              "coussin": {"dessin": ["rrrr", "rRRr", "rrrr"], "couleurs": {"r": "#a02020", "R": "#c03030"}}},
 "cubes": [{"nom": "Pied", "de": [4, 4, 0], "a": [6, 6, 7], "matiere": "bois"},
           {"nom": "Assise", "de": [3, 3, 7], "a": [13, 13, 9], "matiere": "bois", "faces": {"dessus": "coussin"}}]}
```

1. **Par parties, pour qu'elle n'attende pas** : d'abord la structure, 4 à 8 cubes, avec `"fini": false`. Puis ajoute la suite dans le même fichier, à la fin de
   `cubes`. À la dernière partie, `"fini": true`. Range les cubes dans l'ordre où on le fabriquerait : pieds, corps, détails.
2. **Lis `retour.json`** (attends une dizaine de secondes ; `fichier` doit être le tien, `heure` récente) : `construit` (`controle` : ce qui cloche ; `image` : le meuble vu de
   quatre côtés, **ouvre-la**), `refuse` (`raison` : ce qu'il faut corriger), `annule` (elle a fait Ctrl + Z : demande-lui ce qui ne va pas).
3. **Corrige toi-même** ce qui cloche, puis dis-lui en une phrase qu'il est prêt, et demande si elle veut une retouche.

**Une retouche** (« plus foncé », « plus large ») : change le même fichier, garde le même `nom` et l'ordre des cubes. Seul ce qui change se refait, au même
endroit, même si elle l'a déplacé. Renvoyée en jeu, elle change aussi les exemplaires déjà placés dans Blender. Ctrl + Z enlève la dernière version. Un autre meuble : un autre fichier, un autre `nom`.

Seulement des données : un mot inconnu, du code ou un nombre impossible sont refusés, et rien ne bouge dans sa scène. Les limites : 512 cubes,
512 matières, 128 × 128 lettres par dessin, 40 lettres pour un nom, 160 pixels de coordonnée, 1 Mo par fichier. Deux pièces de même taille ? Donne-leur la même
matière : le meuble est plus léger en jeu, et plus court à écrire.

**Sa catégorie** : Salon, Chambre, Cuisine, Salle de bain, Bureau, Éclairage, Rangement, Extérieur, Plantes, Commerce ou Décoration. Écris-la toujours : des toilettes vont dans
`Salle de bain`, une table dans `Salon` ou `Cuisine` selon la pièce. Oubliée, elle est devinée par le nom. Elle range le meuble dans Blender, et dans le menu `/ce` de CraftEngine :
dans la catégorie du serveur qui porte déjà ce nom, sinon dans une nouvelle. Oraxen garde son propre menu.

## L'envoyer en jeu

1. Relis `etat.json`, puis demande, avec le nom du serveur choisi : « Je l'envoie sur « Survie » ? » Si `clic` vaut `commande`, montre la commande. **Attends son oui**, pour ce meuble et cette version. Elle peut aussi cliquer
   « Envoyer sur « … » » elle-même.
2. Après son oui seulement, écris `~/DirectWorld/direct/envoyer.json` : `{"nom": "Tabouret", "serveur": "Survie"}`, le nom
   pour lequel elle a dit oui. C'est Blender qui envoie. Un autre serveur est choisi entre-temps ? Il refuse : demande-lui de choisir le bon en haut du panneau, tu ne le fais pas pour elle.
3. `retour.json` dit `attend` si elle a coché « Demander avant chaque envoi » : dis-lui de cliquer « Envoyer sur « … » » dans Blender ; `pas_envoye` : elle a refusé, n'insiste pas.
   Il dit enfin `envoye`, ou `erreur` et sa `raison` (« Un envoi est déjà en cours » : réessaie).
4. Dis-lui : « Dans le jeu, clique **Le recevoir** dans le tchat : tu l'auras en main. » Le message arrive en moins de dix secondes aux joueurs qui ont le droit
   `directworld.admin`. Rien ne s'ajoute sans ce clic, car chaque ajout recharge le pack de tous les joueurs. Raté ? `/directworld recevoir <id>`.
5. Après son clic, `retour.json` dit `au_catalogue`, avec la `categorie` : il est aussi dans le catalogue de Blender, sans rouvrir la zone. Dis-le-lui, et propose de le placer.
   `zone` à `false` : aucune zone de ce serveur n'est ouverte, qu'elle en ouvre une. Rien après trente minutes : le bouton « Actualiser » le prend.

Il faut le plugin DirectWorld 0.10.0 ou plus sur le serveur. En 0.9 : il n'entre pas tout seul au catalogue de Blender (`/directworld exporter`, puis Ouvrir). Plus ancien : pas de message, `/directworld ajouter <id>` puis `/directworld donner <id>`.
