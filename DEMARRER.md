# Démarrer avec DirectWorld

Il te faut un serveur Minecraft Paper (1.21.4 ou plus) et un PC. Blender (4.2 ou plus) peut s'installer en route.

## 1. Donner le skill à ton Claude

**Le plus simple : une phrase.** Ouvre une conversation avec Claude et colle :

    Installe DirectWorld en suivant https://github.com/Droxx34/DirectWorld

Il prend le skill lui-même sur GitHub. Il n'y a pas de fichier à télécharger.

**Pour le garder**, et taper ensuite `/directworld` :
- **Claude Code** : `claude plugin install directworld --marketplace Droxx34/DirectWorld`, puis une nouvelle conversation.
- **Site ou application Claude** : [Customize, Plugins](https://claude.ai/customize/plugins), « Add », « Add marketplace », colle `https://github.com/Droxx34/DirectWorld`, puis installe `directworld`.

**Si tu as reçu le zip** : « Add », « Upload plugin », et choisis `skill-directworld-….zip`, sans l'ouvrir. Sur le site, active aussi « Code execution and
file creation » dans Réglages, « Capabilities ». Ces menus changent parfois de nom : https://support.claude.com/en/articles/12512180-use-skills

## 2. Choisir où parler à Claude

- **Claude Code, sur ton PC** (l'onglet Code de l'application, avec « Local » choisi sous la zone de texte, pas « Cloud ») : il peut tout faire, Blender compris, après ton accord. Tu gardes trois gestes : taper ton mot de passe dans Blender,
  dire oui avant le dépôt, redémarrer ton serveur.
- **L'application Claude sur ton PC**, avec le connecteur Blender : il crée et place les meubles dans ton Blender ; tu déposes les fichiers sur le serveur.
- **Le site ou le téléphone** : il prépare les fichiers et te guide ; il ne peut toucher ni à ton PC ni à ton serveur.

## 3. Lui parler

Ouvre une nouvelle conversation et tape :

    /directworld installer

ou écris « installe DirectWorld ». Il te demande de choisir : le guide visuel, une page avec une voix et des boutons, ou rester dans la conversation. Dans les deux cas, il te guide et te demande avant de toucher au serveur.

Ensuite, pour voir un meuble se construire sous tes yeux : ouvre Blender, touche N, onglet DirectWorld, allume « En direct », et demande-le à Claude Code sur ton PC.

**Pour que Claude dispose les meubles à ta place**, il faut en plus le connecteur Blender (MCP). Dis-lui : « Aide-moi à installer le connecteur Blender ». Sans lui, tu places à la souris ; la création en direct marche.

**Tu as plusieurs serveurs ?** Dans Blender, en haut de l'onglet DirectWorld, le menu « Serveur » te laisse en ajouter et passer de l'un à l'autre. Chacun a besoin de son plugin DirectWorld.

Le plugin et le panneau de Blender suivent ta langue, français ou anglais. Pour choisir toi-même celle du panneau : Blender, préférences, Add-ons, DirectWorld, « Langue / Language », puis redémarre Blender.

## Si tu es bloqué

En jeu, tape `/directworld verifier` et copie la réponse à Claude. Il sait quoi en faire.
