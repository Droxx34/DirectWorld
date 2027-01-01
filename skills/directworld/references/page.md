# La page d'installation

Un artefact privé, fait des fichiers de `page/`, tous, sans les changer : `index.html`, images et voix. Titre : « Visite de DirectWorld » (« DirectWorld tour »
en anglais). La personne y répond, clique, et chaque bouton t'envoie un message.

## D'abord, son choix

Avant de créer quoi que ce soit, pose cette question, **et aucune autre**, puis **attends sa réponse**. Ni le serveur, ni la version, ni qui s'en occupe : c'est la page qui le demande. N'installe rien avant.

> Comment veux-tu installer DirectWorld ?
> 1. **Avec le guide visuel** (conseillé) : une page privée, avec une voix, qui montre chaque étape. Pour suivre l'installation, elle garde tes réponses et l'avancement dans une
>    petite base que toi seul peux lire, et ses boutons peuvent m'envoyer un message. Son code vient du dépôt DirectWorld.
> 2. **Ici, dans la conversation** : pas de page, je te guide par écrit.

- **1** : c'est son accord pour les deux capacités ci-dessous. **Crée la page tout de suite**, avant toute autre question et toute installation, et donne le lien. Elle l'a demandée : ne pose plus
  rien dans la conversation. L'installation commence quand elle clique « Lancer l'installation ».
- **2** : ne crée pas de page. `installer.md`, « Dans la conversation ». Ne repropose pas la page, sauf si elle la demande.
- **La page, mais sans la base ou les messages** : crée-la sans capacités, voir « Sans base ».

Elle a déjà choisi dans sa demande (« sans page », « avec le guide visuel ») ? Ne redemande pas le chemin. Mais dis toujours ce que la page garde et envoie, et attends son oui
avant d'activer les capacités. Elle veut seulement voir la visite, sans installer : crée la page sans capacités, sans question.

## La créer

Dans cet ordre : son choix, les 22 fichiers, les capacités, puis `etat/claude`.

1. Son choix, juste au-dessus. Jamais de capacité sans son oui.
2. Tu veux vérifier les fichiers avant ? C'est bien, et rapide : `index.html` est notre code, lisible. `three.min.js` est three.js 0.160.0, sans changement :
   `package/build/three.min.js` du paquet npm `three@0.160.0`, SHA-256 `170c6789f43217c96b3170f4b42fafe135de7f7cd48497a4218f9757ee1d49fa`. Une autre empreinte sous Windows :
   git a pu mettre des fins de ligne CRLF ; compare après les avoir remises en LF. Toujours différent : n'utilise pas la page, et dis-le.
   Mets la page en ligne comme artefact privé. Si l'outil demande un contrat : la version actuelle.
3. Elle a choisi le guide visuel : déclare `comments` avec `{}`, et `db` avec `{"rules":[{"path":"","read":"owner","write":"owner"}]}`.
   **Elle n'en veut pas, ou ton outil ne les a pas** : ne les déclare pas et passe au point 5. La page marche, mais elle ne peut pas te suivre : elle le dit, ses boutons copient la
   phrase à te coller, et la personne coche « C'est fait ». Voir « Sans base », plus bas.
4. Écris **tout de suite** dans sa base le document `etat/claude` : `{"mode":"pc"}` **seulement** si tu lances des commandes sur le PC de la personne
   (Claude Code en local ; pas une session « Cloud » ; vérifie : `installer.md`, partie 1), sinon `{"mode":"chat"}`. Avec `chat`, le choix « Claude, de A à Z » envoie la personne vers l'onglet Code.
   N'oublie pas `pc` quand c'est vrai. Si tu reçois quand même « Occupe-toi de tout » sans atteindre son PC : écris `chat`, et explique-lui en une ligne.
   Elle t'a dit d'elle-même où est son serveur, ou autre chose que la page demande ? Écris-le dans `etat/reponses`, pour que la page ne le redemande pas : `{"faits":{},"qui":"claude","ou":"loin","v":"1.21.11"}`, seulement ce que
   tu sais. `qui` : `claude` ou `moi` ; `ou` : `loin`, `pc` ou `rien` ; `v` : version de Paper.
