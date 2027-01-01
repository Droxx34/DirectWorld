# Un meuble invisible, violet et noir, ou différent chez un joueur

Un meuble, c'est un objet du serveur plus un **pack de textures** chez le joueur. Presque toujours, c'est le pack qui manque.

Demande d'abord : **en jeu, `/directworld verifier`, et copie-moi la réponse.** Elle dit si le pack existe, et qui l'a reçu.

| Elle dit | Fais |
|---|---|
| Le pack de textures n'est pas encore fait | la commande qu'elle indique (`/ce reload pack` pour CraftEngine), puis se reconnecter |
| Pack refusé | liste des serveurs, Modifier, « Packs de ressources : activés », se reconnecter |
| Pack pas arrivé | l'adresse d'envoi est mauvaise : voir dessous |
| Aucun pack envoyé | envoi coupé ou pas réglé : voir dessous |
| Pack bien reçu, mais meuble invisible | version du joueur, ou meuble lisse avant 26.1 : voir « Les limites » |

## CraftEngine : régler l'envoi

`plugins/CraftEngine/config.yml`, partie `resource-pack`. **La personne l'ouvre et le change elle-même** : ce fichier peut contenir des mots de passe. Donne-lui
la ligne exacte. Ensuite `/ce reload all`, puis se reconnecter. Documentation : https://xiao-momi.github.io/craft-engine-wiki/getting_start/set_up_host

D'origine, le serveur envoie le pack lui-même (`type: self`), par le même port que Minecraft (`port: "auto"`), à son adresse publique (`ip: "auto"`).

| Situation | Réglage |
|---|---|
| Serveur sur ce PC, on joue sur ce PC (`localhost`) | rien à faire |
| Jouer depuis un autre PC de la maison | `self-host.ip` : l'adresse du PC du serveur dans la maison (`192.168…`). Les joueurs de l'extérieur, eux, ont besoin de l'adresse publique : dans ce cas, un hébergement à part |
| Chez un hébergeur | essayer tel quel. Pack pas arrivé : mettre dans `self-host.ip` l'adresse que tapent les joueurs, sans le port |
| Derrière un relais (Velocity, protection, tunnel) | `self-host.url` : l'adresse complète qui mène au port du pack, ou un hébergement à part |
| Rien de tout ça ne marche | un hébergement à part : `mcpacks`, `lobfile`, `dropbox`, `s3`… (voir la documentation) |

`delivery.kick-if-declined: false` laisse entrer un joueur qui refuse le pack ; il ne verra pas les meubles.

## Oraxen

Ses réglages d'envoi sont les siens : https://docs.oraxen.com. Ne lui fais pas envoyer `settings.yml`, il peut contenir des accès.

## Les limites, à dire avant

- **Meubles lisses** : serveur et joueurs en 26.1 ou plus.
- **Joueurs plus anciens que le serveur** (ViaBackwards) : certains meubles peuvent leur manquer.
- **Joueurs Bedrock** (Geyser) : ils ne voient pas ces meubles sans un pack Bedrock à part. DirectWorld ne le fait pas.
- **Beaucoup de meubles** au même endroit ralentissent les petits PC. Avancer pièce par pièce, et regarder.
- **Portes, coffres du jeu, redstone** : DirectWorld pose des murs et des meubles, il ne remplace pas la construction.
- **Régions protégées** (WorldGuard…) : pas vérifiées. Seules les personnes de confiance reçoivent `directworld.admin`.
