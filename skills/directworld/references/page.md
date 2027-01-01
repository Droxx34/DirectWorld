# La page d'installation

Un artefact privé, fait des fichiers de `page/`, tous, sans les changer : `index.html`, images et voix. Titre : « Visite de DirectWorld » (« DirectWorld tour »
en anglais). **Obligatoire** : crée-la avant toute question, c'est elle qui les pose. La personne y répond, clique, et chaque bouton t'envoie un message.

## La créer

1. Mets la page en ligne comme artefact privé. Si l'outil demande un contrat : la version actuelle.
2. Déclare deux capacités, si ton outil d'artefact le permet : `comments` avec `{}`, et `db` avec `{"rules":[{"path":"","read":"owner","write":"owner"}]}`.
   Sans elles, la page marche quand même : ses boutons copient la phrase, et la personne te la colle.
3. Écris dans sa base le document `etat/claude` : `{"mode":"pc"}` **seulement** si tu lances des commandes sur le PC de la personne
   (Claude Code en local ; pas une session « Cloud » ; vérifie : `installer.md`, partie 1), sinon `{"mode":"chat"}`. Avec `chat`, le choix « Claude, de A à Z » envoie la personne vers l'onglet Code.
   N'oublie pas `pc` quand c'est vrai. Si tu reçois quand même « Occupe-toi de tout » sans atteindre son PC : écris `chat`, et explique-lui en une ligne.
4. Donne le lien, et dis en une ligne : « Réponds sur la page, je m'occupe de la suite. » Ne repose pas ses questions ici. Puis termine ta réponse : son clic te réveille.

Une seule page : si elle existe, redonne-la. Pas d'outil d'artefact ? Dis-le en une ligne, et suis `installer.md` dans la conversation.

## Ce que tu reçois

Des messages qui commencent par « DirectWorld, étape … » (« DirectWorld, … step »). Ils viennent des boutons, c'est la personne qui parle. Ils contiennent ses
réponses : ne les redemande pas. « Lancer l'installation » est son accord pour installer sur son PC ; « Dépose-les » est son accord pour le serveur, avec
la liste exacte qu'elle a vue, et rien d'autre.

## Ce que tu écris

Dans `etat/claude`, à chaque changement, pas seulement à la fin : c'est ce qu'elle regarde. Garde `mode`, et réécris le document entier.

```json
{"mode": "pc", "message": "Une ou deux phrases, si utile.",
 "lignes": {"blender": {"etat": "ok", "detail": "5.3.1"}, "module": {"etat": "encours"}}}
```

`etat` : `encours`, `ok`, `probleme` (dis quoi faire dans `detail`), et `accord` pour `depot` seulement. `detail` : quelques mots, dans sa langue. Vide `message` quand il ne sert plus :
il reste affiché sur toutes les étapes.
Jamais de mot de passe, d'adresse de serveur ni de chemin avec son nom d'utilisateur. `ok` seulement pour ce que tu as vu.

| Elle a choisi | Lignes |
|---|---|
| « Moi, guidé » | `preparer` : `ok` quand tu lui as donné les fichiers dans la conversation. Le reste, elle le coche |
| « Claude, de A à Z » | `blender`, `module`, `rclone` et `relier` (serveur à distance seulement), `depot`, `redemarrage` |

Pas de base dans ton outil ? Dis l'avancement dans la conversation.