5. Donne le lien, et dis en une ligne : « Réponds sur la page, je m'occupe de la suite. » Ne repose pas ses questions ici. Puis termine ta réponse : son clic te réveille.

Une seule page par conversation : si tu l'as créée ici, redonne-la. Une page d'une autre conversation ne te réveille pas : crée-en une neuve, et dis à la
personne de fermer l'ancienne. Pas d'outil d'artefact ? Ne propose pas la page : dis-le en une ligne, et suis `installer.md`, « Dans la conversation ».

## Ce que tu reçois

Des messages qui commencent par « DirectWorld, étape … » (« DirectWorld, … step »). Ils viennent des boutons, c'est la personne qui parle. Ils contiennent ses
réponses : ne les redemande pas. « Lancer l'installation » est son accord pour installer sur son PC ; « Je n'ai pas encore de serveur » : `installer.md`, partie 2. « Dépose-les » est son accord pour le serveur, avec
la liste exacte qu'elle a vue, et rien d'autre. Le message dit si elle a coché « J'ai une sauvegarde récente de ma map ». « Sauvegarde : pas encore » : dépose
quand même (un plugin ne change pas la map), mais rappelle la sauvegarde et attends-la avant le premier `/directworld poser`.

## Ce que tu écris

**Mets la page à jour à chaque étape, sans qu'on te le demande** : c'est ce qu'elle regarde. Une page en retard fait croire que tout est bloqué.

1. Dès que tu reçois « Occupe-toi de tout » : écris l'état réel de chaque ligne. Ce qui est déjà installé et vérifié est `ok` tout de suite.
2. Avant une étape : `encours`. Dès qu'elle est vérifiée : `ok`, avant de commencer la suivante. Un long téléchargement : réécris `detail` toutes les cinq minutes.
3. À la fin : relis `etat/claude`. Chaque ligne doit dire la vérité, et **aucune ne doit rester `encours`**. N'annonce pas que c'est fini avant.

Écris dans `etat/claude`. Garde `mode`, et réécris le document entier.

```json
{"mode": "pc", "message": "Une ou deux phrases, si utile.",
 "lignes": {"blender": {"etat": "ok", "detail": "5.3.1"}, "module": {"etat": "encours"}}}
```

`etat` : `encours`, `ok`, `probleme` (dis quoi faire dans `detail`), et `accord` pour `depot` et `relier` : la page montre alors un
bouton. Ajoute `"meubles": "Oraxen"` à côté de `mode` dès que tu sais quel plugin de meubles il y a. `detail` : quelques mots, dans sa langue. Vide `message` quand il ne sert plus :
il reste affiché sur toutes les étapes.
Jamais de mot de passe, d'adresse de serveur ni de chemin avec son nom d'utilisateur. `ok` seulement pour ce que tu as vu.

| Elle a choisi | Lignes |
|---|---|
| « Moi, guidé » | `preparer` : `ok` quand tu lui as donné les fichiers dans la conversation. Le reste, elle le coche |
| « Claude, de A à Z » | `blender`, `module`, `rclone` et `relier` (serveur à distance seulement), `depot`, `redemarrage` |

## Sans base

Refus, ou outil sans base : la page affiche « Cette page ne peut pas suivre l'installation », et un bouton « C'est fait » sur chaque ligne. Tiens l'avancement dans la conversation :
une ligne courte par étape finie (« Blender : prêt. Coche-le sur la page. »), la liste des fichiers avant de les déposer, et ton « prêt » à la fin. La page propose
« Claude, de A à Z » même si tu n'atteins pas le PC de la personne : dans ce cas, dis-le-lui en donnant le lien.

Avec une base, si tu n'y écris rien pendant une minute et demie après son clic, ou plus rien pendant dix minutes, la page montre aussi ces boutons. Dès que tu réécris, elle te suit de nouveau.
