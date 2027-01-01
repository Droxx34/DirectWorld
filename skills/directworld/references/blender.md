# Relier Claude à Blender

C'est le connecteur Blender, qu'on appelle aussi « MCP de Blender ». **Recommandé pour que tu disposes les meubles dans la pièce** ; inutile pour en créer.

| | Sans lui | Avec lui |
|---|---|---|
| Ouvrir une zone, placer à la souris, envoyer, poser | oui | oui |
| Créer un meuble en direct, le retoucher, le recevoir (`direct.md`, toi sur son PC) | oui | oui |
| Que tu places les meubles dans la pièce à sa place | non : tu la guides, ou tu lui donnes un script à coller | oui |
| Créer un meuble depuis l'application Claude, en mode conversation | script à coller | oui |

But : que tu puisses construire et placer dans le Blender de la personne. Sans ce lien, DirectWorld marche quand même : elle place à la souris, et tu
lui donnes des scripts à coller (Blender, onglet « Scripting », « New », coller, bouton ▶).

Regarde d'abord tes outils : si l'un d'eux exécute du Python dans Blender, c'est déjà fait. Essaie-le avec `print(bpy.app.version_string)`.

## Le connecteur officiel (Blender Lab)

Il demande **Claude sur le même PC que Blender**. Le site et le téléphone ne peuvent pas atteindre Blender. Guide avec images :
https://academy.claude.com/tutorials/using-the-blender-connector-in-claude

1. **Blender récent.** Le module du connecteur a demandé Blender 5.1 ou plus chez ceux qui l'ont essayé, alors que DirectWorld marche dès 4.2.
   S'il refuse de s'installer, la personne met Blender à jour (blender.org).
2. **Dans Blender** : ouvrir https://www.blender.org/lab/mcp-server/ à côté de Blender, et glisser le lien d'installation dans la fenêtre de
   Blender. La première fois, il propose d'ajouter le dépôt « Lab » : accepter. Glisser le même lien une deuxième fois : le module s'installe.
3. **Vérifier** : Édition, Préférences, Add-ons, « MCP ». Il doit dire que le serveur tourne ; sinon, le démarrer là.
4. **Dans l'application Claude** : Réglages, Connecteurs, chercher « Blender », installer. Puis une nouvelle conversation.
5. **Essai** : demande la liste des objets de la scène. Une scène neuve répond Camera, Cube, Light.

**Claude Code** ne voit pas les connecteurs de l'application. Regarde d'abord si la commande `claude` répond (`claude --version`).

- **Introuvable**, ce qui arrive avec l'onglet Code de l'application de bureau : arrête-toi là, n'installe rien pour ça. Crée les meubles avec `direct.md`, et pour les
  placer, guide la personne à la souris, ou donne-lui un script à coller. Elle peut aussi placer avec toi depuis le mode conversation de l'application, qui a le connecteur.
- **Elle répond** : donne-lui le programme `blender-mcp` que l'application a installé, avec
`claude mcp add blender -- "<chemin de blender-mcp>"`. Cherche ce programme dans le dossier « Claude Extensions » de l'application, ne devine pas son chemin.
Puis relancer Claude Code ; `claude mcp list` doit dire « Connected ».

## À dire à la personne

- Ce connecteur fait tourner du code dans son Blender, sans vraie barrière. Qu'elle enregistre son travail avant, et n'ouvre pas en même temps un
  fichier important.
- Il ne sert qu'à Blender : il n'a pas besoin de l'accès au serveur ni d'un mot de passe.

## Si ça ne répond pas

| | |
|---|---|
| Aucun outil Blender chez Claude | connecteur pas activé, ou conversation ouverte avant : en ouvrir une neuve |
| « Connection refused », pas de réponse | Blender fermé, ou serveur MCP arrêté : étape 3 |
| Il répond, mais `directworld` est introuvable | le module DirectWorld n'est pas installé ou pas activé : `installer.md`, partie 3 |

Vérifié : les scripts de ce skill et tout le panneau, dans la fenêtre de Blender 5.3, avec du Python envoyé à distance comme le fait le connecteur.
Le connecteur de Blender Lab lui-même : décrit d'après son guide, pas essayé.
